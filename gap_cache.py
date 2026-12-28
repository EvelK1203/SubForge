"""Verified, local, per-window cache. Store empty successes but never errors."""
import json,os
from pathlib import Path
import quality as qc,library_cache as lc

def home():return qc.reports().parent/'GapCache188'
def entry(movie,track):
    s=movie.stat()
    return home()/(qc.signature(['188.1',os.path.normcase(str(movie.absolute())),s.st_size,s.st_mtime_ns,track,'large-v3'])+'.json')
def valid(k,d):
    if not isinstance(d,dict) or 'error' in d:return False
    try:
        a,b=map(int,k.split('-'))
        return isinstance(d['hits'],list) and all(isinstance(t,str) and t and a<=l<r<=b for l,r,t in d['hits'])
    except (ValueError,TypeError,KeyError):return False
def read(path,log):
    try:
        d=json.loads(path.read_text(encoding='utf8'))
        if d['hash']!=qc.signature(d['windows']) or not isinstance(d['windows'],dict):raise ValueError('checksum')
        return {k:v for k,v in d['windows'].items() if valid(k,v)}
    except FileNotFoundError:return {}
    except (OSError,TypeError,KeyError,ValueError) as exc:
        log('Gap cache ignored | '+str(exc));return {}
def write(path,windows,log):
    try:lc.write(path,dict(windows=windows,hash=qc.signature(windows)))
    except OSError as e:log('Gap cache write skipped | '+str(e))
def clear():
    for p in home().glob('*.json'):p.unlink(missing_ok=True)
