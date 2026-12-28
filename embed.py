"""Copy every existing stream and add timed text to a separate MP4."""
from pathlib import Path
import subprocess, re, os, tempfile

def command(exe,*args):
    p=subprocess.run([exe,'-hide_banner','-nostdin',*map(str,args)],capture_output=True)
    if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-1500:])
    return p.stdout

def inspect(exe,path):
    p=subprocess.run([exe,'-hide_banner','-nostdin','-i',str(path)],capture_output=True)
    report=p.stderr.decode(errors='replace')
    streams=re.findall(r'^\s*Stream #0:\d+(?:\[.*?\])?(?:\(([^)]*)\))?: (Video|Audio|Subtitle|Data|Attachment): ([^ ,\n]+)(.*)$',report,re.M)
    if not any(s[1]=='Video' for s in streams):raise ValueError('Cannot inspect video: '+report[-500:])
    return streams

def extract(exe,path,index):
    data=command(exe,'-loglevel','error','-i',path,'-map',f'0:s:{index}','-f','srt','pipe:1')
    return data.decode('utf-8-sig',errors='replace').replace('\r','')

def diagnose(path,exe=None):
    if not exe:
        import imageio_ffmpeg
        exe=imageio_ffmpeg.get_ffmpeg_exe()
    streams=inspect(exe,path)
    subs=[s for s in streams if s[1]=='Subtitle']
    lines=[path.name, f'Embedded subtitle tracks: {len(subs)}']
    if not subs:lines.append('No embedded subtitles found. Check that you selected the output copy.')
    for i,(lang,_,codec,flags) in enumerate(subs):
        lines.append(f'{i+1}. {lang or "unknown"} / {codec}'+(' / default' if '(default)' in flags else ''))
        try:
            data=extract(exe,path,i)
            times=re.findall(r'(?m)^(\d+:\d+:\d+,\d+) --> (\d+:\d+:\d+,\d+)',data)
            if not times:lines.append('No decodable text cues found.')
            else:lines.append(f'{len(times)} readable cues. First at {times[0][0]}, last ends at {times[-1][1]}.')
        except RuntimeError as exc:lines.append('Text decoding failed: '+str(exc)[-240:])
    return '\n'.join(lines)

def mux(movie,en,ja=None,default=True,log=print,exe=None,mkv=False):
    if not exe:
        import imageio_ffmpeg
        exe=imageio_ffmpeg.get_ffmpeg_exe()
    from local import parse
    ext='.mkv' if mkv else '.mp4'
    codec='subrip' if mkv else 'mov_text'
    base=movie.stem if not en and movie.stem.lower().endswith('.subtitled') else movie.stem+'.subtitled'
    dest=movie.with_name(base+ext)
    number=1
    while dest.exists():
        number+=1
        dest=movie.with_name(f'{base}-{number}'+ext)
    orig=inspect(exe,movie)
    old=[s for s in orig if s[1]=='Subtitle']
    extra=[(en,'eng','English')]
    if en is None:
        if not mkv or not old:raise ValueError('No embedded track. Choose the original movie and English SRT instead.')
        extra=[]
    if ja:extra.append((ja,'jpn','Japanese'))
    args=['-loglevel','error','-i',movie]
    for src,lang,name in extra:
        parse(src)
        args.extend(['-i',src])
    if mkv:
        args.extend(['-map','0:v','-map','0:a?','-map','0:s?'])
    else:args.extend(['-map','0'])
    for i in range(len(extra)):args.extend(['-map',f'{i+1}:s:0'])
    args.extend(['-map_metadata','0','-map_chapters','0','-c','copy'])
    if mkv:
        for i,s in enumerate(old):
            if s[2]=='mov_text':args.extend([f'-c:s:{i}','subrip'])
    else:args.extend(['-movflags','+faststart'])
    if default and extra:
        for i in range(len(old)):args.extend([f'-disposition:s:{i}','-default'])
    for i,(_,lang,name) in enumerate(extra,len(old)):
        args.extend([f'-c:s:{i}',codec,f'-metadata:s:s:{i}',f'language={lang}',
                     f'-metadata:s:s:{i}',f'handler_name={name}',f'-metadata:s:s:{i}',f'title={name}',f'-disposition:s:{i}',
                     'default' if default and lang=='eng' else '0'])
    log('Copying streams to '+str(dest))
    with tempfile.TemporaryDirectory(dir=movie.parent,prefix='EvelK-') as folder:
        tmp=Path(folder)/('verify'+ext)
        command(exe,*args,tmp)
        result=inspect(exe,tmp)
        subs=[s for s in result if s[1]=='Subtitle']
        av=lambda tracks:sorted(s[1:3] for s in tracks if s[1] in ('Audio','Video'))
        if av(result)!=av(orig) or len(subs)!=len(old)+len(extra):
            raise RuntimeError('Audio/video or subtitle track check failed.')
        for i,(src,lang,name) in enumerate(extra,len(old)):
            if subs[i][0]!=lang or subs[i][2]!=codec:raise RuntimeError('Subtitle language or codec check failed')
            data=extract(exe,tmp,i)
            count=data.count(' --> ')
            if count!=len(parse(src)) or not count:raise RuntimeError('Subtitle round-trip count mismatch')
            log(f'Checked {name} | {codec} | {count} readable cues')
        if not extra:
            verified=0
            for i,s in enumerate(old):
                if s[2] not in ('mov_text','subrip'):continue
                count=extract(exe,movie,i).count(' --> ')
                if not count or extract(exe,tmp,i).count(' --> ')!=count:
                    raise RuntimeError('Embedded subtitle verification failed')
                log(f'Checked {s[0]} | {count} readable cues')
                verified+=1
            if not verified:raise ValueError('No supported timed text track. Use an English SRT instead.')
        if dest.exists():raise FileExistsError(dest)
        tmp.rename(dest)
    log('Verified and saved '+str(dest))
    return dest
