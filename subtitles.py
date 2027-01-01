"""Local Japanese MP4 subtitles for Windows."""
import sys, subprocess, textwrap, tempfile, traceback, os
from pathlib import Path

def stamp(ms):
    minutes, rest = divmod(ms, 60000)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02}:{minutes:02}:{rest//1000:02},{rest%1000:03}'

def render(segments, limit, english):
    blocks = []
    last = 0
    for seg in segments:
        line = ' '.join(seg['text'].split())
        start = max(last, round(seg['start']*1000))
        end = min(limit, round(seg['end']*1000))
        if not line or end <= start:
            continue
        if english:
            line = textwrap.fill(line, 42, break_long_words=False, break_on_hyphens=False)
        blocks.append(f'{len(blocks)+1}\n{stamp(start)} --> {stamp(end)}\n{line}\n\n')
        last = end
    if not blocks:
        raise ValueError('No usable dialogue detected. Check the selected audio track.')
    return ''.join(blocks)

def save(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        temp.write_text(content, encoding='utf-8-sig')
        if path.exists():
            raise FileExistsError(path)
        temp.rename(path)  # Windows refuses replacement
    finally:
        temp.unlink(missing_ok=True)

def decode(exe, video, track, sample, start=0, normalize=False):
    import numpy as np
    args = [exe,'-nostdin','-v','error','-i',str(video),'-map',f'0:a:{track}']
    if start:args[4:4]=['-ss',str(start)]
    if sample:
        args.extend(['-t',str(sample)])
    if normalize:
        args+=['-af','aresample=16000,dynaudnorm=f=200:g=9:p=0.92:m=8:t=0.003']
    p = subprocess.run(args+['-ac','1','-ar','16000','-f','s16le','pipe:1'],capture_output=True)
    if p.returncode or not p.stdout:
        raise ValueError(p.stderr.decode(errors='replace') or 'No audio found')
    if p.stderr:
        print(p.stderr.decode(errors='replace'))
    return np.frombuffer(p.stdout,dtype='<i2').astype('float32') / 32768

def jobs(paths, recurse, both, sample, compare=False):
    seen = set()
    for path in paths:
        items = (path.rglob('*') if recurse else path.iterdir()) if path.is_dir() else [path]
        for movie in items:
            if movie.suffix.lower() != '.mp4' or not movie.is_file() or movie in seen:
                continue
            seen.add(movie)
            todo = []
            for code in (['en','ja'] if both else ['en']):
                out = movie.with_suffix(('.classic13' if compare else '')+(f'.preview{sample}s' if sample else '')+'.'+code+'.srt')
                if out.exists() or (not compare and not sample and code=='ja' and movie.with_suffix('.jp.srt').exists()) or (not compare and not sample and code=='en' and movie.with_suffix('.srt').exists()):
                    print('Skipping existing subtitles for', movie, code)
                else:
                    todo.append((code,out))
            if todo:
                yield movie,todo

import re, time, datetime
from collections import Counter

def speech(audio, sensitive):
    from faster_whisper.vad import get_speech_timestamps, VadOptions
    spans = get_speech_timestamps(audio, VadOptions(
        threshold=.34 if sensitive else .50, min_speech_duration_ms=110 if sensitive else 200,
        max_speech_duration_s=26, min_silence_duration_ms=550, speech_pad_ms=320))
    groups = []
    for s in spans:
        a,b = s['start'],min(len(audio),s['end'])
        if b<=a:
            continue
        if groups and a-groups[-1][1]<=24000 and b-groups[-1][0]<=448000:
            groups[-1][1]=b
        else:
            groups.append([a,b])
    return groups

def clean(rows, code, cap, report):
    counts = Counter()
    kept = []
    prev, last, run = '', -100, 0
    for row in rows:
        t = ' '.join(row['text'].split())
        a,b = row['start'],row['end']
        d = b-a
        key = ''.join(c for c in t.casefold() if c.isalnum())
        run = run+1 if key==prev and a-last<1.5 else 1
        prev,last = key,b
        weak = row.get('avg_logprob',0)<-0.85
        noise = row.get('no_speech_prob',0)>.55
        reason = ''
        if d<=0 or not key:
            reason='empty or symbols'
        elif d>=15 and key in {'おやすみなさい','お疲れ様でした','ご視聴ありがとうございました','goodnight','thankyouforwatching'}:
            reason='extended stock phrase'
        elif code=='en' and re.search('[ぁ-ヿ一-鿿]',t) and not re.search('[a-zA-Z]',t):
            reason='untranslated'
        elif weak and noise:
            reason='low confidence and likely silence'
        elif run>=3 and (weak or noise or row.get('compression_ratio',0)>2.4):
            reason='low confidence repetition'
        if reason:
            counts['removed']+=1
            report(f'{stamp(round(a*1000))} removed | {reason} | {t}')
            continue
        if run>=3 or weak or re.search(r'watching|subscribe|ご視聴|次回予告|チャンネル登録',t,re.I):
            counts['review']+=1
            report(f'{stamp(round(a*1000))} review | {t}')
        if cap and d>cap:
            counts['shortened']+=1
            report(f'{stamp(round(a*1000))} shortened from {d:.1f}s | {t}')
            b=a+cap
        kept.append(dict(row,start=a,end=b,text=t))
    report(f"{code}: {len(kept)} retained, {counts['removed']} removed, {counts['review']} flagged, {counts['shortened']} shortened")
    return kept

def recognize(model,audio,groups,code):
    from tqdm import tqdm
    for x,y in tqdm(groups,desc=code,unit='group'):
        segments,_=model.transcribe(audio[x:y],language='ja',task='translate' if code=='en' else 'transcribe',
            temperature=0.0,beam_size=5,condition_on_previous_text=False,
            no_speech_threshold=.55,log_prob_threshold=-1.0,vad_filter=False)
        for s in segments:
            yield dict(start=x/16000+max(0,s.start),end=min(y/16000,x/16000+s.end),
                       text=s.text,avg_logprob=s.avg_logprob,no_speech_prob=s.no_speech_prob,
                       compression_ratio=s.compression_ratio)

def process(queue,track,sample,cpu,sensitive,cap,log,engine='large-v3'):
    import ctranslate2, imageio_ffmpeg
    from faster_whisper import WhisperModel
    device='cpu'
    if not cpu and ctranslate2.get_cuda_device_count():
        device='cuda'
    if device=='cuda':
        try:
            info=subprocess.check_output(['nvidia-smi','--query-gpu=name,driver_version','--format=csv,noheader'],timeout=8)
            log('GPU inventory: '+info.decode(errors='replace').strip())
        except (OSError,subprocess.SubprocessError):
            log('GPU name unavailable')
    mode='float16' if device=='cuda' else 'int8'
    log(f'Faster-Whisper {engine} | {device} {mode} | track {track+1} | preview {sample} | sensitive {sensitive} | cap {cap}s')
    success=failures=0
    model=None
    for i,(movie,outputs) in enumerate(queue,1):
        started=time.monotonic()
        log(f'[{i}/{len(queue)}] {movie}')
        try:
            audio=decode(imageio_ffmpeg.get_ffmpeg_exe(),movie,track,sample)
            log('Detecting speech...')
            groups=speech(audio,sensitive)
            log(f'{len(audio)/16000:.1f}s audio | {len(groups)} groups | {sum(b-a for a,b in groups)/16000:.1f}s sent for recognition including padding')
            if not groups:
                log('No speech detected. Check track or try sensitive mode. No subtitles written.')
                continue
            if model is None:
                log('Loading '+engine+' on '+device+' ...')
                try:
                    model=WhisperModel(engine,device=device,compute_type=mode,local_files_only=True)
                except OSError as err:
                    raise RuntimeError('Missing model. Run Prepare Models.cmd or Prepare Kotoba.cmd online first.') from err
                log('Speech model loaded on '+str(model.model.device))
            for code,out in outputs:
                log('Generating '+out.name)
                rows=clean(recognize(model,audio,groups,code),code,cap,log)
                if not rows:
                    log('No usable dialogue. No SRT written.')
                    continue
                save(out,render(rows,len(audio)//16,code=='en'))
                log('Saved '+str(out))
                success+=1
        except Exception:
            log(traceback.format_exc())
            failures+=1
        finally:
            log(f'Movie elapsed: {datetime.timedelta(seconds=round(time.monotonic()-started))}')
    log(f'Finished. {success} subtitle files saved. {failures} movies with errors.')

def run(queue,*args):
    folder=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'EvelK'/'SubtitleReports'
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/datetime.datetime.now().strftime('Run-%Y%m%d-%H%M%S-%f.txt')
    print('Report:',path)
    started=time.monotonic()
    with path.open('x',encoding='utf-8-sig') as f:
        def log(msg):
            print(msg,flush=True)
            print(msg,file=f,flush=True)
        try:
            log('EvelK 1.3 | '+str(datetime.datetime.now()))
            process(queue,*args,log)
        except BaseException:
            log(traceback.format_exc())
            raise
        finally:
            log(f'Total time: {datetime.timedelta(seconds=round(time.monotonic()-started))}')
            print('Report:',path)

def main():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root = tk.Tk()
    root.title('SubForge 1.9.0 beta  /  Classic')
    from branding import window_logo
    root.configure(bg='#13283b')
    tk.Label(root,text='Japanese  →  English',font=('Segoe UI',19,'bold'),bg='#13283b',
             fg='white',pady=16, **window_logo(root)).pack()
    frame = ttk.Frame(root,padding=20)
    frame.pack(fill='both',expand=True)
    paths = list(map(Path,sys.argv[1:]))
    status = tk.StringVar()
    def choose(folder):
        selected = filedialog.askdirectory() if folder else filedialog.askopenfilenames(filetypes=[('Movies','*.mp4')])
        if selected:
            paths[:] = [Path(selected)] if folder else list(map(Path,selected))
        status.set(str(paths[0]) if len(paths)==1 else f'{len(paths)} items selected')
    row = ttk.Frame(frame)
    row.pack(fill='x')
    for i,title in enumerate(['Choose MP4 files','Choose a folder']):
        ttk.Button(row,text=title,command=lambda i=i: choose(i)).pack(side='left',expand=True,fill='x')
    status.set(str(paths[0]) if len(paths)==1 else f'{len(paths)} items selected')
    ttk.Label(frame,textvariable=status,wraplength=420).pack(anchor='w',pady=12)
    options = []
    for label in ['Also create Japanese subtitles (second pass)',
                  'Include subfolders','Force CPU processing (slower)',
                  'Comparison copy (.classic13) — keep previous subtitles',
                  'Sensitive speech detection for quiet dialogue']:
        var = tk.BooleanVar()
        options.append(var)
        ttk.Checkbutton(frame,text=label,variable=var).pack(anchor='w',pady=3)
    minutes=tk.StringVar(value='0')
    ttk.Label(frame,text='Preview minutes (0 = full movie)').pack()
    ttk.Entry(frame,textvariable=minutes,width=8).pack()
    cap = tk.StringVar(value='8')
    ttk.Label(frame,text='Maximum seconds per subtitle (0 = unlimited)').pack(anchor='w',pady=(10,3))
    ttk.Spinbox(frame,from_=0,to=30,textvariable=cap,width=5).pack(anchor='w')
    def reports():
        folder=Path(os.environ['LOCALAPPDATA'])/'EvelK'/'SubtitleReports'
        folder.mkdir(parents=True,exist_ok=True)
        os.startfile(str(folder))
    ttk.Button(frame,text='Open run reports',command=reports).pack(anchor='e')
    track = tk.StringVar(value='1')
    ttk.Label(frame,text='Japanese audio track number (1 = first audio track)').pack(anchor='w',pady=(12,3))
    ttk.Spinbox(frame,from_=1,to=99,textvariable=track,width=5).pack(anchor='w')
    ttk.Label(frame,text='Large-v3   /   Existing subtitles are skipped.\nProgress appears in the console window.').pack(anchor='w',pady=14)
    config = []
    def start():
        if not cap.get().isdecimal() or not 0<=int(cap.get())<=30:
            messagebox.showinfo('Display limit','Enter 0 to 30 seconds.')
            return
        if not paths or not track.get().isdecimal() or not 1<=int(track.get())<=99:
            messagebox.showinfo('Check selection','Choose files or a folder and a valid track number.')
            return
        try:
            seconds=round(float(minutes.get())*60)
            if not 0<=seconds<=86400 or (seconds==0 and float(minutes.get())!=0):raise ValueError()
        except (ValueError,OverflowError):
            messagebox.showerror('Preview','Enter 0 for full or 1 second to 1440 minutes.');return
        config.extend([seconds]+[v.get() for v in options]+[int(track.get())-1,int(cap.get())])
        root.destroy()
    ttk.Button(frame,text='Create subtitles',command=start).pack(fill='x',ipady=5)
    root.mainloop()
    if config:
        sample,both,recurse,cpu,compare,sensitive,index,limit = config
        queue = list(jobs(paths,recurse,both,sample,compare))
        if queue:
            run(queue,index,sample,cpu,sensitive,limit)
        else:
            print('No pending MP4 files.')

if __name__=='__main__':
    sys.stdout.reconfigure(errors="replace")
    main()
