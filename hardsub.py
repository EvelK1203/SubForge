"""Burn plain-text captions into an SDR H.264 MP4. Sources are read only."""
from pathlib import Path
import os, re, subprocess, tempfile, time, html
from embed import extract
from subtitles import stamp

QUALITIES={'High':18,'Balanced':21,'Smaller file':24}
ENCODERS=('Auto (NVENC first)','CPU (x264)','NVIDIA only')
TARGETS={'Near original (110%)':110,'Match original (100%)':100,'Reduced (80%)':80,'Enhanced (125%)':125,'Custom':-1,'Constant quality':0}
DEFAULTS=dict(target='Near original (110%)',percent=110,size=68,outline=4,margin=5,quality='High',encoder=ENCODERS[0])

def options(values):
    cfg={**DEFAULTS,**values}
    for key,low,high in [('size',32,110),('outline',1,10),('margin',1,40)]:
        cfg[key]=int(cfg[key])
        if not low<=cfg[key]<=high:raise ValueError(f'{key}: enter {low} to {high}.')
    if cfg['quality'] not in QUALITIES or cfg['encoder'] not in ENCODERS:
        raise ValueError('Select a quality and encoder.')
    if cfg['target'] not in TARGETS:raise ValueError('Select a size preset.')
    if cfg['target']=='Custom':
        cfg['percent']=int(cfg['percent'])
        if not 10<=cfg['percent']<=500:raise ValueError('Custom size must be 10 to 500 percent.')
    return cfg

def percent(cfg):
    return cfg['percent'] if cfg['target']=='Custom' else TARGETS[cfg['target']]

def human(n):
    return f'{n/1024**3:.2f} GiB' if n>=1024**3 else f'{n/1024**2:.2f} MiB'

def budget(movie,meta,cfg,preview):
    pct=percent(cfg)
    rates=[]
    for codec,rate in zip(meta['audio'],meta['audio_rates']):
        if codec=='aac' and not preview:rates.append(rate or 128000)
        elif pct and codec=='aac' and rate:rates.append(min(192000,rate))
        else:rates.append(192000)
    if not pct:return None,rates
    total=movie.stat().st_size*8*pct/100/meta['length']
    # Leave room for MP4 sample tables, metadata and chapter information.
    video=round((total*.996-sum(rates))/1000)
    if video<10:
        raise ValueError('Size target too small for audio and video. Increase the percentage or use Constant quality.')
    return f'{video}k',rates

def ass_time(cs):
    return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'

