"""Speech profiles. All time intervals are absolute milliseconds."""
from bisect import bisect_left
from collections import Counter
import re
from subtitles import stamp
import quality as qc

STANDARD,ENHANCED,MAXIMUM,ULTIMATE=PROFILES=('Standard','Enhanced','Maximum Accuracy','Ultimate Accuracy')
DUAL=(MAXIMUM,ULTIMATE)
KOTOBA='kotoba-tech/kotoba-whisper-v2.0-faster'

def interval(row):
    return round(row['start']*1000),round(row['end']*1000)

def suspect(r):
    return (r['avg_logprob']<-.6 or r['compression_ratio']>1.9 or r['no_speech_prob']>.3
            or bool(re.search(r'(.)\1{8,}|(.{2,10})\2{4,}',r['text'])))

def plan(rows,lo,hi,adaptive,recover,gap):
    from detection import silent,chunks
    if not adaptive:return list(chunks(lo,hi,18000))
    spans=[]
    if recover:
        for a,b in silent(map(interval,rows),lo,hi):
            if b-a>=min(5000,gap*1000):spans.append((a,b))
    for i,r in enumerate(rows):
        if suspect(r) or r.get('extra') or (i and r['text']==rows[i-1]['text']):
            a,b=interval(r)
            spans.append((max(lo,a-1200),min(hi,b+1200)))
    merged=[]
    for a,b in sorted(spans):
        if merged and a<=merged[-1][1]+400:merged[-1]=(merged[-1][0],max(merged[-1][1],b))
        else:merged.append((a,b))
    return [pair for a,b in merged for pair in chunks(a,b,10000)]

def reconcile(rows,other,record):
    from detection import reject
    result=list(rows)
    starts=[interval(r)[0] for r in rows]
    counts=Counter()
    for r in other:
        a,b=interval(r)
        why=reject(r)
        if why or qc.stock(r['text']) or re.search(r'(.)\1{8,}|(.{2,10})\2{4,}',r['text']):
            counts['excluded']+=1
            record('Kotoba excluded',a,b,why or 'stock or repetition')
            continue
        j=bisect_left(starts,a)
        neighbors=result[max(0,j-1):bisect_left(starts,b)]
        hits=[p for p in neighbors if interval(p)[1]>a]
        if hits:
            if len(hits)==1 and hits[0]['text']==r['text']:
                counts['agreement']+=1
                continue
            # Do not change timing or overwrite plausible speech.
            if len(hits)==1:
                p=hits[0];x,y=interval(p)
                overlap=min(b,y)-max(a,x)
                if (overlap>=.7*max(b-a,y-x) and qc.weak(p) and not suspect(r)
                    and not p.get('kotoba') and r['avg_logprob']>p['avg_logprob']+.2):
                    record('Kotoba correction',x,y,dict(before=p['text'],after=r['text']))
                    result[bisect_left(starts,x)]=dict(r,start=x/1000,end=y/1000,extra=True,kotoba=True)
                    counts['corrected']+=1
                    continue
            counts['conflicts kept primary']+=1
            record('Kotoba conflict',a,b,r['text'])
            for p in hits:
                if suspect(p):p['conflict']=True
            continue
        if suspect(r) or any(p['text']==r['text'] and abs(p['start']-r['start'])<12 for p in result[max(0,j-1):j+1]):
            counts['excluded']+=1
            continue
        starts.insert(j,a)
        result.insert(j,dict(r,extra=True,kotoba=True))
        counts['added']+=1
        record('Kotoba addition',a,b,r['text'])
    return result,dict(counts)

def coverage(rows,lo,hi,record,log):
    from detection import silent
    gaps=sorted(((a,b) for a,b in silent(map(interval,rows),lo,hi) if b-a>=5000),key=lambda x:x[0]-x[1])
    for a,b in gaps:record('no transcript for 5s or longer',a,b)
    seconds=sum(b-a for a,b in map(interval,rows))/1000
    label=f'Japanese transcript | {len(rows)} cues | {seconds:.1f}s captioned | {len(gaps)} gaps of 5s or more'
    log(label)
    record('coverage',lo,hi,label)
    for a,b in gaps[:5]:log(f'Check gap {stamp(a)} to {stamp(b)} | {(b-a)/1000:.1f}s')

_romaji=re.compile(r"(?i)\b(?:kudasai|arigatou?|onegaishimasu|daijoubu|sumimasen|wakari(?:masu|mashita)|shimasu|desu|hontou?|sugoi|chotto|masen|shite|nani|doushite|korewa)\b")
_syllables=re.compile(r"(?i)(?:(?:[kgsztdnhbpmyrwfjv]|ch|sh|ts|ky|gy|ny|hy|by|py|ry|j)?[aeiou]|n){2,}")

def phonetic(t):
    if _romaji.search(t):return True
    words=re.findall('[A-Za-z]+',t)
    return (len(words)>=2 and sum(map(len,words))>=11 and
            all(_syllables.fullmatch(w) for w in words)
            and any(w.islower() for w in words))
