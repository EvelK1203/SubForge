"""Preflight for the main SubForge queue. No inference or output reservations."""
from collections import defaultdict
from pathlib import Path
import http.client
import json
import subprocess
import re
import shutil
import tempfile
import threading

import planning,presets
import checkpoints
import hardsub
import isolation
import library_cache as cache
import profiles
import quality
import second_opinion

MIB = 1024**2


def probe(folder):
    """Only touch a unique file created by this check, including on SMB."""
    with tempfile.NamedTemporaryFile(dir=folder, prefix='.subforge-', delete=False) as f:
        original = Path(f.name)
    current = original
    try:
        target = original.with_suffix('.probe')
        if target.exists():
            raise FileExistsError(target)
        current = original.rename(target)
        return shutil.disk_usage(folder).free
    finally:
        current.unlink(missing_ok=True)


def tags():
    conn = http.client.HTTPConnection('127.0.0.1', 11434, timeout=5)
    try:
        conn.request('GET', '/api/tags')
        response = conn.getresponse()
        if response.status != 200:
            raise OSError('HTTP '+str(response.status))
        return {m['name'] for m in json.load(response)['models'] if not m.get('remote_host') and not m.get('remote_model')}
    finally:
        conn.close()


def check_speech(name):
    from faster_whisper.utils import download_model
    path = Path(download_model(name, local_files_only=True))
    for filename in ('model.bin', 'config.json', 'tokenizer.json'):
        if not (path / filename).stat().st_size:
            raise ValueError(filename+' is empty')


def reuse(p, s, track, engine, seconds, src, need):
    if not need:
        return 'no speech needed', False
    if src.is_file():
        return 'existing Japanese transcript', False
    hit = cache.find(p, s, track, engine, seconds, lambda _: None)
    if hit:
        text, clip = hit
        if clip:
            from local import parse_text
            lo = s['start']*1000
            hi = lo+seconds*1000 if seconds else float('inf')
            if not any(a < hi and b > lo for a,b,_ in parse_text(text)):
                text = ''
        if text.strip():
            return ('full speech cache → preview' if clip else 'Japanese speech cache'), False
    if s.get('profile') in profiles.DUAL and s.get('cache', True) and not s.get('fresh'):
        try:
            if cache.primary_data(cache.primary_identity(p,s,track,engine,seconds)) is not None:
                return 'partial recognition • reuse Large-v3, run Kotoba', True
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return 'fresh speech', True


def video_name(p, suffix, ext, reserved):
    n = 1
    while True:
        path = p.with_name(p.stem+suffix+('' if n == 1 else '-'+str(n))+ext)
        if path not in reserved and not path.exists():
            reserved.add(path)
            return path
        n += 1


