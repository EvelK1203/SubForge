"""Final checks and lossless two-line pagination for Ultimate subtitles."""
import re,textwrap
from collections import Counter
import editorial as ed

PEOPLE=(r'i|me|my|mine|myself',r'you|your|yours|yourself|yourselves',r'we|us|our|ours|ourselves',
        r'he|him|his|himself',r'she|her|hers|herself',r'they|them|their|theirs|themselves')
EXPLICIT=('私(?!たち|達)|僕(?!ら)|俺(?!ら)|あたし','あなた|お前|君(?!たち)|きみ','私たち|私達|僕ら|俺ら|我々','彼(?!女|ら)','彼女','彼ら|彼女たち')
def shift(ja,old,new):
    def roles(s):
        return [i for m in re.finditer(r'\b(?:'+'|'.join('('+x+')' for x in PEOPLE)+r')\b',s,re.I) for i in [m.lastindex-1]]
    a,b=roles(old),roles(new)
    if not a or not b or a==b:return False
    if a[0]!=b[0]:
        return not (re.search(EXPLICIT[b[0]],ja) and not re.search(EXPLICIT[a[0]],ja))
    if any(not re.search(EXPLICIT[k],ja) for k in set(b)-set(a)):return True
    if len(a)==len(b) and set(a)==set(b):return True
    return bool(set(a)-set(b) and set(b)-set(a))

def terminology(hints,t):
    def replace(m):
        v='chaser' if m.group().lower() in ('oni','ghost','demon','ogre','devil','monster') else 'chasers'
        return v.capitalize() if m.group()[0].isupper() else v
    if '鬼' in hints and not re.search(r'(?i)\b(?:not|isn.t) (?:a |the )?(?:ghost|demon|oni|monster)\b',t):
        t=re.sub(r'\b(ghosts?|demons?|ogres?|oni|devils?|monsters?)\b',replace,t,flags=re.I)
        t=re.sub(r'\bthe player who is it\b','the chaser',t,flags=re.I)
    if 'マジックミラー' in hints:
        t=re.sub(r'\bmagic(?:al)? mirror','one-way mirror',t,flags=re.I)
    return t

def wrap(t):
    return textwrap.wrap(t,42,break_on_hyphens=False,break_long_words=False)
def oversize(t):
    if '|' in t:return not ed.dialogue(t)
    return len(wrap(ed.polish(t)))>2 or any(len(x)>42 for x in wrap(t))

def pages(a,b,t,turns):
    lines=turns or wrap(t)
    if len(lines)<=2:return [(a,b,'\n'.join(lines))]
    # Keep complete words, balance page sizes, and preserve the time interval.
    n=(len(lines)+1)//2
    if b-a<n*600:
        words=t.split()
        j=min(range(1,len(words)),key=lambda j:abs(len(' '.join(words[:j]))-len(t)/2))
        return [(a,b,' '.join(words[:j])+'\n'+' '.join(words[j:]))]
    groups=['\n'.join(lines[k:k+2]) for k in range(0,len(lines),2)]
    weight=sum(map(len,groups))
    duration=b-a
    out=[];start=a;used=0
    for j,txt in enumerate(groups,1):
        used+=len(txt)
        end=max(start+600,min(b-600*(n-j),a+duration*used//weight))
        out.append((start,end,txt))
        start=end
    return out

def partition(flags):
    return ([f for f in flags if f['priority']!='info'],[f for f in flags if f['priority']=='info'])

def quality(en,flags,stats):
    levels=Counter(f['priority'] for f in flags)
    return dict(cues=len(en),high=levels['high'],review=levels['review'],info=levels['info'],
                fast=sum(len(t.replace('\n',' '))>12 and len(t)*1000>21*(b-a) for a,b,t in en),
                over_width=sum(any(len(s)>42 for s in t.splitlines()) for _,_,t in en),
                split=stats.get('paginated',0),shortened=stats.get('shortened',0),
                perspective=stats.get('perspective blocks',0),terms=stats.get('term corrections',0),
                names=stats.get('name corrections',0),quiet=stats.get('gap recoveries',0),rhetorical=stats.get('rhetorical tags',0))

def excerpt(path,start,seconds):
    if not seconds:raise ValueError('Enter a preview duration first.')
    result=[];lo=start*1000;hi=lo+seconds*1000
    def stamp(t):
        h,m,s,ms=map(int,re.split('[:,]',t))
        return ((h*60+m)*60+s)*1000+ms
    for block in re.split(r'\n[ \t]*\n+',path.read_text(encoding='utf-8-sig').strip()):
        lines=block.splitlines()
        if len(lines)<3:raise ValueError('Invalid subtitle entry')
        a,b=map(stamp,re.split(r'\s*-->\s*',lines[1]))
        if a<hi and b>lo:result.append((max(lo,a),min(hi,b),'\n'.join(lines[2:])))
    if not result:raise ValueError('No subtitles in this range.')
    return result
