"""Windows Tk and command launcher smoke test using a synthetic fixture."""
import sys, tempfile, os, subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tkinter as tk
from tkinter import ttk
import imageio_ffmpeg
import local,video_queue as v

def controls(root):
    for child in root.winfo_children():
        yield child
        yield from controls(child)

def exercise(root):
    box=next(c for c in controls(root) if isinstance(c,ttk.Combobox) and tuple(c.cget('values'))==v.MODES)
    for m in (1,2,0):
        box.current(m)
        root.update_idletasks()
    root.destroy()

with tempfile.TemporaryDirectory(prefix='SubForge test ') as temp:
    os.environ['LOCALAPPDATA']=temp
    d=Path(temp)
    faults=[]
    with patch.object(tk.Tk,'mainloop',exercise),patch.object(tk.Tk,'report_callback_exception',lambda self,t,e,tb:faults.append(e)):
        local.main()
    if faults:raise faults[0]
    src=d/'input.mp4'
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-f','lavfi','-i','color=size=320x180:duration=1','-c:v','libx264',str(src)],check=True)
    launcher=d/'kukkiri.cmd'
    launcher.write_text('@echo off\ncopy /y "%~2" "%~6" >nul || exit /b 1\necho done: output (25 of 25 frames restored, 1 s)\n')
    with patch.object(v,'find_cli',return_value=launcher):
        assert v.restoration(d,'kiyo-v4')=='restored'
    v.verify(v.media(src),v.media(d/'restored.mp4'))
    print('Windows GUI mode switching and synthetic launcher passed')
