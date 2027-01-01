"""Local per-run status. Times are wall seconds. ETA uses completed jobs this run."""
import time,datetime,threading
import quality as qc,library_cache as lc

class Monitor:
    def __init__(self,paths,log):
        self.log=log
        self.report=qc.reports()/datetime.datetime.now().strftime('Batch-%Y%m%d-%H%M%S-%f.json')
        self.start=time.monotonic()
        self.jobs={p:dict(input=str(p),status='queued',seconds={}) for p in paths}
        self.active=None
        self.lock=threading.RLock()
        self.warned=False
        self.log('Batch status | '+str(self.report))
        self.log('Open live progress | '+str(self.report.with_suffix('.html')))
        self.publish()
    def publish(self):
        with self.lock:
            now=datetime.datetime.now().astimezone()
            items=list(self.jobs.values())
            done=sum(x['status']=='OK' for x in items)
            failed=sum(x['status']=='FAILED' for x in items)
            sample=[x['processing'] for x in items if x['status']=='OK' and 'processing' in x and not x.get('reused')]
            remaining=len(items)-done-failed
            eta=None
            if sample and remaining:
                elapsed=time.monotonic()-self.processing if self.active is not None and self.job()['status']=='processing' else 0
                seconds=sum(sample)/len(sample)*remaining-elapsed
                if seconds>0:eta=(now+datetime.timedelta(seconds=seconds)).isoformat(timespec='seconds')
            self.eta=eta
            doc=dict(updated=now.isoformat(timespec='seconds'),elapsed=round(time.monotonic()-self.start,1),
                total=len(items),completed=done,failed=failed,remaining=remaining,estimated_finish=eta,items=items)
            if self.active is not None:
                doc.update(current=str(self.active),stage=self.stage,stage_elapsed=round(time.monotonic()-self.since,1))
            try:
                lc.write(self.report,doc)
                page(self.report.with_suffix('.html'),doc)
            except OSError as e:
                if not self.warned:self.log('Batch status write failed | '+str(e));self.warned=True
    def job(self):return self.jobs[self.active]
    def begin(self,p,stage):
        with self.lock:
            self.active=p;self.stage=stage;self.since=self.processing=time.monotonic()
            self.job()['status']='speech' if stage=='transcription' else 'processing'
            self.log(f'Batch file {list(self.jobs).index(p)+1}/{len(self.jobs)} | {stage} | {p.name}')
            self.publish()
    def record(self):
        t=round(time.monotonic()-self.since,2)
        self.job()['seconds'][self.stage]=t
        self.log(f'Stage time | {self.stage} | {t:.2f}s')
    def change(self,stage):
        with self.lock:
            self.record();self.stage=stage;self.since=time.monotonic();self.publish()
    def speech_done(self,ok):
        with self.lock:
            self.record();self.job()['status']='transcribed' if ok else 'speech unavailable'
            self.active=None;self.publish()
    def finish(self,p,result):
        with self.lock:
            item=self.jobs[p]
            if self.active==p:
                self.record();self.active=None
                item['processing']=round(time.monotonic()-self.processing,2)
            item.update({k:result[k] for k in ('status','detail','quality','warning','audio','reused') if k in result})
            item['total_seconds']=round(sum(item['seconds'].values()),2)
            self.publish()
            count=sum(x['status'] in ('OK','FAILED') for x in self.jobs.values())
            label='complete' if count==len(self.jobs) else 'finish estimate '+(self.eta or 'pending')
            self.log(f'Batch progress | {count}/{len(self.jobs)} processed | {label}')

def page(path,doc):
    """Local HTML snapshot. Inline branding with no scripts or network requests."""
    import html,os,tempfile
    from pathlib import Path
    import base64
    logo = ''
    try:
        data = (Path(__file__).with_name('assets') / 'subforge-small.png').read_bytes()
        src = 'data:image/png;base64,' + base64.b64encode(data).decode('ascii')
        logo = f'<img src="{src}" width="72" height="72" alt="" style="float:right">'
    except OSError:
        pass
    esc=html.escape
    def duration(s):return str(datetime.timedelta(seconds=round(s)))
    running=doc['remaining']>0
    refresh='<meta http-equiv="refresh" content="15">' if running else ''
    current=doc.get('current')
    stage=doc.get('stage','Preparing' if running else 'Finished')
    eta=doc.get('estimated_finish')
    finish=datetime.datetime.fromisoformat(eta).strftime('%a %H:%M') if eta else ('Estimating' if running else 'Complete')
    cards=''.join(f'<div>{k}<strong>{v}</strong></div>' for k,v in [
        ('Completed',str(doc['completed'])+' / '+str(doc['total'])),('Failed',doc['failed']),('Elapsed',duration(doc['elapsed'])),('Estimated finish',finish)])
    lines=[]
    for i,item in enumerate(doc['items'],1):
        active=item['input']==current
        status=stage if active else item['status']
        name=esc(Path(item['input']).name)
        sec=item['seconds']
        clock=sum(sec.values())+(doc.get('stage_elapsed',0) if active else 0)
        note=item.get('detail','') if status=='FAILED' else item.get('warning','')
        info=' · '.join(f'{esc(k)} {duration(v)}' for k,v in sec.items())
        quality=item.get('quality',{})
        if note:info+='<br>'+esc(str(note))
        css='live' if active else 'bad' if status=='FAILED' else ''
        lines.append(f'<tr class="{css}"><td>{i}</td><td>{name}<small>{info}</small></td><td>{esc(status)}</td><td>{quality.get("cues","—")}</td><td>{duration(clock)}</td></tr>')
    stamp=datetime.datetime.fromisoformat(doc['updated']).strftime('%Y-%m-%d %H:%M:%S')
    text="""<!doctype html><html lang="en"><meta charset="utf-8">"""+refresh+"""<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SubForge · Batch progress</title><style>
body{background:#101e2b;color:#ecf4fa;font:15px/1.5 "Segoe UI",sans-serif;max-width:1150px;margin:3% auto;padding:0 3%}
header,small{color:#abc2d4}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:24px 0}
section div{padding:16px;background:#20374b;border-radius:10px}strong{font-size:24px;display:block;color:#67e8c7}
table{width:100%;border-collapse:collapse}td,th{padding:12px 8px;text-align:left;border-bottom:1px solid #355166}
td:nth-child(2){overflow-wrap:anywhere}small{display:block}.live{background:#174751}.bad{color:#ffb098}
</style>""" + logo + """<header>EvelK &nbsp; / &nbsp; SubForge 1.9.0 beta</header>"""
    text+=f'<h1>Batch progress</h1><header>Updated {stamp} · Local time</header><section>{cards}</section>'
    text+='<table><thead><tr><th>#</th><th>File and stage times</th><th>Status</th><th>Cues</th><th>Time</th></tr></thead><tbody>'+''.join(lines)+'</tbody></table>'
    text+='<p>Finish estimates use completed translation jobs in this batch. Check the update time if processing stops.</p></html>'
    with tempfile.NamedTemporaryFile(dir=path.parent,mode='w',encoding='utf8',delete=False) as f:
        tmp=Path(f.name);f.write(text)
    try:os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
