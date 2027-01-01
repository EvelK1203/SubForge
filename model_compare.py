"""Independent, local Japanese SRT translation benchmarks for SubForge."""
import ctypes
import datetime
import json
from html import escape
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from difflib import SequenceMatcher
import threading
import time

import local as app
from subtitles import stamp, save
from library_cache import write
from quality import signature


def installed():
    return {m['name']:m.get('digest','') for m in app.api('tags')['models']
            if not m.get('remote_host') and not m.get('remote_model')
            and 'cloud' not in m['name'].lower()}


def sample(peaks):
    if os.name=='nt':
        # MEMORYSTATUSEX, global physical memory used on the Windows host.
        buf=(ctypes.c_ulonglong*8)()
        buf[0]=ctypes.sizeof(buf)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(buf)):
            peaks['system_used_MiB']=max(peaks.get('system_used_MiB',0),(buf[1]-buf[2])//1048576)
    try:
        data=subprocess.check_output(['nvidia-smi','--query-gpu=memory.used',
            '--format=csv,noheader,nounits'],timeout=3,stderr=subprocess.DEVNULL,
            text=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        peaks['gpu_used_MiB']=max(peaks.get('gpu_used_MiB',0),sum(map(int,data.splitlines())))
    except (OSError,ValueError,subprocess.SubprocessError):
        pass


def monitor(stop,peaks,samples,start):
    while not stop.is_set():
        reading={}
        sample(reading)
        samples.append(dict(seconds=round(time.monotonic()-start,2),**reading))
        for key,value in reading.items():peaks[key]=max(value,peaks.get(key,0))
        stop.wait(3)


def overlap(rows,a,b):
    return ' / '.join(t for l,r,t in rows if l<b and r>a)


def reference_checks(en,ref):
    # Text overlap is useful for navigation, never an accuracy score.
    def words(text):
        return re.findall(r"\w+",text.casefold())
    differing=[]
    absent=[]
    for i,(a,b,t) in enumerate(ref,1):
        candidate=overlap(en,a,b)
        if not candidate:
            absent.append(i)
        elif SequenceMatcher(None,words(t),words(candidate)).ratio()<.35:
            differing.append(i)
    return dict(no_time_overlap=absent,low_word_overlap=differing)


def report(folder,rows,ref,outputs,perf,quality):
    write(folder/'Performance.json',perf)
    write(folder/'Quality.json',quality)
    html=['''<!doctype html><meta charset=utf-8><title>SubForge • Comparison</title>
<style>body{background:#102330;color:#ecf4fa;font:16px/1.5 system-ui;margin:2%}
th,td{padding:12px;vertical-align:top;border-bottom:1px solid #456;min-width:13em}
th{position:sticky;top:0;background:#1a3946;text-align:left;color:#87ffbc}
table{border-collapse:collapse}td:first-child{min-width:7em}small{color:#b3c5ce}
input{padding:9px;width:18em}article{padding:5px}</style>
<h1>SubForge · Model comparison</h1>
<p>Ultimate Accuracy · Each pair lists the primary translator first</p>
<p>Reference matches use time overlap only. A shared line can appear more than once.
Blank cells indicate no overlap. Review meaning and tone by ear.</p>''']
    for name,v in perf.items():
        html.append('<article>'+escape(name)+' · '+escape(v['status'])+' · '+
            str(v['seconds'])+' s '+(' (resume)' if v.get('resuming') else '')+' · '+str(quality.get(name,{}).get('actionable','—'))+
            ' for review · '+str(len(quality.get(name,{}).get('reference',{}).get('no_time_overlap',[])))+
            ' unmatched reference cues · '+escape(v.get('error','') or v.get('unload_warning',''))+'</article>')
    html.append('<p>Peak machine usage in MiB. A dash means unavailable. A resumed run may include cached work.</p>')
    for name,v in perf.items():
        stats=v['peak_host_usage']
        def usage(k):
            return ' / '.join(str(d.get(k,'—')) for d in (v.get('baseline_MiB',{}),stats,v.get('after_unload_MiB',{})))
        html.append('<small>'+escape(name)+' · before / peak / after · RAM '+usage('system_used_MiB')+
                    ' · GPU '+usage('gpu_used_MiB')+' · initial load '+str(v.get('primary_load_seconds','—'))+
                    ' s · final unload '+str(v.get('final_unload_seconds','—'))+' s</small><br>')
    html.append('<p><input placeholder="Find dialogue or a timestamp" oninput="for(const r of document.querySelectorAll(\'tbody tr\'))r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())"></p>')
    columns={'Japanese':rows}
    if ref:columns['Reference']=ref
    columns.update(outputs)
    html.append('<table><thead><tr><th>Start</th>'+''.join('<th>'+escape(k)+'</th>' for k in columns)+'</tr></thead><tbody>')
    timeline=[(a,b,t,False) for a,b,t in rows]+[(a,b,t,True) for a,b,t in ref if not overlap(rows,a,b)]
    for a,b,t,alone in sorted(timeline):
        cells=[('',t)[not alone]]
        if ref:cells.append(t if alone else overlap(ref,a,b))
        cells.extend('' if alone else overlap(out,a,b) for out in outputs.values())
        html.append('<tr><td>'+stamp(a)+'<br><small>'+('Reference only' if alone else stamp(b))+'</small></td>'+
                    ''.join('<td>'+escape(x)+'</td>' for x in cells)+'</tr>')
    html.append('</tbody></table>')
    tmp=folder/'Comparison.tmp'
    tmp.write_text(''.join(html),encoding='utf8')
    tmp.replace(folder/'Comparison.html')


PAIRS=(('qwen3:14b','gemma3:12b'),('qwen4:35b-a3b','gemma3:12b'),('qwen4:35b-a3b','qwen3.5:9b'))


def run(source,reference,tags,log=print,fresh=False,paired=False,reconcile=False,check_text=True,measure=True):
    rows=app.import_ja(source,app.pf.ULTIMATE)
    if not rows or not any(re.search(app.JP,t) for a,b,t in rows):
        raise ValueError('Choose a Japanese SRT with dialogue.')
    ref=app.parse(reference) if reference else []
    if not (tags or paired):raise ValueError('Select at least one installed model.')
    models=installed()
    root=source.parent/(source.stem+'.comparison')
    root.mkdir(exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-'),dir=root))
    console=log
    def log(message):
        console(message)
        with (folder/'Comparison.log').open('a',encoding='utf8') as f:
            print(message,file=f)
    log('Comparison folder | '+str(folder))
    perf,quality,outputs={},{},{}
    baseline=app.MODEL
    jobs=list(PAIRS[:2] if paired==2 else PAIRS) if paired else [(n,None) for n in dict.fromkeys(tags)]
    if paired:
        jobs=[(next((k for k in ('qwen4:35b-a3b','qwen4:latest') if k in models),n)
               if n=='qwen4:35b-a3b' else n,r) for n,r in jobs]
    write(folder/'Inputs.json',dict(source=source.name,reference=reference.name if reference else None,
        source_hash=signature(rows),reference_hash=signature(ref),models=jobs,version='1.9.0 beta',
        fresh=fresh,profile=app.pf.ULTIMATE,dual=bool(paired),reconcile=reconcile,check_text=check_text,monitor_memory=measure,auto_names=False))
    # Preserve all input IDs even where normal import would filter noise.
    risk={i for i,(_,_,text) in enumerate(rows,1) if not re.search(app.JP,text)}
    for primary,reviewer in jobs:
        tag=primary+' + '+reviewer if reviewer else primary
        start=time.monotonic()
        peaks={}
        stop=threading.Event()
        samples=[]
        observer=threading.Thread(target=monitor,args=(stop,peaks,samples,start),daemon=True)
        info=dict(status='failed',digest=models.get(tag),peak_host_usage=peaks)
        perf[tag]=info
        loaded=False
        try:
            if primary not in models or (reviewer and reviewer not in models):raise ValueError('Model absent or remote')
            app.MODEL=primary
            info.update(primary=primary,reviewer=reviewer,digest=models[primary],reviewer_digest=models.get(reviewer))
            if reviewer:app.opinion.check(app.api,primary,reviewer)
            log('Comparing | '+tag)
            if measure:
                sample(peaks)
                info['baseline_MiB']=dict(peaks)
                info['samples']=samples
                info['initially_loaded']=[m['name'] for m in app.api('ps')['models']]
                observer.start()
            ident=signature([str(source.resolve()),tag,models[primary],models.get(reviewer),check_text,reconcile,'compare-1818'])
            # A fresh run becomes the resume target, without erasing old checkpoints.
            pointer=app.qc.reports().parent/'Comparison1810'/(ident+'.json')
            generation=''
            if fresh:
                generation=signature([folder.name,time.time_ns()])
                write(pointer,{'generation':generation})
            elif pointer.exists():
                generation=json.loads(pointer.read_text(encoding='utf8'))['generation']
            checkpoint=root/(signature([ident,generation])+'.progress.json')
            info['resuming']=app.cp.exists(checkpoint)
            loaded=True
            if reviewer and any(reviewer in (m.get('name'),m.get('model')) for m in app.api('ps')['models']):
                app.opinion.release(app.api,reviewer)
            loading=time.monotonic()
            app.api('chat',dict(model=primary,messages=[],stream=False,keep_alive='5m',options=dict(num_ctx=8192)))
            info['primary_load_seconds']=round(time.monotonic()-loading,3)
            metrics={}
            meta={}
            prepared=app.readings.prepare(rows,meta,{},log)
            if reconcile:prepared=app.movie_names.reconcile(prepared,{},meta,log)
            prepared=app.film.prepare(prepared,meta,{},log)
            with app.status('Comparison | '+tag,log):
                done,names,_=app.translate(prepared,set(risk),checkpoint,log,{},True,meta,
                    True,False,metrics,app.pf.ULTIMATE,bool(reviewer),reviewer=reviewer,check_text=check_text)
            en,flags,stats=app.assemble(prepared,done,risk,log,meta,names,True,rows[-1][1],app.pf.ULTIMATE)
            if not en:raise ValueError('No usable translation')
            slug=re.sub('[^A-Za-z0-9_.-]+','-',tag)[:64]
            dest=folder/(slug+'-'+ident[:6]+'.en.srt')
            save(dest,app.srt(en))
            outputs[tag]=en
            missing=[i for i,(a,b,t) in enumerate(rows,1) if not overlap(en,a,b)]
            quality[tag]=dict(reference=reference_checks(en,ref),input_cues=len(rows),english_cues=len(en),flagged=len(flags),actionable=sum(f.get("priority")!="info" for f in flags),
                    missing_overlap_ids=missing,metrics=metrics,flags=flags,
                    quality=app.finishing.quality(en,flags,stats))
            info['model_switches']=metrics.get('dual',{}).get('switches',[])
            decisions=metrics.get('dual',{}).get('decisions',{})
            if reviewer:
                write(folder/(slug+'-audit.json'),{k:v['dual'] for k,v in done.items() if 'dual' in v})
            info.update(status='review' if missing or decisions.get('error') or decisions.get('unavailable') or metrics.get('unresolved_total') else 'complete',file=dest.name)
        except Exception as exc:
            info['error']=str(exc)[:500]
            log('Comparison failed | '+tag+' | '+str(exc))
        finally:
            app.MODEL=baseline
            stop.set()
            if observer.ident is not None:observer.join()
            info['seconds']=round(time.monotonic()-start,2)
            if measure:
                sample(peaks)
                info['peak_above_baseline_MiB']={k:v-info['baseline_MiB'][k] for k,v in peaks.items() if k in info.get('baseline_MiB',{})}
            if loaded:
                unloading=time.monotonic()
                try:
                    for name in (primary,reviewer):
                        if name and any(name in (m.get('model'),m.get('name')) for m in app.api('ps')['models']):
                            app.opinion.release(app.api,name)
                except Exception as exc:
                    info['unload_warning']=str(exc)
                    log('Unload warning | '+str(exc))
                info['final_unload_seconds']=round(time.monotonic()-unloading,3)
            if measure:
                after={}
                sample(after)
                info['after_unload_MiB']=after
            report(folder,rows,ref,outputs,perf,quality)
    return folder


def panel(tabs):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    pane=ttk.Frame(tabs,padding=8)
    tabs.add(pane,text='Compare')
    source,reference=tk.StringVar(),tk.StringVar()
    def choose(var):
        path=filedialog.askopenfilename(filetypes=[('SubRip','*.srt')])
        if path:var.set(path)
    for label,var in [('Japanese SRT',source),('English reference (optional)',reference)]:
        row=ttk.Frame(pane)
        row.pack(fill='x',pady=3)
        ttk.Button(row,text=label,command=lambda v=var:choose(v)).pack(side='left')
        ttk.Entry(row,textvariable=var).pack(fill='x',expand=True)
    box=tk.Listbox(pane,selectmode='multiple',exportselection=False,height=4)
    def refresh():
        try:
            import preflight
            available=[n for n in preflight.tags() if 'cloud' not in n.lower()]
        except Exception as exc:
            messagebox.showerror('Start local Ollama',str(exc))
            return
        if not available:messagebox.showinfo('Compare','No installed local models found. Check ollama list.')
        box.delete(0,'end')
        for tag in sorted(available,key=lambda name:('qwen4' in name.lower(),name)):
            box.insert('end',tag)
            if tag in ('qwen3:14b','qwen3.5:9b','gemma3:12b','qwen4:35b-a3b'):
                box.selection_set('end')
    ttk.Button(pane,text='Refresh installed models',command=refresh).pack(fill='x')
    box.pack(fill='x')
    selection=ttk.Combobox(pane,state='readonly',values=('Selected individual models','All review pairs A/B/C','Review pairs A/B only (Gemma)'))
    selection.current(0)
    selection.pack(fill='x')
    switches=[]
    for label,initial in [('Reconcile repeated name spellings',True),
                          ('Check placeholders and untranslated Japanese',True),
                          ('Monitor RAM and GPU usage',True)]:
        variable=tk.BooleanVar(value=initial)
        switches.append(variable)
        ttk.Checkbutton(pane,text=label,variable=variable).pack(anchor='w')
    ttk.Label(pane,text='A  Q3 + Gemma     B  Q4 + Gemma     C  Q4 + Q3.5').pack()
    fresh=tk.BooleanVar(value=False)
    ttk.Checkbutton(pane,text='Fresh benchmark • ignore earlier timings and checkpoints',variable=fresh).pack()
    def launch():
        tags=[box.get(i) for i in box.curselection()]
        paths=[v.get().strip().strip('"') for v in (source,reference)]
        if selection.current():
            listed=set(box.get(0,'end'))
            missing=set(n for pair in (PAIRS[:2] if selection.current()==2 else PAIRS) for n in pair)-listed
            if 'qwen4:latest' in listed:missing.discard('qwen4:35b-a3b')
            if missing:
                messagebox.showerror('Compare','Refresh installed models first. Missing: '+', '.join(sorted(missing)))
                return
        if (not tags and not selection.current()) or not paths[0] or any(p and not Path(p).is_file() for p in paths):
            messagebox.showerror('Compare','Choose an existing Japanese SRT, local models and a valid optional reference.')
            return
        try:
            proc=subprocess.Popen([sys.executable,'-u',str(Path(__file__).resolve()),*paths,str(int(fresh.get())),str(selection.current()),*map(lambda v:str(int(v.get())),switches),*tags],
                                  creationflags=getattr(subprocess,'CREATE_NEW_CONSOLE',0))
        except OSError as exc:
            messagebox.showerror('Compare',str(exc))
            return
        button.configure(state='disabled',text='Comparing…')
        def poll():
            if proc.poll() is None:pane.after(1500,poll)
            else:
                button.configure(state='normal',text='Run comparison')
                if proc.returncode:messagebox.showerror('Compare','Comparison did not complete. Check the console and Performance.json.')
        poll()
    button=ttk.Button(pane,text='Run comparison',command=launch)
    button.pack(fill='x',pady=6)
    return pane


if __name__=='__main__':
    sys.stdout.reconfigure(errors='replace')
    try:
        result=run(Path(sys.argv[1]),Path(sys.argv[2]) if sys.argv[2] else None,sys.argv[8:],fresh=sys.argv[3]=='1',
                   paired=int(sys.argv[4]),reconcile=sys.argv[5]=='1',check_text=sys.argv[6]=='1',measure=sys.argv[7]=='1')
        if os.name=='nt':os.startfile(str(result))
        if not list(result.glob('*.en.srt')):raise RuntimeError('All models failed. See Performance.json.')
    except Exception:
        import traceback
        traceback.print_exc()
        if os.name=='nt':input('Press Enter to close.')
        raise SystemExit(1)
