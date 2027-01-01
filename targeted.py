"""Local, bounded re-listening for Ultimate. All offsets are movie milliseconds."""
import json,re,sys,subprocess,tempfile,unicodedata
from pathlib import Path
import editorial as ed

def risks(t,info):
    t=unicodedata.normalize('NFKC',t)
    import safeguards
    warning=safeguards.source_risk(t)
    flags=[warning] if warning else []
    if re.search(r'(?:\d[\d,]{3,}|[\d一二三四五六七八九十百千]+[万億兆])\s*(?:個|本|枚|匹|台|人|点|冊|杯|足|着|箱|つ)',t):
        flags.append('unusual quantity')
    if re.search(r'([^\s。、]{3,8})\1{2,}',t) or (info.get('conflict') and re.search(r'[ァ-ヺー]{5,}と(?:いう|ゆう)|[一-鿿]{2,}\d+万',t)):
        flags.append('unusual phrase')
    if ed.turns(t):flags.append('possible speaker change')
    if re.search('(?:風邪魔|邪魔).{0,16}着替え|治療場|終了オーバー|さんお気に入り$|中途失調|健庁舎|顕著者',t):
        flags.append('ambiguous speech')
    if info.get('conflict') and (info.get('avg_logprob',0)<-.75 or info.get('no_speech_prob',0)>.32):
        flags.append('weak conflicting speech')
    return flags

def select(rows,meta,log=None,limit=60):
    jobs=[]
    for a,b,t in rows:
        flags=risks(t,meta.get(a,{}))
        if flags:
            meta[a]=dict(meta.get(a,{}),checks=flags)
            if 450<=b-a<=20000:jobs.append((a,b))
    def priority(job):
        start=job[0]
        checks=meta[start]['checks']
        suspect=any(f in ('damaged source','suspect word boundary','mixed reading') for f in checks)
        return not suspect,'unusual quantity' not in checks,'possible speaker change' not in checks,start
    jobs.sort(key=priority)
    if log:log(f'Targeted audio | {len(jobs)} eligible | limit {limit or "unlimited"}')
    return jobs[:limit] if limit else jobs

def listen(model,audio,base,a,b,pads=(160,1000)):
    import numpy as np
    reads=[]
    for pad in pads:
        lo=max(base,a-pad)
        clip=audio[(lo-base)*16:(b+pad-base)*16]
        if len(clip)<4000:continue
        if pad==1000:clip=clip*min(4,.92/max(.001,float(np.max(np.abs(clip)))))
        segments,_=model.transcribe(clip,language='ja',task='transcribe',word_timestamps=True,
            beam_size=5,temperature=0.,condition_on_previous_text=False,vad_filter=False)
        words=[]
        for seg in segments:
            if seg.avg_logprob<-.9 or seg.no_speech_prob>.5 or seg.compression_ratio>2.4:continue
            for w in seg.words or []:
                if a<=lo+500*(w.start+w.end)<b:words.append(w.word)
        t=''.join(words).strip()
        if 2<=len(t)<=160 and re.search('[ぁ-ヿ一-鿿]',t) and not re.search(r'ご視聴|字幕作成|(.{2,})\1{4,}',t):reads.append(t)
    return reads

def worker(folder):
    import ctranslate2,imageio_ffmpeg,time
    from faster_whisper import WhisperModel
    from subtitles import decode
    import quiet_scan,speech_focus as sf
    movie,track,jobs,gaps=json.loads((folder/'job.json').read_text(encoding='utf8'))
    gpu=ctranslate2.get_cuda_device_count()>0
    backend=None
    def load():
        nonlocal backend
        if backend is None:
            backend=WhisperModel('large-v3',device='cuda' if gpu else 'cpu',compute_type='float16' if gpu else 'int8',local_files_only=True)
        return backend
    def store(a,result):
        temp=folder/f'{a}.tmp'
        temp.write_text(json.dumps(result),encoding='utf8')
        temp.replace(folder/f'{a}.json')
    exe=imageio_ffmpeg.get_ffmpeg_exe()
    for a,b in jobs:
        try:
            base=max(0,a-1000)
            audio=decode(exe,movie,track,(b+1000-base)/1000,base/1000)
            import readings
            result=dict(readings=listen(load(),audio,base,a,b))
            if readings.clipped(result['readings']):
                extra=listen(load(),audio,base,a,b,(540,))
                result['third']=extra[0] if extra else ''
        except (ValueError,RuntimeError,OSError) as exc:result=dict(error=str(exc)[:160])
        store(a,result)
    # Decode nearby ranges once, in chunks of at most 96 s, and rank within each.
    chunks=[]
    for a,b in sorted(gaps):
        if not chunks or b-chunks[-1][0][0]>96000 or a-chunks[-1][-1][1]>16000:chunks.append([])
        chunks[-1].append((a,b))
    for group in chunks:
        base=max(0,group[0][0]-1000)
        try:audio=decode(exe,movie,track,(group[-1][1]+1000-base)/1000,base/1000)
        except (OSError,ValueError,RuntimeError) as e:
            for a,b in group:store(a,dict(error=str(e)[:160]))
            continue
        queued=[]
        for a,b in group:
            core=audio[(a-base)*16:(b-base)*16]
            if len(core)<8000:
                store(a,dict(error='incomplete audio'));continue
            score,dynamic=sf.rank(core)
            if not sf.plausible(core,score):
                store(a,dict(hits=[],passes=0,mode='screened'));continue
            queued.append((score,a,b,dynamic))
        for score,a,b,dynamic in sorted(queued,reverse=True):
            origin=max(base,a-1000)
            clip=audio[(origin-base)*16:(b+1000-base)*16]
            try:result=quiet_scan.smart(load(),clip,origin,a,b,score,dynamic)
            except (ValueError,RuntimeError,OSError) as e:result=dict(error=str(e)[:160])
            store(a,result)

