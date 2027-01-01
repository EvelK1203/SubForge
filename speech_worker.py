"""Run each native recognizer in a disposable interpreter. Never import the GUI."""
import os, sys, json, tempfile, subprocess
from pathlib import Path
from collections import Counter
import maximum, profiles as pf
import speech_consensus as sc

def optional_recovery(rows,readings,voice,raw,offset,model,record,log):
    try:
        return sc.recover(rows,readings,voice,raw,offset,model,record,log)
    except Exception as exc:
        reason=f'{type(exc).__name__} | {exc}'
        record('consensus fallback',offset,offset+len(raw)//16,dict(reason=reason,retained=len(rows)))
        log(f'WARNING | Final gap checks incomplete | kept {len(rows)} cues | '+reason)
        return rows

def worker(folder,stage,device,timing):
    import numpy as np
    import isolation
    isolation.disable_telemetry()
    # The launcher already sets PATH to the installed CUDA libraries.
    if os.name=='nt':
        import ctypes
        ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002)
    offset,settings=json.loads((folder/'job.json').read_text(encoding='utf8'))
    audio=np.load(folder/'audio.npy',mmap_mode='c',allow_pickle=False)
    def emit(*args):print('EV '+json.dumps(args,ensure_ascii=True),flush=True)
    def log(msg):emit('log',msg)
    def record(*args):emit('event',*args)
    def load(name):
        log(f'Loading {name} | {device} | {timing} timing')
        from faster_whisper import WhisperModel
        backend=WhisperModel(name,device=device,compute_type='float16' if device=='cuda' else 'int8',local_files_only=True)
        log(f'Loaded {name} | starting inference')
        class Speech:
            use_words=timing=='word'
            def transcribe(self,*a,**kw):return backend.transcribe(*a,**kw)
        return Speech()
    if stage=='whisper':
        import deep_whisper, imageio_ffmpeg
        from subtitles import decode
        from isolation import Denoise
        rows=json.loads((folder/'secondary.json').read_text(encoding='utf8'))
        movie,track,seconds=settings['raw_input']
        raw=decode(imageio_ffmpeg.get_ffmpeg_exe(),Path(movie),track,seconds,settings['start'])
        filt=Denoise() if settings.get('ai') else deep_whisper.enhance
        model=load('large-v3')
        retry=settings.get('retry_unconfirmed')
        pool=json.loads((folder/'candidates.json').read_text(encoding='utf8')) if retry else []
        combine=retry and settings.get('profile')==pf.ULTIMATE
        readings,voice=json.loads((folder/'readings.json').read_text(encoding='utf8')) if combine else ([],[])
        def track_event(event,a,b,detail=None):
            if combine:sc.collect(readings,event,a,b,detail)
            if retry and event in ('whisper unsupported','whisper review only'):pool.append(detail)
            record(event,a,b,detail)
        data=deep_whisper.scan(rows,raw,offset,settings['gap'],model,track_event,log,filt,settings.get('short_whispers',False))
        if retry:
            data=deep_whisper.recheck_unconfirmed(data,pool,raw,offset,model,track_event,log)
            if combine:
                data=optional_recovery(data,readings,voice,raw,offset,model,record,log)
                try:
                    import dialogue_recovery
                    data=dialogue_recovery.run(data,readings,voice,raw,offset,model,record,log,not seconds)
                except Exception as exc:
                    record('dialogue fallback',offset,offset+len(raw)//16,dict(reason=str(exc),retained=len(data)))
                    log(f'WARNING | Additional dialogue checks incomplete | kept {len(data)} cues | {exc}')
    elif stage=='primary':
        data=maximum.primary(audio,offset,load,settings,record,log)
    else:
        left,stats=json.loads((folder/'primary.json').read_text(encoding='utf8'))
        data=maximum.secondary(audio,offset,load,settings,record,log,left,Counter(stats))
    tmp=folder/(stage+'.partial')
    tmp.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    tmp.replace(folder/(stage+'.json'))
    log(f'{stage} results saved')

def run(folder,stage,device,timing,record,log):
    args=[sys.executable,'-X','faulthandler','-u',str(Path(__file__).resolve()),str(folder),stage,device,timing]
    target=folder/(stage+'.json')
    target.unlink(missing_ok=True)
    with (folder/'error.txt').open('w+b') as errors:
        with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=errors,stdin=subprocess.DEVNULL,
                              env=dict(os.environ,PYTHONIOENCODING='utf-8')) as proc:
            try:
                for raw in proc.stdout:
                    line=raw.decode('utf8','replace').rstrip()
                    if not line.startswith('EV '):
                        if line:log(line[:400])
                        continue
                    msg=json.loads(line[3:])
                    if msg[0]=='log':log(msg[1])
                    else:record(*msg[1:])
                code=proc.wait()
            except BaseException:
                if proc.poll() is None:proc.kill()
                raise
        if code or not target.exists():
            log(f'{stage} worker exit {code} (0x{code & 0xffffffff:08X}) | {device} | {timing}')
            errors.seek(0)
            detail=errors.read().decode('utf8','replace')[-3000:]
            if detail:log(detail)
            if not target.exists():return False
            log('Completed output survived worker shutdown. Checking saved file.')
    return True

