"""Keep in-flight writes off mapped drives. Legacy files are read-only."""
import json,os,time,tempfile
from pathlib import Path
import quality as qc

def slots(old):
    base=qc.reports().parent/'Progress15'
    tag=qc.signature(os.path.normcase(str(old.absolute())))
    return [base/(tag+s) for s in ('.json','.backup.json')]

def exists(old):
    return any(p.is_file() for p in slots(old)+[old,old.with_suffix('.partial')])

def load(old,key,n,log):
    found=[]
    for p in slots(old)+[old,old.with_suffix('.partial')]:
        try:
            s=json.loads(p.read_text(encoding='utf-8-sig'))
            if s['key']!=key:
                log('Ignoring different job '+str(p))
                continue
            done=s['done']
            checked=s['checked']
            if not isinstance(done,dict) or not isinstance(checked,list):raise ValueError('bad progress format')
            if any(not k.isdecimal() or not 1<=int(k)<=n or str(int(k))!=k or
                   not isinstance(v['en'],str) or not v['en'].strip() or type(v['unsure'])!=bool
                   for k,v in done.items()):raise ValueError('bad draft')
            if any(type(i)!=int or str(i) not in done for i in checked):raise ValueError('bad review ID')
            rank=(len(done),len(set(checked)),len(s.get('rescues',{})),p.stat().st_mtime_ns)
            found.append((rank,p,s))
        except FileNotFoundError:continue
        except (OSError,ValueError,TypeError,KeyError) as exc:log(f'Ignoring unreadable progress {p} | {exc}')
    if not found:return dict(key=key,done={},checked=[])
    rank,p,s=max(found,key=lambda x:x[0])
    log(f'Resuming {rank[0]}/{n} drafts, {rank[1]} checked | {p}')
    return s

def store(old,state,log):
    paths=slots(old)
    paths[0].parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=paths[0].parent,mode='w',encoding='utf8',delete=False) as f:
        tmp=Path(f.name)
        json.dump(state,f,ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    for delay in (0,.1,.3,.8,1.6):
        if delay:time.sleep(delay)
        for i,p in enumerate(paths):
            try:os.replace(tmp,p)
            except OSError as exc:
                reason=str(exc)
                continue
            if i:log('Local checkpoint busy. Saved alternate copy '+str(p))
            return
    raise OSError(f'Cannot save local progress. Latest copy retained at {tmp} | {reason}')

def clear(old,log):
    for p in slots(old):
        try:p.unlink(missing_ok=True)
        except OSError as exc:log(f'Cleanup skipped | {exc}')

def publish(path,text,log):
    from subtitles import save
    for delay in (0,.2,.6,1.2):
        if delay:time.sleep(delay)
        try:
            save(path,text)
            return True
        except FileExistsError:raise
        except OSError as exc:reason=str(exc)
    folder=qc.reports().parent/'RecoveredOutputs'
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/(str(time.time_ns())+'-'+path.name)
    save(dest,text)
    log(f'Output folder unavailable | {reason} | Local copy {dest}')
    return dest
