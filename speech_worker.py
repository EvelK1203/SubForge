"""Run each native recognizer in a disposable interpreter. Never import the GUI."""
import os, sys, json, tempfile, subprocess
from pathlib import Path
from collections import Counter
import maximum, profiles as pf

def worker(folder,stage,device,timing):
    import numpy as np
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
    if stage=='primary':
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
        def attempt(stage,dev,timing):
            record('worker start',offset,offset+len(audio)//16,dict(stage=stage,device=dev,timing=timing))
            ok=run(folder,stage,dev,timing,record,log)
            record('worker complete' if ok else 'worker failed',offset,offset+len(audio)//16,stage)
            return ok
        import library_cache as lc
        import quality as qc
        target=folder/'primary.json'
        if primary_key and not settings.get('fresh'):
            try:
                doc=json.loads(lc.entry(primary_key).read_text(encoding='utf8'))
                if doc['key']==primary_key and doc['checksum']==qc.signature([primary_key,doc['data']]):
                    target.write_text(json.dumps(doc['data']),encoding='utf8')
                    log('Large-v3 cache hit | running secondary checks')
                    record('primary cache hit',offset,offset+len(audio)//16,len(doc['data'][0]))
            except (OSError,ValueError,KeyError,TypeError):pass
        reused=target.exists()
        if not reused and not attempt('primary',device,'word'):
            log('Retrying Large-v3 on CPU with segment timing.')
            if not attempt('primary','cpu','segment'):
                raise RuntimeError('Large-v3 failed twice. See the worker exit code in the Local report.')
        if primary_key and not reused:
            try:
                data=json.loads(target.read_text(encoding='utf8'))
                lc.write(lc.entry(primary_key),dict(key=primary_key,data=data,checksum=qc.signature([primary_key,data])))
            except OSError as e:log('Primary cache write skipped | '+str(e))
        if attempt('secondary',device,'segment'):
            return json.loads((folder/'secondary.json').read_text(encoding='utf8'))
        if device!='cpu':
            log('Retrying Kotoba on CPU. Large-v3 results retained.')
            if attempt('secondary','cpu','segment'):
                return json.loads((folder/'secondary.json').read_text(encoding='utf8'))
        if settings.get('ai'):
            raise RuntimeError('Ultimate secondary pass failed. Primary progress retained when caching is enabled. Retry with AI denoising off.')
        left,_=json.loads((folder/'primary.json').read_text(encoding='utf8'))
        return fallback(left,record,log)

if __name__=='__main__':
    import isolation
    isolation.disable_telemetry()
    worker(Path(sys.argv[1]),*sys.argv[2:])
