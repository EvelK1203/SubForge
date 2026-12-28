"""Local, bounded re-listening for Ultimate. All offsets are movie milliseconds."""
import json,re,sys,subprocess,tempfile,unicodedata
from pathlib import Path
import editorial as ed

def risks(t,info):
    t=unicodedata.normalize('NFKC',t)
    flags=[]
    if re.search(r'(?:\d[\d,]{3,}|[\d一二三四五六七八九十百千]+[万億兆])\s*(?:個|本|枚|匹|台|人|点|冊|杯|足|着|箱|つ)',t):
        flags.append('unusual quantity')
    if re.search(r'([^\s。、]{3,8})\1{2,}',t) or (info.get('conflict') and re.search(r'[ァ-ヺー]{5,}と(?:いう|ゆう)|[一-鿿]{2,}\d+万',t)):
        flags.append('unusual phrase')
    if ed.turns(t):flags.append('possible speaker change')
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
    jobs.sort(key=lambda ab:('unusual quantity' not in meta[ab[0]]['checks'],'possible speaker change' not in meta[ab[0]]['checks'],ab[0]))
    if log:log(f'Targeted audio | {len(jobs)} eligible | limit {limit or "unlimited"}')
    return jobs[:limit] if limit else jobs

def listen(model,audio,base,a,b):
    import numpy as np
    reads=[]
    for pad in (160,1000):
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
    import ctranslate2,imageio_ffmpeg
    from faster_whisper import WhisperModel
    from subtitles import decode
    movie,track,jobs,gaps=json.loads((folder/'job.json').read_text(encoding='utf8'))
    gpu=ctranslate2.get_cuda_device_count()>0
    model=WhisperModel('large-v3',device='cuda' if gpu else 'cpu',compute_type='float16' if gpu else 'int8',local_files_only=True)
    import quiet_scan
    gap_set=set(map(tuple,gaps))
    for a,b in jobs+gaps:
        try:
            base=max(0,a-1000)
            audio=decode(imageio_ffmpeg.get_ffmpeg_exe(),movie,track,(b+1000-base)/1000,base/1000)
            if (a,b) in gap_set:result=dict(hits=quiet_scan.verify(model,audio,base,a,b))
            else:result=dict(readings=listen(model,audio,base,a,b))
        except (ValueError,RuntimeError,OSError) as exc:result=dict(error=str(exc)[:160])
        (folder/f'{a}.json').write_text(json.dumps(result),encoding='utf8')

def recheck(movie,track,jobs,meta,log,gaps=None):
    gaps=gaps or []
    if not jobs and not gaps:return []
    if gaps:log(f'Quiet gap recovery | {len(gaps)} windows | original and gain adjusted')
    log(f'Targeted audio | {len(jobs)} cues | two Large-v3 windows per cue')
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        (root/'job.json').write_text(json.dumps([str(movie.absolute()),track,jobs,gaps]),encoding='utf8')
        proc=subprocess.run([sys.executable,'-u',str(Path(__file__).resolve()),td],capture_output=True,timeout=max(1800,30*(len(jobs)+len(gaps))))
        if proc.returncode:log('Targeted audio worker warning | '+proc.stderr.decode(errors='replace')[-400:])
        ok=matches=0
        for a,b in jobs:
            try:d=json.loads((root/f'{a}.json').read_text(encoding='utf8'))
            except (ValueError,OSError):d=dict(error='worker incomplete')
            if 'error' in d:
                log(f"Targeted audio skipped | {a} ms | {d['error']}")
                continue
            ok+=1
            reads=d['readings']
            meta[a]['audio_windows']=reads
            if len(reads)==2 and re.sub(r'[\W_]','',reads[0])==re.sub(r'[\W_]','',reads[1]):
                matches+=1
                meta[a]['audio_consensus']=reads[0]
        log(f'Targeted audio | {ok}/{len(jobs)} scanned | {matches} matching window pairs')

        hits=[];failed=0
        for a,b in gaps:
            try:hits.extend(json.loads((root/f'{a}.json').read_text(encoding='utf8'))['hits'])
            except (OSError,ValueError,KeyError):failed+=1
        if gaps:log(f'Quiet gap recovery | {len(hits)} candidates | {failed} failed windows')
        return [tuple(x) for x in hits]

def scene(rows,i):
    l,r=ed.bounds(rows,i)
    nearby=[rows[k-1][2][:100] for k in range(max(l,i-2),min(r,i+2)+1) if k!=i]
    import readings
    hints=[k+' means '+v for k,v in readings.terms(rows,i).items()]
    return dict(nearby_for_meaning_only=nearby,word_senses=hints)

if __name__=='__main__':worker(Path(sys.argv[1]))
