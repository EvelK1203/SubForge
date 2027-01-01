"""Optional Windows video queue. No changes to the original movie or third-party install."""
from pathlib import Path
import datetime, json, os, re, shutil, subprocess, sys, threading, time, traceback, queue
import library_cache as lc
import quality as qc

MODES=('Translate only','Restore only','Translate + restore')
MODELS={'Quality · Kiyo-LTX v1.2':'kiyo-ltx-v1.2','Fast · Kiyo-v4':'kiyo-v4'}
HOME=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'EvelK'/'VideoQueue190'

def read(p):
    return json.loads(p.read_text(encoding='utf8'))

def stamp(p):
    s=p.stat()
    return [s.st_size,s.st_mtime_ns]

def media(p):
    import av
    with av.open(str(p)) as h:
        v=h.streams.video[0]
        duration=h.duration/av.time_base if h.duration else float(v.duration*v.time_base)
        if duration<=0 or not v.codec_context.width or not v.codec_context.height:
            raise ValueError('Invalid video metadata')
        next(h.decode(video=0))
        return dict(seconds=duration,audio=len(h.streams.audio),width=v.codec_context.width,
                    height=v.codec_context.height,subtitles=len(h.streams.subtitles),bytes=p.stat().st_size)

def verify(before,after,embedded=False):
    if abs(before['seconds']-after['seconds'])>max(1,before['seconds']*.0002):
        raise ValueError('Duration changed. Inspect the local result.')
    if after['audio']<before['audio']:raise ValueError('Audio track missing')
    if embedded and not after['subtitles']:raise ValueError('Missing subtitle track')

def estimate(seconds,model):
    # Wide planning range only. Scene coverage, resolution and downloads vary.
    lo,hi=(1,5) if model.startswith('kiyo-ltx') else (.3,1.5)
    return f'{seconds*lo/60:.1f}–{seconds*hi/60:.1f} min'

