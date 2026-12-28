"""Maximum-only gap recovery. All window positions are absolute milliseconds."""
import agreement as ag
from bisect import bisect_left

def grid(lo,hi,size):
    pos=lo
    while pos<hi:
        end=min(hi,(pos//size+1)*size)
        yield pos,end
        pos=end

def enhance(clip):
    """Mild spectral floor reduction and speech emphasis, preserving sample count."""
    import numpy as np
    hop=160
    n=480
    padded=np.pad(clip,(n,n+(-len(clip))%hop))
    win=np.hanning(n)
    frames=np.lib.stride_tricks.sliding_window_view(padded,n)[::hop]
    fft=np.fft.rfft(frames*win)
    mag=np.abs(fft)
    floor=np.percentile(mag,18,axis=0)
    freq=np.fft.rfftfreq(n,1/16000)
    eq=np.interp(freq,[0,75,170,900,2400,4900,7600,8000],[0,.18,.9,1,1.35,1.15,.35,.2])
    fft*=eq*np.maximum(.38,1-.8*floor/(mag+1e-9))
    out=np.zeros_like(padded,dtype=np.float64)
    for i,row in enumerate(np.fft.irfft(fft,n)*win):
        out[i*hop:i*hop+n]+=row
    out=out[n:n+len(clip)]/1.125
    # Smooth local gains prevent one loud transient from muting the rest.
    rms=np.sqrt(np.mean(frames**2,axis=1))
    gain=np.clip(.065/(rms+.003),1,6)
    gain=np.convolve(np.pad(gain,(10,10),mode='edge'),np.ones(21)/21,'valid')
    out*=np.interp(np.arange(len(out)),np.arange(len(frames))*hop-n//2,gain)
    return (.95*np.tanh(out/.95)).astype(np.float32)

def split_support(r,checks):
    """Require complete coverage across consecutive segments of a shifted decode."""
    from detection import reject
    import maximum as m
    if not r.get('aligned') or r.get('edge') or reject(r) or m.excluded(r):return
    target=m.key(r['text'])
    if len(target)<8 or len(ag.base(target))<6:return
    rows=sorted(checks,key=lambda q:q['start'])
    for i,first in enumerate(rows):
        if not first['start']<=r['start']+.35:break
        joined=''
        for j,q in enumerate(rows[i:i+3]):
            if (q['window']!=first['window'] or abs(q['window']-r['window'])<450 or
                m.excluded(q) or reject(q) or ag.confidence(q)<.46 or
                min(q['end'],r['end'])-max(q['start'],r['start'])<.2):break
            if j and not -.15<=q['start']-rows[i+j-1]['end']<=.45:break
            part=m.key(q['text'])
            if len(part)<2:break
            joined+=part
            # Permit leading context only. Never discard a suffix (e.g. a negation).
            if (j and joined.endswith(target) and len(joined)-len(target)<=len(m.key(first['text']))-3
                and q['end']>=r['end']-.35 and len(part)>=3):
                return rows[i:i+j+1]

def safe(r):
    from detection import reject
    import maximum as m
    if reject(r) or m.excluded(r):return False
    t=ag.reading(r['text'])
    return len(t)>=4 and not t.startswith(('おつかれ','ありがとう','ごちそうさま','ごしちょう','おやすみ','ごせいちょう'))

def exact(r,q):
    """Strong agreement on distinct audio treatments, even with close window starts."""
    import maximum as m
    if q.get('engine')=='enhanced' or r.get('edge') or q.get('edge'):return False
    if m.key(r['text'])!=m.key(q['text']):return False
    if min(ag.confidence(r),ag.confidence(q))<.64:return False
    if max(r['no_speech_prob'],q['no_speech_prob'])>.22:return False
    overlap=min(r['end'],q['end'])-max(r['start'],q['start'])
    union=max(r['end'],q['end'])-min(r['start'],q['start'])
    return overlap>=.35 and overlap>=.72*union

def support(r,nearby):
    import maximum as m
    matches=[]
    for q in nearby:
        if not m.near(r,q) or not safe(q) or q['engine']=='enhanced':continue
        strict=exact(r,q)
        if strict or (not r.get('padding') and len(ag.base(ag.reading(r['text'])))>=4 and ag.pair(r,q,True)):
            matches.append((strict,m.rank(q),q))
    return max(matches,key=lambda v:v[:2])[2] if matches else None

def recover(result,left,right,spans,scan,confirm,record,counts):
    import maximum as m
    from profiles import interval
    pool=sorted(left+right,key=lambda r:r['start'])
    starts=[r['start'] for r in pool]
    proposals=[]
    def inside(r):
        a,b=interval(r)
        return any(x<=a and b<=y for x,y in spans)
    for r in scan:
        a,b=interval(r)
        if not safe(r) or not inside(r):continue
        if r.get('padding') and (r.get('edge') or ag.confidence(r)<.64 or r['no_speech_prob']>.22):continue
        nearby=pool[bisect_left(starts,r['start']-30):bisect_left(starts,r['end'])]
        other=support(r,nearby) or confirm(r)
        if not other or not safe(other) or other.get('engine')=='enhanced':
            counts['enhanced unsupported']+=1
            record('enhanced unsupported',a,b,r['text'])
            continue
        strict=exact(r,other)
        if r.get('padding') and not strict:continue
        best=other if inside(other) and (r.get('padding') or m.rank(other)>m.rank(r)) else r
        proposals.append((strict,dict(best,extra=True,kotoba=True,evidence='enhanced confirmation'),r,other))
    for strict,r,source,other in sorted(proposals,key=lambda v:(v[0],m.rank(v[1])),reverse=True):
        a,b=interval(r)
        blocked=False
        for p in result:
            gap=max(p['start']-r['end'],r['start']-p['end'])
            if gap<0:
                blocked=True
                break
            if abs(p['start']-r['start'])<4 and ag.similarity(p['text'],r['text'])>=.96:
                # Only separate occurrences with precise corroboration may repeat.
                if not strict or gap<.35 or min(max(p['start']-q['end'],q['start']-p['end']) for q in (source,other))<.35:
                    blocked=True
                    break
        if blocked:
            counts['enhanced duplicates or overlaps']+=1
            record('enhanced duplicate or overlap',a,b,r['text'])
            continue
        result.append(r)
        counts['enhanced confirmation']+=1
        delta=abs(source['window']-other['window'])
        if delta<450:counts['enhanced close matches']+=1
        if source.get('padding'):counts['enhanced boundary matches']+=1
        record('enhanced evidence',a,b,dict(filtered=source['text'],original=other['text'],
            engine=other['engine'],exact=bool(strict),window_delta_ms=delta,padding=bool(source.get('padding'))))
        record('enhanced confirmation',a,b,r['text'])
    result.sort(key=lambda r:r['start'])