def inspect(paths, opts):
    from local import import_ja, plan_paths
    seconds, s, track, export, engine, dialogue, second, books, embed, japanese, default = opts
    paths = list(dict.fromkeys(paths))
    compare = s.get('compare', 0)
    only = s['only']
    profile = s.get('profile', profiles.STANDARD)
    dual = profile in profiles.DUAL
    if dual:
        engine = 'large-v3'
    start = s['start']
    preview = bool(start or seconds)
    burn = s.get('burn')
    mkv = s.get('mkv')
    language = s.get('translation_model', 'qwen3:14b')
    mode = ('Japanese diagnostic comparison' if compare else 'Japanese transcript only' if only
            else 'Hardcoded MP4' if burn else 'Embedded '+('MKV' if mkv else 'MP4') if embed else 'External SRT')
    movies = any(p.suffix.lower()=='.mp4' for p in paths)
    display=('Custom / ' if s.get('custom_profile') else '')+presets.LABELS.get(profile,profile)
    lines = [f'{len(paths)} input(s)   •   {display}   •   {mode}',
             f'Start {start}s   •   Duration {str(seconds)+"s" if seconds else "to end"}'
             + (f'   •   Audio track {track+1}' if movies else '')]
    errors, warnings, speech, folders, reservations = [], [], set(), defaultdict(int), {}
    estimate=0
    lines.extend(planning.settings(s,export,dialogue,second,embed,japanese,default,movies))
    if movies and profile==profiles.ULTIMATE and not only and not compare and not s.get('retry_audio'):
        warnings.append('Unresolved English lines will skip audio retry. Enable it on Recovery.')
    videos = set()
    reports = quality.reports()
    if preview:
        warnings.append('Preview range selected. Use Full movie to process the whole timeline.')
    if compare:
        warnings.append('Diagnostic comparison creates Japanese reports only. No English output.')
    elif only:
        warnings.append('Japanese transcript only is enabled. No English output or video export.')
    elif embed and (preview or any(p.suffix.lower()=='.srt' for p in paths)):
        warnings.append('Automatic embedding skips previews and SRT inputs. Those produce English SRT only.')
    translating = False
    need_ai = False
    if movies:
        selected = ['large-v3',profiles.KOTOBA] if dual or compare==2 else [engine]
        lines.append('Recognition   •   '+' + '.join(selected))
        if compare:
            speech.update(selected)
        if compare==1:
            lines.append('Silero + recovery vs bypass only')
    for i,p in enumerate(paths,1):
        lines.append(f'\n{i}. {p}')
        span=0
        count=0
        movie = p.suffix.lower()=='.mp4'
        if re.search(r'\.(?:subtitled|hardsub|en|edited|preview-\d+)(?:[-.]|$)',p.stem,re.I):
            warnings.append(f'{p.name} looks like a previous export. Check the input.')

        if movie:
            try:
                meta = hardsub.info(p)
                span=max(0,min(meta['length']-start,seconds or meta['length']))
                if len(meta['audio']) <= track:
                    errors.append(f'{p.name} has {len(meta["audio"])} audio track(s). Track {track+1} is unavailable.')
                if start >= meta['length']:
                    errors.append(f'{p.name} starts beyond the end of the movie. Change Start.')
            except Exception as exc:
                errors.append(f'{p.name} cannot inspect MP4 ({exc}).')
                meta = None
        elif p.suffix.lower()=='.srt':
            try:
                count=sum(1 for a,b,_ in import_ja(p,profile) if b > start*1000 and (not seconds or a < (start+seconds)*1000))
                if not count:
                    errors.append(f'{p.name} has no captions in the selected range.')
            except Exception as exc:
                errors.append(f'{p.name} cannot read Japanese SRT ({exc}).')
        else:
            errors.append(f'{p.name} is not an MP4 or SRT.')
            continue
        if compare:
            estimate+=2*planning.estimate(s,span,True)
            folders[reports] += 4*MIB
            lines.append(f'  Two fresh passes → Compare-*/Movie-{i}-pass1.ja.srt, Movie-{i}-pass2.ja.srt and Movie-{i}-comparison.txt')
            continue
        folders[p.parent] += 2*MIB
        try:
            src,out,temp = plan_paths(p,seconds,s,track,export,engine,dialogue,second,books,
                                      lambda _:None,reservations)
            done = out.is_file() and not only
            translating |= not done and not only
            need = only or s.get('save_ja') or not done or (embed and japanese and not preview)
            if movie:
                how, recognize = reuse(p,s,track,engine,seconds,src,need)
                if recognize and s.get('deep_whisper'):
                    how += ' • Whisper recovery on remaining gaps'
                if recognize:
                    speech.update(selected)
                    need_ai |= bool(s.get('ai'))
                if not done and not only and (s.get('target_audio') or s.get('quiet_scan') or s.get('retry_audio')):
                    speech.add('large-v3')
                    how += ' • optional audio checks'
                estimate+=planning.estimate(s,span,recognize,not done and not only)
                lines.append('  '+how)
                if not temp:
                    lines.append('  Japanese → '+src.name)
            else:
                estimate+=planning.estimate(s,translate=not done and not only,cues=count)
                lines.append(f'  Japanese SRT input • {count} cues • no speech model')
            if only:
                continue
            checkpoint = Path(str(out)[:-len('.en.srt')]+'.progress.json')
            label = ('reuse completed English' if done else 'check translation checkpoint'
                     if checkpoints.exists(checkpoint) else 'new translation')
            lines.append(f'  {label} → {out.name}')
            if not movie:
                continue
            if burn and meta:
                if meta['hdr']:
                    errors.append(f'{p.name} is HDR. Use selectable subtitles.')
                pct = hardsub.percent(burn)
                hardsub.budget(p,meta,burn,preview)
                length = meta['length']
                end = min(round(length*1000), (start+seconds)*1000 if seconds else round(length*1000))
                suffix = '.hardsub'+(f'.preview-{start}-{end//1000}' if preview else '')
                dest = video_name(p,suffix,'.mp4',videos)
                lines.append('  Burn → '+dest.name)
                folders[p.parent] += int(p.stat().st_size*(pct or 100)/100*max(0,end/1000-start)/length)
                if not pct:
                    warnings.append(f'{p.name} uses constant quality. Disk estimate assumes original bitrate and may be much too low.')
            elif embed and not preview:
                dest = video_name(p,'.subtitled','.mkv' if mkv else '.mp4',videos)
                lines.append('  Embed → '+dest.name)
                folders[p.parent] += p.stat().st_size
        except Exception as exc:
            errors.append(f'{p.name} cannot plan output ({exc}).')
    if translating:
        required = [language]
        if s.get('dual'):
            required.append(s.get('reviewer',second_opinion.REVIEWER))
            if language == required[-1]:
                errors.append('Select different primary and secondary models.')
        lines.insert(2,'Ollama   •   '+' + '.join(required))
        try:
            installed = tags()
            import safeguards as safe
            if language==safe.LARGE and s.get('fallback',True):
                if safe.SMALL in installed and safe.SMALL not in required[1:]:
                    lines.append('Automatic fallback available • '+safe.SMALL)
                    if language not in installed:
                        warnings.append('Qwen4 missing. Using local '+safe.SMALL)
                        required=required[1:]
                else:warnings.append('Automatic fallback unavailable. Install Qwen3 14B and choose a different reviewer.')
            for model in required:
                if model not in installed:
                    errors.append(f'Missing local model {model}. Run ollama pull {model} or select an installed local tag.')
        except Exception as exc:
            errors.append(f'Start Ollama locally on 127.0.0.1:11434 and check ollama list ({exc}).')
    if not compare and not only and not translating and not errors:
        lines.insert(2,'No new translation planned')
    if speech or (movies and not (only or compare) and (burn or (embed and not preview))):
        try:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
            if burn and burn['encoder']==hardsub.ENCODERS[2]:
                trial = subprocess.run([exe,'-nostdin','-loglevel','error','-f','lavfi',
                    '-i','color=s=640x360:d=0.1','-frames:v','1','-c:v','h264_nvenc',
                    '-f','null','-'],capture_output=True,timeout=20)
                if trial.returncode:
                    errors.append('NVIDIA only failed its encoder test. Choose Auto or CPU (x264).')
        except subprocess.TimeoutExpired:
            errors.append('NVIDIA encoder test timed out. Choose Auto or CPU (x264).')
        except Exception as exc:
            errors.append(f'FFmpeg unavailable. Repair the Start.cmd environment ({exc}).')
    for name in sorted(speech):
        try:
            check_speech(name)
        except Exception:
            command = 'Prepare Kotoba.cmd' if name==profiles.KOTOBA else 'Prepare Models.cmd'
            errors.append(f'Missing or unreadable {name}. Run {command} online.')
    if need_ai and not isolation.ready():
        errors.append('Missing or invalid GTCRN. Run Prepare Ultimate.cmd or turn off AI denoising.')
    lines.append('\nEstimated new disk use by destination • excludes temporary workspace')
    drives = defaultdict(int)
    for folder,size in folders.items():
        try:
            free = probe(folder)
            drive = folder.absolute().anchor
            drives[drive] += size
            lines.append(f'{folder}  •  {size/MIB:,.1f} MiB estimated / {free/MIB:,.0f} MiB free')
            if drives[drive] > free:
                warnings.append(f'{drive} estimated output exceeds available space. Free space before running.')
        except OSError as exc:
            errors.append(f'{folder} destination check failed. Check write and rename access ({exc}).')
    lines.append('Includes a small allowance for subtitles. Names and reuse can change if files change.')
    if estimate:
        lines[1:1]=['Estimated batch time • '+planning.window(estimate),
                    'Rough GPU estimate. Includes speech and translation work only. Video export and file transfers are extra.']
    return errors,warnings,lines


