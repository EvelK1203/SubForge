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

def mux(movie,en,ja=None,default=True,log=print,exe=None):
    if not exe:
        import imageio_ffmpeg
        exe=imageio_ffmpeg.get_ffmpeg_exe()
    from local import parse
    dest=movie.with_suffix('.subtitled.mp4')
    if dest.exists():raise FileExistsError(f'Already exists: {dest}')
    orig=inspect(exe,movie)
    old=[s for s in orig if s[1]=='Subtitle']
    extra=[(en,'eng','English')]
    if ja:extra.append((ja,'jpn','Japanese'))
    args=['-loglevel','error','-i',movie]
    for src,lang,name in extra:
        parse(src)
        args.extend(['-i',src])
    args.extend(['-map','0'])
    for i in range(len(extra)):args.extend(['-map',f'{i+1}:s:0'])
    args.extend(['-map_metadata','0','-map_chapters','0','-c','copy'])
    if default:
        for i in range(len(old)):args.extend([f'-disposition:s:{i}','-default'])
    for i,(_,lang,name) in enumerate(extra,len(old)):
        args.extend([f'-c:s:{i}','mov_text',f'-metadata:s:s:{i}',f'language={lang}',
                     f'-metadata:s:s:{i}',f'handler_name={name}',f'-disposition:s:{i}',
                     'default' if default and lang=='eng' else '0'])
    log('Copying streams to '+str(dest))
    with tempfile.TemporaryDirectory(dir=movie.parent,prefix='EvelK-') as folder:
        tmp=Path(folder)/'verify.mp4'
        command(exe,*args,tmp)
        result=inspect(exe,tmp)
        subs=[s for s in result if s[1]=='Subtitle']
        av=lambda tracks:[s[1:3] for s in tracks if s[1] in ('Audio','Video')]
        if av(result)!=av(orig) or len(subs)!=len(old)+len(extra):
            raise RuntimeError('Audio/video or subtitle track check failed.')
        for i,(src,lang,name) in enumerate(extra,len(old)):
            if subs[i][0]!=lang or subs[i][2]!='mov_text':raise RuntimeError('Subtitle language or codec check failed')
            data=command(exe,'-loglevel','error','-i',tmp,'-map',f'0:s:{i}','-f','srt','pipe:1')
            if data.count(b' --> ')!=len(parse(src)):raise RuntimeError('Subtitle round-trip count mismatch')
        if dest.exists():raise FileExistsError(dest)
        tmp.rename(dest)
    log('Verified and saved '+str(dest))
    return dest