def recheck(movie,track,jobs,meta,log,gaps=None,cache=True,fresh=False,stats=None):
    import time,collections,gap_cache
    start=time.monotonic()
    gaps=gaps or []
    if stats is None:stats={}
    if not jobs and not gaps:return []
    path=gap_cache.entry(movie,track) if gaps and cache else None
    saved=gap_cache.read(path,log) if path else {}
    key=lambda a,b:f'{a}-{b}'
    if fresh:
        for a,b in gaps:saved.pop(key(a,b),None)
    pending=[(a,b) for a,b in gaps if key(a,b) not in saved]
    stats.update(windows=len(gaps),cached=len(gaps)-len(pending))
    if gaps:log(f"Quiet recovery | {len(gaps)} windows | {stats['cached']} cached | {len(pending)} new")
    if jobs:log(f'Targeted audio | {len(jobs)} cues | two Large-v3 windows per cue')
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        total=len(jobs)+len(pending)
        if total:
            (root/'job.json').write_text(json.dumps([str(movie.absolute()),track,jobs,pending]),encoding='utf8')
            with (root/'errors.txt').open('w+b') as err:
                with subprocess.Popen([sys.executable,'-u',str(Path(__file__).resolve()),td],stdout=err,stderr=err) as proc:
                    try:
                        while proc.poll() is None:
                            try:proc.wait(timeout=15)
                            except subprocess.TimeoutExpired:
                                elapsed=time.monotonic()-start
                                finished=len(list(root.glob('[0-9]*.json')))
                                remaining=f'{elapsed*(total-finished)/finished:.0f}s' if finished else 'estimating'
                                log(f'Audio progress | {finished}/{total} | ETA {remaining}')
                                if elapsed>max(1800,30*total):
                                    log('Audio worker timed out. Keeping completed results.');proc.kill();proc.wait()
                    finally:
                        if proc.poll() is None:proc.kill()
                if proc.returncode:
                    err.seek(0);log('Audio worker warning | '+err.read().decode(errors='replace')[-400:])
        def result(a):
            try:return json.loads((root/f'{a}.json').read_text(encoding='utf8'))
            except (ValueError,OSError):return dict(error='worker incomplete')
        ok=matches=0
        for a,b in jobs:
            d=result(a)
            if 'error' in d:
                log(f"Targeted audio skipped | {a} ms | {d['error']}");continue
            ok+=1
            reads=d['readings']
            meta[a]['audio_windows']=reads
            if 'third' in d:
                import readings
                meta[a]['third_reading']=d['third']
                confirmed=readings.verified(reads,d['third'])
                if confirmed:meta[a]['audio_consensus']=confirmed
                log(f"Third audio window | {a} ms | "+('matched longer reading' if confirmed else 'unconfirmed'))
            if len(reads)==2 and re.sub(r'[\W_]','',reads[0])==re.sub(r'[\W_]','',reads[1]):
                matches+=1;meta[a]['audio_consensus']=reads[0]
        if jobs:log(f'Targeted audio | {ok}/{len(jobs)} scanned | {matches} matching window pairs')
        failed=0;modes=collections.Counter()
        for a,b in pending:
            d=result(a);k=key(a,b)
            if gap_cache.valid(k,d):
                saved[k]=d;modes[d['mode']]+=1
            else:failed+=1
        if path and pending:gap_cache.write(path,saved,log)
        hits=[tuple(x) for a,b in gaps for x in saved.get(key(a,b),{}).get('hits',[])]
        stats.update(failed=failed,targeted_failed=len(jobs)-ok,modes=dict(modes),candidates=len(hits))
        if gaps:log(f'Quiet recovery | {len(hits)} candidates | {failed} failed | new windows {dict(modes)}')
        return hits

def scene(rows,i):
    l,r=ed.bounds(rows,i)
    nearby=[rows[k-1][2][:100] for k in range(max(l,i-2),min(r,i+2)+1) if k!=i]
    import readings
    hints=[k+' means '+v for k,v in readings.terms(rows,i).items()]
    return dict(nearby_for_meaning_only=nearby,word_senses=hints)

if __name__=='__main__':worker(Path(sys.argv[1]))
