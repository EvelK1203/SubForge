"""Read local diagnostics without loading a model, media file or API."""
from pathlib import Path
import json,sys
import speech_consensus as sc
from subtitles import stamp,render,save

def ms(value):
    h,m,s=value.split(':')
    return (int(h)*3600+int(m)*60)*1000+round(float(s.replace(',','.'))*1000)

def read(path,retain=False,limits=None):
    pool=[];voice=[];rows=[];lo=hi=None
    with path.open(encoding='utf-8-sig') as f:
        for line in f:
            x=json.loads(line)
            t,a,b,d=x['event'],ms(x['start']),ms(x['end']),x['detail']
            if t=='source':lo,hi=a,b
            elif t=='possible end credits' and limits is not None:limits.append(a)
            elif t=='cached evidence':
                pool.extend(d['readings'])
                voice.extend(d['voice'])
            elif t in ('Silero detected','gap voice'):voice.append((a,b))
            elif t in ('primary candidate','recovery candidate'):
                if retain or d.get('evidence')!='speech consensus':rows.append(d)
            else:sc.collect(pool,t,a,b,d)
    if hi is None or not rows or not pool:raise ValueError('A complete SubForge speech JSONL with accepted candidates is required.')
    return rows,pool,voice,lo,hi

def replay(path,log=print):
    limits=[]
    data=read(path,True,limits)
    events=[]
    def record(t,a,b,d):events.append(dict(event=t,start=stamp(a),end=stamp(b),detail=d))
    rows,pool,voice,lo,hi=data
    if any(x['method']=='detail original' for x in pool):
        from weighted_dialogue import extend
        result=extend(rows,pool,voice,lo,min(limits+[hi]),record,log)
    else:
        plan=sc.retry_targets(pool,rows,voice,[],lo,hi)
        record('replay retry suggestions',lo,hi,dict(intervals=plan))
        result=sc.combine(*data,record,log)
    new=[r for r in result if r not in rows]
    folder=path.parent/(path.stem+'-replay')
    index=1
    while folder.exists():
        index+=1
        folder=path.parent/(path.stem+'-replay-'+str(index))
    folder.mkdir()
    (folder/'decisions.json').write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding='utf8')
    save(folder/'combined.ja.srt',render(result,hi,False))
    if new:save(folder/'proposed.ja.srt',render(new,data[-1],False))
    log('Replay only. No new audio or model calls. Results in '+str(folder))
    return folder

if __name__=='__main__':
    if len(sys.argv)>1:paths=sys.argv[1:]
    else:
        import tkinter as tk
        from tkinter import filedialog
        root=tk.Tk();root.withdraw()
        paths=filedialog.askopenfilenames(title='Select SubForge speech diagnostics',filetypes=[('Speech diagnostics','*.jsonl')])
        root.destroy()
    failed=False
    for p in paths:
        try:replay(Path(p))
        except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError) as exc:
            print('Could not replay',p,exc)
            failed=True
    if failed:sys.exit(1)
