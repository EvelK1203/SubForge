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

def recover(result,left,right,spans,scan,confirm,record,counts):
    import maximum as m
    from detection import reject
    from profiles import interval
    pool=sorted(left+right,key=lambda r:r['start'])
    starts=[r['start'] for r in pool]
    proposals=[]
    for r in scan:
        if reject(r) or m.excluded(r) or len(ag.base(ag.reading(r['text'])))<4:continue
        if m.key(r['text']) in ('お疲れ様でした','お疲れさまでした','ありがとうございました','ごちそうさまでした'):continue
        a,b=interval(r)
        if not any(x<=a and b<=y for x,y in spans):continue
        if any(m.near(r,p) for p in result):continue
        nearby=pool[bisect_left(starts,r['start']-30):bisect_left(starts,r['end'])]
        matches=[p for p in nearby if not reject(p) and ag.pair(r,p,True)]
        other=max(matches,key=m.rank) if matches else confirm(r)
        if not other or reject(other) or m.excluded(other):continue
        best=max((other,r),key=m.rank)
        a,b=interval(best)
        if not any(x<=a and b<=y for x,y in spans):continue
        proposals.append(dict(best,extra=True,kotoba=True,evidence='enhanced confirmation'))
    for r in sorted(proposals,key=m.rank,reverse=True):
        if any((p['start']<r['end'] and r['start']<p['end']) or
               (abs(p['start']-r['start'])<4 and ag.similarity(p['text'],r['text'])>=.96)
               for p in result):continue
        result.append(r)
        counts['enhanced confirmation']+=1
        record('enhanced confirmation',*interval(r),r['text'])
    result.sort(key=lambda r:r['start'])