def script(rows,start,stop,cfg):
    style=f"Style: Default,Arial,{cfg['size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,{cfg['outline']},0,2,80,80,{round(cfg['margin']*10.8)},1"
    lines=['[Script Info]','ScriptType: v4.00+','PlayResX: 1920','PlayResY: 1080',
           'ScaledBorderAndShadow: yes','WrapStyle: 0','[V4+ Styles]',
           'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
           style,'[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    n=0
    for a,b,t in rows:
        if a>=stop or b<=start:continue
        t=html.unescape(re.sub(r'<[^>]*>|\{[^}]*\}','',t)).translate(str.maketrans({'{':'(', '}':')',chr(92):'／'}))
        t=' '.join(t.split())
        if not t:continue
        x=round((max(a,start)-start)/10);y=round((min(b,stop)-start)/10)
        if x>=y:continue
        lines.append(f'Dialogue: 0,{ass_time(x)},{ass_time(y)},Default,,0,0,0,,{t}')
        n+=1
    if not n:raise ValueError('No captions in this range. Choose a section containing dialogue.')
    return '\n'.join(lines)+'\n',n

def info(path):
    import av
    with av.open(str(path)) as file:
        videos=[v for v in file.streams.video if not (int(getattr(v.disposition,'value',v.disposition))&1024)]
        if not videos:raise ValueError('No main video stream.')
        v=videos[0]
        length=float(v.duration*v.time_base) if v.duration else (file.duration or 0)/1000000
        if not length:raise ValueError('Could not determine movie length.')
        return dict(length=length,size=(v.width,v.height),codec=v.codec_context.name,
                    hdr=getattr(v.codec_context,'color_trc',0) in (16,18),
                    audio_rates=[s.codec_context.bit_rate or 0 for s in file.streams.audio],
                    audio=[s.codec_context.name for s in file.streams.audio],
                    subs=[(s.metadata.get('language','und'),s.codec_context.name) for s in file.streams.subtitles])

def video_args(cfg,gpu,rate=None):
    if rate:
        if gpu:return ['-c:v','h264_nvenc','-preset','p5','-rc','vbr','-b:v',rate,'-multipass','fullres']
        return ['-c:v','libx264','-preset','medium','-b:v',rate]
    q=QUALITIES[cfg['quality']]
    if gpu:return ['-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq',str(q),'-b:v','0']
    return ['-c:v','libx264','-preset','medium','-crf',str(q)]

def encode(exe,folder,args,output,duration,log):
    cmd=[exe,'-nostdin','-hide_banner','-loglevel','error','-nostats','-progress','pipe:1',*args,str(output)]
    with tempfile.TemporaryFile() as err,subprocess.Popen(cmd,cwd=folder,stdout=subprocess.PIPE,stderr=err) as proc:
        then=last=time.monotonic()
        try:
            for line in proc.stdout:
                if not line.startswith(b'out_time_us='):continue
                try:pos=int(line.split(b'=')[1])/1e6
                except ValueError:continue
                now=time.monotonic()
                if now-last>=10 and pos>0:
                    log(f'Burning captions {min(100,pos/duration*100):.1f}% | ETA {max(0,(now-then)*(duration/pos-1))/60:.1f} min')
                    last=now
            if proc.wait():
                err.seek(0)
                raise RuntimeError(err.read().decode(errors='replace')[-1800:] or 'Video encoder failed')
        except BaseException:
            if proc.poll() is None:proc.kill();proc.wait()
            raise

def burn(movie,srt_file=None,settings=None,start=0,seconds=0,log=print,exe=None):
    from local import parse
    if not exe:
        import imageio_ffmpeg
        exe=imageio_ffmpeg.get_ffmpeg_exe()
    cfg=options(settings or {})
    movie=Path(movie).absolute()
    meta=info(movie)
    if meta['hdr']:raise ValueError('HDR input detected. Use selectable subtitles to retain HDR.')
    ms=round(meta['length']*1000)
    with tempfile.TemporaryDirectory(prefix='EvelK-style-') as scratch, tempfile.TemporaryDirectory(dir=movie.parent,prefix='EvelK-') as work:
        folder=Path(scratch)
        if srt_file is None:
            matches=[i for i,(lang,codec) in enumerate(meta['subs']) if lang.lower() in ('eng','en') and codec in ('mov_text','subrip','ass','ssa','webvtt')]
            if len(matches)!=1:raise ValueError('Expected one English text track. Choose an English SRT instead.')
            log('Reading embedded English text...')
            srt_file=folder/'input.srt'
            srt_file.write_text(extract(exe,movie,matches[0]),encoding='utf8')
        rows=parse(Path(srt_file))
        if not rows:raise ValueError('No subtitles in this file.')
        lo=max(0,rows[0][0]-500) if start is None else round(start*1000);hi=min(ms,lo+round(seconds*1000)) if seconds else ms
        if lo>=hi:raise ValueError('Start is past the end of this video.')
        preview=bool(start or seconds)
        rate,rates=budget(movie,meta,cfg,preview)
        duration=(hi-lo)/1000
        source_size=movie.stat().st_size
        if rate:
            estimate=source_size*percent(cfg)/100*duration/meta['length']
            log(f'Original {human(source_size)} | Estimated output {human(estimate)} | Video target {rate}bps')
        suffix=f'.preview-{lo//1000}-{hi//1000}' if preview else ''
        base=movie.stem+'.hardsub'+suffix
        dest=movie.with_name(base+'.mp4');i=1
        while dest.exists():
            i+=1;dest=movie.with_name(base+f'-{i}.mp4')
        content,n=script(rows,lo,hi,cfg)
        (folder/'captions.ass').write_text(content,encoding='utf-8-sig')
        log(f'Hardcoded MP4 | {movie.name} | {n} cues | {stamp(lo)} to {stamp(hi)} | {cfg}')
        tmp=Path(work)/'video.mp4'
        args=(['-ss',str(lo/1000)] if lo else [])+['-i',str(movie)]
        if preview:args+=['-t',str((hi-lo)/1000)]
        args+=['-map','0:V:0','-map','0:a?','-sn','-dn','-map_chapters','-1' if preview else '0',
               '-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2,ass=captions.ass,format=yuv420p','-fps_mode','passthrough']
        video_only=args.copy()
        for idx,codec in enumerate(meta['audio']):
            if codec=='aac' and not preview:args+=[f'-c:a:{idx}','copy']
            else:args+=[f'-c:a:{idx}','aac',f'-b:a:{idx}',str(max(32000,rates[idx])),f'-ac:a:{idx}','2']
        gpu=cfg['encoder']!=ENCODERS[1]
        if gpu:
            check=subprocess.run([exe,'-nostdin','-v','error','-f','lavfi','-i','color=s=640x360:d=0.1','-frames:v','1',*video_args(cfg,True,rate),'-f','null','-'],capture_output=True)
            if check.returncode:
                if cfg['encoder']==ENCODERS[2]:raise RuntimeError(check.stderr.decode(errors='replace')[-700:])
                gpu=False
                log('NVENC probe failed. Using CPU x264.')
        while True:
            log('Encoding with '+('NVIDIA NVENC' if gpu else 'CPU x264')+' | '+str(dest))
            try:
                video=video_args(cfg,gpu,rate)
                if rate and not gpu:
                    log('CPU x264 | Pass 1 of 2 | Analyzing video')
                    video+=['-passlogfile','stats']
                    encode(exe,folder,video_only+['-an',*video,'-pass','1','-f','null'],'-',duration,log)
                    log('CPU x264 | Pass 2 of 2 | Encoding MP4')
                    video+=['-pass','2']
                encode(exe,folder,args+video+['-movflags','+faststart'],tmp,duration,log)
                break
            except RuntimeError as err:
                if not gpu or cfg['encoder']!=ENCODERS[0] or 'nvenc' not in str(err).lower():raise
                tmp.unlink(missing_ok=True);gpu=False
                log('NVENC error. Retrying with CPU x264.')
        out=info(tmp)
        if out['codec']!='h264' or out['subs'] or len(out['audio'])!=len(meta['audio']) or abs(out['length']-(hi-lo)/1000)>0.6:
            raise ValueError('Output did not pass video, duration or track checks.')
        if dest.exists():raise FileExistsError(dest)
        tmp.rename(dest)
    actual=dest.stat().st_size
    log('Saved hardcoded video: '+str(dest)+' | '+human(actual))
    if not preview:log(f'Final size {actual/source_size:.1%} of original')
    return dest