def fallback(left,record,log):
    from detection import reject
    # A single-model rescue must meet the normal recovery confidence limits.
    rows=[]
    for r in left:
        a,b=pf.interval(r)
        if r.get('extra') and (reject(r) or pf.suspect(r) or r.get('edge')):
            record('single model excluded',a,b,r['text'])
            continue
        if rows and (pf.interval(rows[-1])[1]>a or
                     (r.get('extra') and r['text']==rows[-1]['text'] and r['start']-rows[-1]['start']<15)):continue
        rows.append(dict(r,evidence='Large-v3 fallback'))
    log(f'WARNING | Kotoba unavailable. Large-v3 fallback retained {len(rows)} cues. Review before burning.')
    return rows

def recognize(audio,offset,device,settings,record,log,primary_key=None):
    import numpy as np
    with tempfile.TemporaryDirectory(prefix='EvelK-speech-') as scratch:
        folder=Path(scratch)
        np.save(folder/'audio.npy',audio,allow_pickle=False)
        (folder/'job.json').write_text(json.dumps([offset,settings]),encoding='utf8')
        candidates=[]
        combine=settings.get('profile')==pf.ULTIMATE and settings.get('retry_unconfirmed') and settings.get('deep_whisper')
        readings,voice=[],[]
        def forward(event,a,b,detail=None):
            if settings.get('profile')==pf.ULTIMATE and stage_name[0]!='whisper':
                if event=='Silero detected':voice.append((a,b))
                sc.collect(readings,event,a,b,detail)
            if event=='review candidate' and settings.get('retry_unconfirmed'):candidates.append(detail)
            record(event,a,b,detail)
        stage_name=[None]
        def attempt(stage,dev,timing):
            stage_name[0]=stage
            checkpoint=len(readings),len(voice),len(candidates)
            record('worker start',offset,offset+len(audio)//16,dict(stage=stage,device=dev,timing=timing))
            ok=run(folder,stage,dev,timing,forward,log)
            if not ok:
                del readings[checkpoint[0]:]
                del voice[checkpoint[1]:]
                del candidates[checkpoint[2]:]
            record('worker complete' if ok else 'worker failed',offset,offset+len(audio)//16,stage)
            return ok
        import library_cache as lc
        import quality as qc
        target=folder/'primary.json'
        if primary_key and not settings.get('fresh'):
            try:
                data=lc.primary_data(primary_key)
                if data is not None:
                    if settings.get('profile')==pf.ULTIMATE:
                        if len(data)==2 and not combine:data=[*data,[],[]]
                        if len(data)!=4:raise ValueError('Cached primary missing evidence')
                        readings.extend(data[2])
                        voice.extend(data[3])
                        data=data[:2]
                        record('cached evidence',offset,offset+len(audio)//16,dict(readings=readings,voice=voice))
                    target.write_text(json.dumps(data),encoding='utf8')
                    log('Large-v3 cache hit | running secondary checks')
                    record('primary cache hit',offset,offset+len(audio)//16,len(data[0]))
            except (OSError,ValueError,KeyError,TypeError):pass
        reused=target.exists()
        if not reused and not attempt('primary',device,'word'):
            log('Retrying Large-v3 on CPU with segment timing.')
            if not attempt('primary','cpu','segment'):
                raise RuntimeError('Large-v3 failed twice. See the worker exit code in the Local report.')
        if primary_key and not reused:
            try:
                data=json.loads(target.read_text(encoding='utf8'))
                if settings.get('profile')==pf.ULTIMATE:data.extend([readings,voice])
                lc.write(lc.entry(primary_key),dict(key=primary_key,data=data,checksum=qc.signature([primary_key,data])))
            except OSError as e:log('Primary cache write skipped | '+str(e))
        def finish():
            stage='secondary'
            if settings.get('deep_whisper'):
                stage='whisper'
                if combine:
                    (folder/'readings.json').write_text(json.dumps([readings,voice]),encoding='utf8')
                if settings.get('retry_unconfirmed'):
                    (folder/'candidates.json').write_text(json.dumps(candidates),encoding='utf8')
                if not attempt(stage,device,'word') and not (device!='cpu' and attempt(stage,'cpu','word')):
                    raise RuntimeError('Whisper recovery failed. Retry with Whisper recovery disabled.')
            return json.loads((folder/(stage+'.json')).read_text(encoding='utf8'))
        if attempt('secondary',device,'segment'):
            return finish()
        if device!='cpu':
            log('Retrying Kotoba on CPU. Large-v3 results retained.')
            if attempt('secondary','cpu','segment'):
                return finish()
        if settings.get('deep_whisper'):raise RuntimeError('Secondary recognition failed before whisper recovery.')
        if settings.get('ai'):
            raise RuntimeError('Ultimate secondary pass failed. Primary progress retained when caching is enabled. Retry with AI denoising off.')
        left,_=json.loads((folder/'primary.json').read_text(encoding='utf8'))
        return fallback(left,record,log)

if __name__=='__main__':
    worker(Path(sys.argv[1]),*sys.argv[2:])