def resources():
    import ctypes
    stats={}
    try:
        buf=(ctypes.c_uint64*8)()
        buf[0]=ctypes.sizeof(buf)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(buf)):
            stats['RAM MiB']=(buf[1]-buf[2])//1048576
            stats['Free RAM MiB']=buf[2]//1048576
    except (AttributeError,OSError):pass
    try:
        data=subprocess.check_output(['nvidia-smi','-i','0','--query-gpu=memory.used,utilization.gpu','--format=csv,noheader,nounits'],
            timeout=4,text=True,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        v,g=map(int,data.strip().split(','))
        stats.update({'VRAM MiB':v,'GPU %':g})
    except (OSError,ValueError,subprocess.SubprocessError):pass
    return stats

def find_cli():
    saved=HOME/'launcher.txt'
    if saved.is_file():
        p=Path(saved.read_text(encoding='utf8'))
        if p.is_file() and p.name.lower()=='kukkiri.cmd':return p
    return Path(os.environ.get('LOCALAPPDATA',''))/'Programs'/'kukkiri'/'kukkiri.cmd'

def setup(paths,model):
    from tkinter import messagebox,filedialog
    if not paths or any(p.suffix.lower()!='.mp4' or not p.is_file() for p in paths):
        raise ValueError('Choose one or more original MP4 files.')
    cli=find_cli()
    if not cli.is_file():
        name=filedialog.askopenfilename(title='Select the installed kukkiri.cmd',filetypes=[('Kukkiri','kukkiri.cmd')])
        if not name:return False
        cli=Path(name)
        if cli.name.lower()!='kukkiri.cmd' or not cli.is_file():raise ValueError('Choose kukkiri.cmd')
    if any(x in str(cli)+str(HOME) for x in '%^&!|<>'):raise ValueError('Use simple local install paths without shell symbols.')
    HOME.mkdir(parents=True,exist_ok=True)
    biggest=max(p.stat().st_size for p in paths)
    free=shutil.disk_usage(HOME).free
    if free<biggest*2:raise ValueError('Free local space for at least two movie copies.')
    if not messagebox.askokcancel('SubForge 1.9.0 beta • Video queue',
        f'{len(paths)} movie(s) • {model}\n{cli}\n\n'
        f'{free/2**30:.1f} GiB free on the local work drive. Allow extra space for weights, encoding and output copies.\n'
        'Use only authorized non-nude videos. Generated detail can be inaccurate. '
        'First use may download models. Keep the terminal open.\n\n'
        'New files go beside the source. The original stays untouched. Continue?'):return False
    (HOME/'launcher.txt').write_text(str(cli),encoding='utf8')
    return True

def translate_worker(folder):
    import local
    local.isolation.disable_telemetry()
    opts=read(folder.parent/'queue.json')['config']
    item=read(folder/'job.json')
    movie=Path(item['source'])
    opts[1].update(burn=None,open=False,show_batch=False)
    opts[8]=False
    def log(msg):print(msg,flush=True)
    log.srt_ready=lambda path:lc.write(folder/'translation.json',{'file':str(path),'stamp':stamp(path)})
    try:
        local.execute([movie],*opts[:4],log,*opts[4:])
    finally:
        try:
            used={opts[1].get('translation_model','qwen3:14b'),opts[1].get('reviewer'),local.MODEL}
            for active in local.api('ps')['models']:
                name=active.get('name')
                if name and name in used:local.opinion.release(local.api,name)
        except Exception as exc:log('Warning freeing Ollama memory: '+str(exc))
    if not (folder/'translation.json').exists():raise RuntimeError('Translation failed. Read translation.log.')

def run_tool(cmd,folder,logfile):
    with (folder/logfile).open('ab') as stream:
        ret=subprocess.run(cmd,cwd=folder,stdout=stream,stderr=subprocess.STDOUT)
    return ret.returncode

def restoration(folder,model):
    cli=find_cli()
    if not cli.is_file():raise FileNotFoundError('Install Kukkiri or select its launcher again.')
    if any(x in str(cli)+str(folder) for x in '%^&!|<>'):raise ValueError('Unsupported shell symbol in local path.')
    if model not in MODELS.values():raise ValueError('Unknown model')
    # Use only fixed filenames inside the local job directory.
    command=[os.environ['COMSPEC'],'/d','/v:off','/c','call',str(cli),'restore',str(folder/'input.mp4'),
             '--model',model,'-o',str(folder/'restored.mp4')]
    log=folder/'restore.log'
    if log.exists():log.rename(folder/f'restore-{time.time_ns()}.log')
    code=run_tool(command,folder,'restore.log')
    with log.open('rb') as f:
        f.seek(max(f.seek(0,2)-65536,0))
        text=f.read().decode(errors='replace')
    if 'skipped:' in text.lower() and not (folder/'restored.mp4').exists():return 'skipped'
    if code or not (folder/'restored.mp4').exists():raise RuntimeError('Kukkiri failed. See restore.log.')
    counts=re.findall(r'(\d+) of (\d+) frames restored',text)
    if counts and int(counts[-1][0])==0:return 'skipped'
    return 'restored' if counts else 'unconfirmed'

def deliver(src,dest):
    # Copy on the destination volume before the final non-replacing rename.
    if dest.exists():raise FileExistsError(str(dest))
    part=dest.with_name('.sf-'+str(time.time_ns())+'.partial')
    try:
        with part.open('xb') as out,src.open('rb') as inp:
            shutil.copyfileobj(inp,out,1024*1024)
            out.flush()
            os.fsync(out.fileno())
        if part.stat().st_size!=src.stat().st_size:raise IOError('Incomplete copy')
        if os.name=='nt':part.rename(dest)
        else:os.link(part,dest)
    finally:part.unlink(missing_ok=True)

def free_name(movie,suffix):
    for i in range(1,10000):
        base=movie.stem+'.restored'+('' if i==1 else '-'+str(i))
        name=movie.with_name(base+suffix)
        if not name.exists() and not name.with_suffix('.en.srt').exists():return name
    raise FileExistsError('Too many copies')

def create(paths,config,model):
    folder=HOME/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    paths=list(dict.fromkeys(p.absolute() for p in paths))
    for n,p in enumerate(paths):
        lc.write(folder/str(n)/'job.json',dict(source=str(p),stamp=stamp(p),state='Pending',times={}))
    lc.write(folder/'queue.json',dict(count=len(paths),model=model,config=config))
    return folder

def process(folder,plan,job,notify):
    movie=Path(job['source'])
    opts=plan['config']
    model=plan['model']
    def save():lc.write(folder/'job.json',job)
    def stage(label,work):
        job['state']=label
        save()
        notify(label)
        t=time.monotonic()
        try:return work()
        finally:
            job['times'][label]=round(time.monotonic()-t,2)
            save()
    if stamp(movie)!=job['stamp']:raise ValueError('Source changed. Start a new queue.')
    before=media(movie)
    job['original']=before
    job['estimate']=estimate(before['seconds'],model)
    if job.get('delivered') and job.get('destination'):
        output=Path(job['destination'])
        if not output.exists() or stamp(output)!=job['delivered']:
            job.pop('destination',None)
            job.pop('delivered',None)
    settings=opts[1] if opts else {}
    srt=None
    if opts:
        marker=folder/'translation.json'
        if not marker.exists():
            rc=stage('Translation',lambda:run_tool([sys.executable,'-u',str(Path(__file__).resolve()),'--translate',str(folder)],folder,'translation.log'))
            if rc or not marker.exists():raise RuntimeError('Translation failed. See translation.log.')
        ref=read(marker)
        srt=Path(ref['file'])
        if stamp(srt)!=ref['stamp']:raise ValueError('Subtitle changed. Review it and start a new queue.')
        from local import parse
        if not parse(srt):raise ValueError('Empty English transcript')
        job['english']=str(srt)
        save()
    scratch=folder/'input.mp4'
    clean=folder/'restored.mp4'
    if not job.get('restored_stamp') or not clean.exists() or stamp(clean)!=job['restored_stamp']:
        if clean.exists():clean.rename(folder/f'interrupted-{time.time_ns()}.mp4')
        if not scratch.exists() or stamp(scratch)!=job.get('copy_stamp'):
            scratch.unlink(missing_ok=True)
            if shutil.disk_usage(folder).free<2*before['bytes']:raise OSError('Insufficient local space for two copies')
            stage('Local copy',lambda:shutil.copyfile(movie,scratch))
            if scratch.stat().st_size!=before['bytes'] or stamp(movie)!=job['stamp']:raise OSError('Source changed during copy')
            job['copy_stamp']=stamp(scratch)
            save()
        result=stage('Restoration',lambda:restoration(folder,model))
        job['detection']=result
        if result=='skipped':
            job['state']='Skipped'
            save()
            scratch.unlink(missing_ok=True)
            clean.unlink(missing_ok=True)
            return
        meta=media(clean)
        verify(before,meta)
        job.update(restored_stamp=stamp(clean),restored=meta)
        save()
    scratch.unlink(missing_ok=True)
    src=clean
    if opts and (opts[8] or settings.get('burn')):
        if 'encoded' in job and Path(job['encoded']).exists() and stamp(Path(job['encoded']))==job['encoded_stamp']:
            src=Path(job['encoded'])
            if src.resolve().parent!=folder.resolve() or not src.name.startswith(('restored.hardsub','restored.subtitled')):
                raise ValueError('Unexpected intermediate path')
        else:
            if settings.get('burn'):
                from hardsub import burn
                src=stage('Hardcoding',lambda:burn(clean,srt,settings['burn']))
            else:
                from embed import mux
                ja=Path(str(srt)[:-7]+'.ja.srt') if opts[9] else None
                src=stage('Embedding',lambda:mux(clean,srt,ja,opts[10],mkv=settings.get('mkv',False)))
            verify(before,media(src),opts[8])
            job.update(encoded=str(src),encoded_stamp=stamp(src))
            save()
    if 'destination' not in job:
        job['destination']=str(free_name(movie,src.suffix))
        save()
    dest=Path(job['destination'])
    if not job.get('delivered'):
        if dest.exists():
            dest=free_name(movie,src.suffix)
            job['destination']=str(dest)
            save()
        if shutil.disk_usage(dest.parent).free<src.stat().st_size:raise OSError('Destination space too low')
        stage('Delivery',lambda:deliver(src,dest))
        job['delivered']=stamp(dest)
        save()
    if stamp(dest)!=job['delivered']:raise OSError('Delivered video changed. Inspect destination.')
    try:
        job['output']=media(dest)
        verify(before,job['output'],bool(opts and opts[8]))
    except Exception:
        job.pop('delivered',None)
        job.pop('destination',None)
        raise
    if opts and not opts[8] and not settings.get('burn'):
        sidecar=dest.with_suffix('.en.srt')
        if not sidecar.exists():deliver(srt,sidecar)
        if sidecar.read_bytes()!=srt.read_bytes():raise OSError('Existing English sidecar differs')
    job['state']='Done'
    save()
    for p in {src,clean}:
        try:p.unlink(missing_ok=True)
        except OSError:pass

def run(folder,send,stop):
    plan=read(folder/'queue.json')
    for n in range(plan['count']):
        if stop.is_set():break
        work=folder/str(n)
        job=read(work/'job.json')
        if job['state'] in ('Done','Skipped'):continue
        job.pop('error',None)
        def update(s):send((n,s,job.get('estimate','')))
        try:
            process(work,plan,job,update)
        except Exception as e:
            with (work/'errors.log').open('a',encoding='utf8') as f:traceback.print_exc(file=f)
            job.update(error=str(e),failed_stage=job['state'],state='Failed')
            lc.write(work/'job.json',job)
        update(job['state'])
    jobs=[read(folder/str(i)/'job.json') for i in range(plan['count'])]
    lc.write(folder/'summary.json',dict(model=plan['model'],jobs=jobs))
    return jobs

def dashboard(folder):
    import tkinter as tk
    from tkinter import ttk,messagebox
    import msvcrt
    lock=(folder/'active.lock').open('a+b')
    try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    except OSError:
        messagebox.showerror('Video queue','This queue is already running.')
        lock.close()
        return
    window=tk.Tk()
    window.title('SubForge 1.9.0 beta • Video queue')
    plan=read(folder/'queue.json')
    frame=ttk.Frame(window,padding=16)
    frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='Video queue    /    '+plan['model'],font=('Segoe UI',15,'bold')).pack(anchor='w')
    hardware=tk.StringVar(value='Checking available memory…')
    ttk.Label(frame,textvariable=hardware).pack(anchor='w',pady=8)
    table=ttk.Treeview(frame,columns=('movie','stage','estimate'),show='headings',height=9)
    for key,width,title in [('movie',360,'Movie'),('stage',140,'Stage'),('estimate',185,'Restoration estimate')]:
        table.heading(key,text=title)
        table.column(key,width=width)
    bar=ttk.Scrollbar(frame,command=table.yview)
    table.configure(yscrollcommand=bar.set)
    bar.pack(side='right',fill='y')
    table.pack(fill='both',expand=True)
    for i in range(plan['count']):
        job=read(folder/str(i)/'job.json')
        table.insert('','end',iid=str(i),values=(Path(job['source']).name,job['state'],job.get('estimate','')))
    stop=threading.Event()
    finish=threading.Event()
    events=queue.Queue()
    label=tk.StringVar(value='Estimates exclude translation, model downloads and final export.')
    ttk.Label(frame,textvariable=label,wraplength=665).pack(anchor='w',pady=7)
    def pause():
        if finish.is_set():window.destroy();return
        stop.set()
        label.set('Stopping after this movie. Resume from the main window.')
        pause_button.configure(state='disabled')
    pause_button=ttk.Button(frame,text='Stop after current movie',command=pause)
    pause_button.pack(side='left')
    ttk.Button(frame,text='Open local reports',command=lambda:os.startfile(folder)).pack(side='right')
    window.protocol('WM_DELETE_WINDOW',pause)
    def worker():
        try:
            jobs=run(folder,events.put,stop)
            counts={s:sum(j['state']==s for j in jobs) for s in ['Done','Skipped','Failed','Pending']}
            errors=[j['error'] for j in jobs if j.get('error')]
            text='   •   '.join(f'{k} {v}' for k,v in counts.items())
            if errors:text+='   '+errors[0][:180]
        except Exception as e:text='Stopped: '+str(e)
        events.put(('end',text))
    def monitor():
        peaks={}
        while not finish.is_set():
            values=resources()
            for k,v in values.items():
                if k!='Free RAM MiB':peaks[k]=max(peaks.get(k,0),v)
            events.put(('stats',values))
            try:lc.write(folder/'resources.json',dict(latest=values,session_peaks=peaks))
            except OSError:pass
            finish.wait(3)
    def poll():
        while not events.empty():
            msg=events.get()
            if msg[0]=='stats':
                hardware.set('    '.join(f'{k} {v}' for k,v in msg[1].items()) or 'Resource monitoring unavailable')
            elif msg[0]=='end':
                finish.set()
                label.set(msg[1])
                pause_button.configure(text='Close',state='normal')
                return
            else:
                n,s,estimate=msg
                table.set(str(n),'stage',s)
                table.set(str(n),'estimate',estimate)
                table.see(str(n))
        window.after(300,poll)
    threading.Thread(target=monitor,daemon=True).start()
    threading.Thread(target=worker).start()
    poll()
    window.mainloop()
    lock.close()

def choose_resume():
    from tkinter import filedialog
    if not HOME.exists():raise ValueError('No saved video queues yet.')
    path=filedialog.askopenfilename(title='Choose queue.json inside a dated folder',initialdir=HOME,filetypes=[('Video queue','queue.json')])
    if not path:return
    file=Path(path).resolve()
    if file.name!='queue.json' or file.parent.parent!=HOME.resolve():raise ValueError('Select a local SubForge video queue.')
    plan=read(file)
    if plan['model'] not in MODELS.values():raise ValueError('Invalid queue')
    pending=[]
    for n in range(plan['count']):
        item=read(file.parent/str(n)/'job.json')
        if item['state'] not in ('Done','Skipped'):pending.append(Path(item['source']))
    if not pending:raise ValueError('That queue is complete.')
    if setup(pending,plan['model']):return file.parent

if __name__=='__main__' and sys.argv[1:2]==['--translate']:
    translate_worker(Path(sys.argv[2]))
