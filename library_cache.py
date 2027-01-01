"""Private speech cache. Paths and dialogue stay in the local user profile."""
import json,os,time,tempfile
from pathlib import Path
import quality as qc

def home():return qc.reports().parent/'SpeechCache18'
def write(p,doc):
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,mode='w',encoding='utf8',delete=False) as f:
        tmp=Path(f.name)
        json.dump(doc,f,ensure_ascii=False)
    try:os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)

def identity(p,s,track,engine,seconds):
    st=p.stat()
    speech={k:s.get(k) for k in ('profile','level','bypass','recover','gap','adaptive','whisper','ai')}
    if s.get("retry_unconfirmed"):speech["retry_unconfirmed"]=1
    if s.get("deep_whisper"):speech["deep_whisper"]=3
    if s.get("deep_whisper") and s.get("retry_unconfirmed") and s.get("profile")=="Ultimate Accuracy":
        speech["consensus"]=3
    for k in ("timing_support","whisper_review","short_whispers"):
        if s.get(k):speech[k]=True
    return [os.path.normcase(str(p.absolute())),st.st_size,st.st_mtime_ns,track,engine,speech,s['start'],seconds or 0]

def entry(key):return home()/(qc.signature(key)+'.json')

def put(p,s,track,engine,seconds,text,log):
    try:
        key=identity(p,s,track,engine,seconds)
        write(entry(key),dict(key=key,text=text,checksum=qc.signature([key,text])))
        log('Speech cache saved | '+p.name)
    except OSError as e:log('Cache write skipped | '+str(e))

def primary_identity(p,s,track,engine,seconds):
    key=identity(p,s,track,engine,seconds)
    key[5]={k:v for k,v in key[5].items() if k not in ('adaptive','whisper','ai','deep_whisper','timing_support','whisper_review','short_whispers','retry_unconfirmed')}
    key[5].pop('consensus',None)
    key[5]['phase']='primary'
    if s.get('profile')=='Ultimate Accuracy':key[5]['evidence_version']=1
    return key

def primary_data(key):
    doc=json.loads(entry(key).read_text(encoding='utf8'))
    if doc['key']==key and doc['checksum']==qc.signature([key,doc['data']]):
        return doc['data']

def find(p,s,track,engine,seconds,log):
    if not s.get('cache',True) or s.get('fresh'):return
    key=identity(p,s,track,engine,seconds)
    full=key[:-2]+[0,0]
    for k in ([full,key] if key!=full else [key]):
        try:
            d=json.loads(entry(k).read_text(encoding='utf8'))
            if d['key']!=k or qc.signature([k,d['text']])!=d['checksum']:raise ValueError('checksum mismatch')
            log('Speech cache hit | '+('full timeline for preview' if k!=key else 'exact range')+' | '+p.name)
            return d['text'],k!=key
        except FileNotFoundError:pass
        except (OSError,ValueError,KeyError,TypeError) as e:log('Ignored invalid cache | '+str(e))
    log('Speech cache miss | '+p.name)

def manage(parent):
    import tkinter as tk
    from tkinter import ttk,messagebox
    w=tk.Toplevel(parent)
    w.title('Japanese transcript cache')
    tree=ttk.Treeview(w,columns=('file','profile','range','size'),show='headings',selectmode='extended')
    for key,title,size in [('file','Movie',300),('profile','Profile',165),('range','Start / duration (s)',155),('size','KB',70)]:
        tree.heading(key,text=title);tree.column(key,width=size)
    bar=ttk.Scrollbar(w,command=tree.yview)
    bar.pack(side='right',fill='y')
    tree.configure(yscrollcommand=bar.set)
    tree.pack(fill='both',expand=True)
    entries={}
    def refresh():
        tree.delete(*tree.get_children())
        entries.clear()
        for p in home().glob('*.json'):
            try:
                d=json.loads(p.read_text(encoding='utf8'))['key']
                values=(Path(d[0]).name,d[5]['profile']+(' / primary' if 'phase' in d[5] else ' / AI' if d[5].get('ai') else ''),str(d[6])+' / '+str(d[7] or 'end'),round(p.stat().st_size/1024,1))
                entries[tree.insert('','end',values=values)]=p
            except (OSError,ValueError,KeyError,TypeError,IndexError):continue
    def delete():
        items=tree.selection()
        if items and messagebox.askyesno('Remove cached transcripts?',f'Remove {len(items)} selected cache entries? Movies, subtitles and reports stay in place.',parent=w):
            try:
                for i in items:entries[i].unlink(missing_ok=True)
            except OSError as e:messagebox.showerror('Cache',str(e),parent=w)
            refresh()
    refresh()
    ttk.Button(w,text='Remove selected transcripts',command=delete).pack(pady=8)

def queuefile():return qc.reports().parent/'Unfinished190beta.json'
def queue(paths,config,log):
    try:
        if not paths:queuefile().unlink(missing_ok=True)
        else:write(queuefile(),dict(paths=list(map(str,paths)),config=config))
    except OSError as exc:log('Could not update batch list | '+str(exc))
