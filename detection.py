import profiles as pf, gc
"""Speech windows and conservative gap recovery, using milliseconds on the movie clock."""
import json, os, time, re, datetime, traceback
from pathlib import Path
from subtitles import stamp, render, save, clean, decode

def clock(value):
    parts=value.strip().split(':')
    if len(parts)==1:
        n=float(parts[0])*60
    elif len(parts) in (2,3) and all(p.isdecimal() for p in parts) and all(int(p)<60 for p in parts[1:]):
        n=sum(int(v)*60**i for i,v in enumerate(reversed(parts)))
    else:raise ValueError('Enter minutes, mm:ss or hh:mm:ss.')
    if not 0<=n<=86400 or 0<n<.5:raise ValueError('Use 0 or 1 second through 24 hours.')
    return round(n)

def silent(intervals,lo,hi):
    cursor=lo
    for a,b in sorted(intervals):
        if a>cursor:yield cursor,min(a,hi)
        cursor=max(cursor,b)
        if cursor>=hi:return
    if cursor<hi:yield cursor,hi

def threshold(level):
    return round(.9-level*.008,3)

def windows(audio,level,offset,record):
    from faster_whisper.vad import get_speech_timestamps,VadOptions
    raw=get_speech_timestamps(audio,VadOptions(threshold=threshold(level),
        min_speech_duration_ms=max(70,round(200-(level-50)*4.5)),
        max_speech_duration_s=26,min_silence_duration_ms=550,speech_pad_ms=320))
    work=[]
    for s in raw:
        a=offset+s['start']//16;b=offset+min(len(audio),s['end'])//16
        if b<=a:continue
        record('Silero detected',a,b)
        if work and a-work[-1][1]<=1500 and b-work[-1][0]<=28000:
            work[-1][1]=b
        else:work.append([a,b])
    for a,b in silent(work,offset,offset+len(audio)//16):record('Outside primary speech groups',a,b)
    return work

def chunks(a,b,size):
    while a<b:
        end=min(a+size,b)
        if b-end<1500:end=b
        yield a,end
        a=end

def reject(r):
    t=re.sub(r'[\W_]+','',r['text'])
    if not re.search('[ぁ-ヿ一-鿿]',t):return 'no Japanese'
    if re.search('ご視聴|チャンネル登録|ご清聴|次回予告|次の動画|字幕作成|おやすみなさい|�|[А-Яа-я가-힣]',t):return 'possible stock or corrupt text'
    if len(t)<2 or re.fullmatch('[あいうえおぁぃぅぇぉっんーはふ]+',t):return 'short or nonverbal'
    if r['no_speech_prob']>.40 or r['avg_logprob']<-.75 or r['compression_ratio']>2.15:return 'low confidence'
    if r['end']-r['start']>max(4,len(t)*.65) or r['end']-r['start']<.20:return 'implausible duration'
    return ''

def analyze(audio,model,offset,level,bypass,recover,gap,record,log,enhanced=False,secondary=None):
    from tqdm import tqdm
    limit=offset+len(audio)//16
    t0=time.monotonic()
    if secondary is not None:groups=secondary
    elif bypass:
        record('Silero bypassed',offset,limit)
        groups=list(chunks(offset,limit,24000))
    else:groups=windows(audio,min(100,level+8) if enhanced else level,offset,record)
    log(f'Primary: {len(groups)} windows | detection {time.monotonic()-t0:.1f}s')
    def scan(work,retry):
        stage='recovery' if retry else 'primary'
        for a,b in tqdm(work,desc=stage,unit='window',disable=len(work)<2):
            record(stage+' input',a,b)
            clip=audio[(a-offset)*16:(b-offset)*16]
            segments,_=model.transcribe(clip,language='ja',task='transcribe',
                temperature=0.,beam_size=5,condition_on_previous_text=False,
                no_speech_threshold=None if retry else .55,log_prob_threshold=-1.,
                vad_filter=False)
            count=0
            for s in segments:
                count+=1
                start=max(a,a+round(s.start*1000));end=min(b,a+round(s.end*1000))
                row=dict(start=start/1000,end=end/1000,text=s.text.strip(),
                         no_speech_prob=s.no_speech_prob,avg_logprob=s.avg_logprob,
                         compression_ratio=s.compression_ratio)
                record(stage+' candidate',start,end,row)
                if end<=start:
                    record(stage+' invalid timestamp',start,end);continue
                if retry:
                    why=reject(row)
                    if why:
                        record('recovery excluded: '+why,start,end);continue
                yield row
            if not count:record(stage+' no Whisper output',a,b)
    def normalize(rows):
        result=[];last=offset
        for r in rows:
            a=max(last,round(r['start']*1000));b=min(limit,round(r['end']*1000))
            if b>a:
                result.append(dict(r,start=a/1000,end=b/1000));last=b
        return result
    def report(line):
        log(line)
        record('filter',offset,limit,line)
    start=time.monotonic()
    if secondary is not None:
        return normalize(clean(scan(groups,True),'ja',0,report)),[]
    primary=normalize(clean(scan(groups,False),'ja',0,report))
    if enhanced:
        import numpy as np
        def quiet_scan(work):
            # Raise low-amplitude windows on the recognition copy only.
            for a,b in work:
                view=audio[(a-offset)*16:(b-offset)*16]
                peak=float(np.max(np.abs(view))) if len(view) else 0
                if peak<.003:
                    record('quiet window skipped',a,b)
                    continue
                if peak<.45:view*=min(4,.45/peak)
                yield from scan([(a,b)],True)
    log(f'Primary recognition {time.monotonic()-start:.1f}s | {len(primary)} accepted')
    for r in primary:record('primary accepted',round(r['start']*1000),round(r['end']*1000),r['text'])
    added=[]
    if recover:
        start=time.monotonic()
        holes=list(silent([(round(r['start']*1000),round(r['end']*1000)) for r in primary],offset,limit))
        work=[]
        for a,b in holes:
            if b-a>=(min(gap,5) if enhanced else gap)*1000:
                record('gap selected',a,b)
                # Anchor at the next caption so the lead-in to dialogue stays together.
                work.extend((a+b-y,a+b-x) for x,y in reversed(list(chunks(a,b,8000 if enhanced else 12000))))
        log(f'Recovery: {len(work)} short windows without Silero')
        for r in clean(quiet_scan(work) if enhanced else scan(work,True),'ja',0,report):
            if added and added[-1]['text']==r['text'] and r['start']-added[-1]['end']<15:
                record('recovery duplicate',round(r['start']*1000),round(r['end']*1000),r['text']);continue
            added.append(r)
        added=normalize(added)
        for r in added:
            a,b=round(r['start']*1000),round(r['end']*1000)
            log(f"RECOVERED {stamp(a)} - {stamp(b)} | {r['text']}")
            record('recovered',a,b,r['text'])
        log(f'Recovery {time.monotonic()-start:.1f}s | {len(added)} extra Japanese cues')
    return sorted(primary+added,key=lambda r:r['start']),added

def transcribe(missing,track,seconds,engine,settings,log,monitor=None):
    import ctranslate2, imageio_ffmpeg
    from faster_whisper import WhisperModel
    device='cuda' if ctranslate2.get_cuda_device_count() else 'cpu'
    mode='float16' if device=='cuda' else 'int8'
    profile=settings.get('profile',pf.STANDARD)
    enhanced=profile!=pf.STANDARD and not settings.get('compare')
    dual=enhanced and profile in pf.DUAL
    if dual:engine='large-v3'
    model=None
    empty_previews=set()
    loaded=None
    def load(name):
        nonlocal model,loaded
        if loaded==name:return model
        model=None
        loaded=None
        gc.collect()
        log(f'Loading {name} | {device} {mode} | audio track {track+1}')
        try:model=WhisperModel(name,device=device,compute_type=mode,local_files_only=True)
        except Exception as exc:
            prep='Prepare Kotoba.cmd' if name==pf.KOTOBA else 'Prepare Models.cmd'
            raise RuntimeError(f'Cannot load {name}. Check the driver and model cache. Run {prep} online if missing. {exc}') from exc
        loaded=name
        return model
    for index,(movie,outputs) in enumerate(missing,1):
        if monitor:monitor.begin(movie,'transcription')
        src=outputs[0][1]
        t0=time.monotonic()
        root=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'EvelK'/'SubtitleReports'
        if settings.get('compare'):root=src.parent
        root.mkdir(parents=True,exist_ok=True)
        base=root/((src.name.split('.')[0]+'-' if settings.get('compare') else '')+datetime.datetime.now().strftime('Speech-%Y%m%d-%H%M%S-%f'))
        log(f'{movie} | diagnostics {base}.jsonl')
        try:
            with base.with_suffix('.jsonl').open('x',encoding='utf-8',buffering=1) as file:
                review_pool=[]
                def record(event,a,b,detail=None):
                    if settings.get('whisper_review') and event in ('review candidate','whisper review only','whisper unsupported'):
                        review_pool.append(detail)
                    file.write(json.dumps(dict(event=event,start=stamp(a),end=stamp(b),detail=detail),ensure_ascii=False,default=float)+'\n')
                offset=settings['start']*1000
                audio=decode(imageio_ffmpeg.get_ffmpeg_exe(),movie,track,seconds,settings['start'],normalize=enhanced)
                end=offset+len(audio)//16
                record('source',offset,end,dict(path=str(movie),engine=engine,track=track+1,**settings))
                log(f'{stamp(offset)} to {stamp(end)} | {settings}')
                def audit(event,a,b,detail=None):
                    # Keep only final accepted events in the provenance index.
                    record('pass '+event,a,b,detail)
                args=(offset,settings['level'],settings['bypass'],settings['recover'],settings['gap'])
                if dual:
                    from speech_worker import recognize
                    import library_cache as lc
                    primary_key=None
                    if settings.get('cache',True):
                        primary_key=lc.primary_identity(movie,settings,track,engine,seconds)
                    worker_settings=dict(settings,raw_input=[str(movie),track,seconds]) if settings.get('deep_whisper') else settings
                    rows=recognize(audio,offset,device,worker_settings,record,log,primary_key)
                    if settings.get('whisper_review'):
                        import evidence
                        candidates=evidence.review(review_pool,rows)
                        log(f'Whisper review only | {len(candidates)} unconfirmed cues')
                        if candidates:
                            review_path=base.with_suffix('.unconfirmed.ja.srt')
                            save(review_path,render(candidates,end,False))
                            log('Review only, excluded from translation: '+str(review_path))
                    if settings.get('deep_whisper') or settings.get('timing_support'):
                        hits=[r for r in rows if r.get('evidence')=='word timing corroborated' or str(r.get('evidence','')).startswith('whisper original')]
                        if hits:
                            extra=base.with_suffix('.whisper.ja.srt')
                            save(extra,render(hits,end,False))
                            log('Whisper additions only: '+str(extra))
                else:
                    rows,added=analyze(audio,load(engine),*args,audit if enhanced else record,log,enhanced)
                    for r in added:r['extra']=True
                if enhanced:
                    added=[r for r in rows if r.get('extra')]
                    for r in rows:
                        a,b=pf.interval(r)
                        record('recovery candidate' if r.get('extra') else 'primary candidate',a,b,r)
                        record('recovered' if r.get('extra') else 'primary accepted',a,b,r['text'])
                pf.coverage(rows,offset,end,record,log)
                del audio
                if added and (settings.get('save_ja',False) or settings.get('compare') or settings.get('only')):
                    recovered=base.with_suffix('.recovered.ja.srt')
                    save(recovered,render(added,end,False))
                    log('Recovery-only track: '+str(recovered))
                if rows:
                    text=render(rows,end,False)
                    save(src,text)
                    log('Saved '+str(src))
                    if not settings.get('compare') and settings.get('cache',True):
                        import library_cache as lc
                        if not any(r.get('evidence')=='Large-v3 fallback' for r in rows):
                            lc.put(movie,settings,track,engine,seconds,text,log)
                else:
                    log('No Japanese cues retained. See diagnostics.')
                    if settings.get('deep_whisper') and settings['only'] and seconds:
                        empty_previews.add(movie)
        except Exception:log(traceback.format_exc())
        log(f'Speech stage elapsed {time.monotonic()-t0:.1f}s')
        if monitor:monitor.speech_done(src.exists() or movie in empty_previews)
        if index==1:elapsed_total=0.
        elapsed_total+=time.monotonic()-t0
        log(f'Transcription progress | {index}/{len(missing)} | phase ETA {elapsed_total*(len(missing)-index)/index:.0f}s')
    return empty_previews
