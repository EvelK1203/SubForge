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

def decode(exe, video, track, sample):
    import numpy as np
    args = [exe,'-nostdin','-v','error','-i',str(video),'-map',f'0:a:{track}']
    if sample:
        args.extend(['-t','300'])
    p = subprocess.run(args+['-ac','1','-ar','16000','-f','s16le','pipe:1'],capture_output=True)
    if p.returncode or not p.stdout:
        raise ValueError(p.stderr.decode(errors='replace') or 'No audio found')
    if p.stderr:
        print(p.stderr.decode(errors='replace'))
    return np.frombuffer(p.stdout,dtype='<i2').astype('float32') / 32768

def jobs(paths, recurse, both, sample):
    seen = set()
    for path in paths:
        items = (path.rglob('*') if recurse else path.iterdir()) if path.is_dir() else [path]
        for movie in items:
            if movie.suffix.lower() != '.mp4' or not movie.is_file() or movie in seen:
                continue
            seen.add(movie)
            todo = []
            for code in (['en','ja'] if both else ['en']):
                out = movie.with_suffix(('.preview' if sample else '')+'.'+code+'.srt')
                if out.exists() or (not sample and code=='en' and movie.with_suffix('.srt').exists()):
                    print('Skipping existing subtitles for', movie, code)
                else:
                    todo.append((code,out))
            if todo:
                yield movie,todo

def process(queue, track, sample, cpu):
    import torch, whisper, imageio_ffmpeg
    device = 'cpu'
    if not cpu:
        try:
            if torch.cuda.is_available():
                print('GPU:', torch.cuda.get_device_name(0))
                torch.ones(1,device='cuda').add_(1).item()
                device = 'cuda'
        except RuntimeError as e:
            print(e)
    print('Using',device,'| Loading Large-v3 (first use downloads about 3 GB)')
    model = whisper.load_model('large-v3',device=device)
    success = failures = 0
    for i,(movie,outputs) in enumerate(queue,1):
        print(f'[{i}/{len(queue)}] Reading {movie}')
        try:
            audio = decode(imageio_ffmpeg.get_ffmpeg_exe(), movie, track, sample)
            for code,out in outputs:
                print('Generating',out.name)
                result = model.transcribe(audio, language='ja',
                    task='translate' if code=='en' else 'transcribe',
                    fp16=device=='cuda', beam_size=5, verbose=False,
                    condition_on_previous_text=False)
                save(out,render(result['segments'],len(audio)//16,code=='en'))
                print('Saved',out)
                success += 1
            del audio
        except Exception:
            traceback.print_exc()
            failures += 1
    print(f'Finished. {success} subtitle files saved. {failures} movies with errors.')

def main():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root = tk.Tk()
    root.title('EvelK   /   Local Subtitles   1.0')
    root.configure(bg='#13283b')
    tk.Label(root,text='Japanese  →  English',font=('Segoe UI',19,'bold'),bg='#13283b',
             fg='white',pady=16).pack()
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
    for label in ['Preview first 5 minutes only','Also create Japanese subtitles (second pass)',
                  'Include subfolders','Force CPU processing (slower)']:
        var = tk.BooleanVar()
        options.append(var)
        ttk.Checkbutton(frame,text=label,variable=var).pack(anchor='w',pady=3)
    track = tk.StringVar(value='1')
    ttk.Label(frame,text='Japanese audio track number (1 = first audio track)').pack(anchor='w',pady=(12,3))
    ttk.Spinbox(frame,from_=1,to=99,textvariable=track,width=5).pack(anchor='w')
    ttk.Label(frame,text='Large-v3   /   Existing subtitles are skipped.\nProgress appears in the console window.').pack(anchor='w',pady=14)
    config = []
    def start():
        if not paths or not track.get().isdecimal() or not 1<=int(track.get())<=99:
            messagebox.showinfo('Check selection','Choose files or a folder and a valid track number.')
            return
        config.extend([v.get() for v in options]+[int(track.get())-1])
        root.destroy()
    ttk.Button(frame,text='Create subtitles',command=start).pack(fill='x',ipady=5)
    root.mainloop()
    if config:
        sample,both,recurse,cpu,index = config
        queue = list(jobs(paths,recurse,both,sample))
        if queue:
            process(queue,index,sample,cpu)
        else:
            print('No pending MP4 files.')

if __name__=='__main__':
    main()