def dialog(root,paths,opts,check_only,accept):
    """Run filesystem and service checks outside the Tk event loop."""
    import tkinter as tk
    from tkinter import ttk
    from tkinter.scrolledtext import ScrolledText
    from queue import Queue
    win=tk.Toplevel(root)
    win.title('SubForge 1.9.0 beta  |  Check setup')
    win.transient(root)
    win.geometry(f'{min(850,root.winfo_screenwidth()-60)}x{min(640,root.winfo_screenheight()-100)}')
    win.grab_set()
    title=ttk.Label(win,text='Checking selected files, models and destinations…',padding=12)
    title.pack(anchor='w')
    bar=ttk.Frame(win,padding=10)
    bar.pack(side='bottom',fill='x')
    report=ScrolledText(win,wrap='word',padx=12,pady=10,font=('Segoe UI',10))
    report.pack(fill='both',expand=True,padx=10)
    report.configure(state='disabled')
    def close():
        win.destroy()
    win.bind('<Escape>',lambda _:close())
    ttk.Button(bar,text='Back to settings',command=close).pack(side='left')
    result=Queue()
    def work():
        try:result.put(inspect(paths,opts))
        except Exception as exc:result.put(([str(exc)],[],[]))
    def poll():
        if result.empty():
            win.after(100,poll)
            return
        errors,warnings,lines=result.get()
        title.configure(text=f'{len(paths)} selected   •   {len(errors)} errors   •   {len(warnings)} warnings',
                        foreground='#A12D27' if errors else '#805400' if warnings else '#006D68')
        report.configure(state='normal')
        for label,items,color in [('ERROR',errors,'#A12D27'),('CHECK',warnings,'#805400')]:
            report.tag_configure(label,foreground=color)
            for item in items:report.insert('end',label+'   '+item+'\n',label)
        report.insert('end','\n'+'\n'.join(lines))
        report.configure(state='disabled')
        if not errors and not check_only:
            ttk.Button(bar,text='Start batch' if not warnings else 'Start with warnings',
                       command=accept).pack(side='right')
    threading.Thread(target=work,daemon=True).start()
    win.after(100,poll)
