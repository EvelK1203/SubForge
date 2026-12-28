"""Optional gap scan, using movie milliseconds. No changes to cached Japanese."""
import re,unicodedata
from collections import Counter
def gaps(rows,lo,hi,minimum):
    cursor=lo
    for a,b,_ in list(rows)+[(hi,hi,'')]:
        if a-cursor>=minimum*1000:
            for start in range(cursor+150,a-150,12000):
                end=min(start+12000,a-150)
                if end-start>=900:yield start,end
        cursor=max(cursor,b)

def norm(t):return re.sub(r'[\W_]','',unicodedata.normalize('NFKC',t))
def candidates(model,audio,base,a,b,enhance):
    import numpy as np
    from detection import reject
    from quality import stock
    pad=900 if enhance else 250
    start=max(base,a-pad)
    clip=audio[(start-base)*16:(b+pad-base)*16]
    if len(clip)<8000 or np.max(np.abs(clip))<.001:return []
    if enhance:
        # Boost low-level time ranges with a smoothly varying gain.
        pos=np.arange(0,len(clip),1600)
        rms=np.array([np.sqrt(np.mean(clip[max(0,k-1600):k+1600]**2)) for k in pos])
        gain=np.interp(np.arange(len(clip)),pos,np.clip(.08/(rms+.002),1,12))
        clip=np.tanh(clip*gain).astype('float32')
    segments,_=model.transcribe(clip,language='ja',task='transcribe',word_timestamps=True,
        beam_size=5,temperature=0.,condition_on_previous_text=False,vad_filter=False)
    result=[]
    for seg in segments:
        words=seg.words or []
        if not words:continue
        left=start+round(words[0].start*1000);right=start+round(words[-1].end*1000)
        if not a<=(left+right)/2<b or left<a-150 or right>b+150:continue
        t=seg.text.strip()
        row=dict(text=t,start=left/1000,end=right/1000,no_speech_prob=seg.no_speech_prob,
                 compression_ratio=seg.compression_ratio,avg_logprob=seg.avg_logprob)
        if reject(row) or stock(t) or len(norm(t))<4 or len(set(norm(t)))<3:continue
        if re.search(r'(.{1,6})\1{2,}',norm(t)) or np.mean([w.probability for w in words])<.60:continue
        result.append((max(left,a),min(right,b),t))
    return result

def verify(model,audio,base,a,b):
    x,y=[candidates(model,audio,base,a,b,e) for e in (False,True)]
    return [(l,r,t) for l,r,t in x if r-l>=400 and any(
        norm(t)==norm(u) and min(r,q)-max(l,p)>=.6*max(r-l,q-p) for p,q,u in y)]

def merge(rows,risk,meta,hits,log):
    if not hits:return rows,risk
    added=[]
    freq=Counter(norm(t) for _,_,t in hits)
    risky={rows[i-1][0] for i in risk}
    for a,b,t in sorted(hits):
        if b<=a or freq[norm(t)]>2 or (added and a<added[-1][1]):continue
        if any((l<b and a<r) or (min(abs(l-b),abs(a-r))<2500 and norm(t)==norm(u)) for l,r,u in rows):continue
        added.append((a,b,t));risky.add(a)
        meta[a]=dict(origin='recovery',evidence='quiet gap agreement')
    result=sorted(rows+added)
    log(f'Quiet gap recovery | {len(added)} cues inserted for review')
    return result,{i for i,(a,b,t) in enumerate(result,1) if a in risky}

def match(x,y):
    return [(l,r,t) for l,r,t in x if r-l>=400 and any(
        norm(t)==norm(u) and min(r,q)-max(l,p)>=.6*max(r-l,q-p) for p,q,u in y)]

def smart(model,audio,base,a,b,score,dynamic):
    from speech_focus import soften
    adjusted=candidates(model,audio,base,a,b,True)
    # Do not run a second expensive decode on most empty windows.
    if not adjusted and not (dynamic and score>=.32):
        return dict(hits=[],passes=1,mode='no candidate')
    if not adjusted:
        # In a strongly varying mix try the softened sound first. Require
        # independent support from the original before inserting a line.
        focused=candidates(model,soften(audio),base,a,b,False)
        if not focused:return dict(hits=[],passes=2,mode='spectral empty')
        raw=candidates(model,audio,base,a,b,False)
        return dict(hits=match(raw,focused),passes=3,mode='spectral')
    raw=candidates(model,audio,base,a,b,False)
    common=match(raw,adjusted)
    if common or not dynamic or not (raw or adjusted):
        return dict(hits=common,passes=2,mode='paired')
    focused=candidates(model,soften(audio),base,a,b,False)
    return dict(hits=match(raw,focused) or match(adjusted,focused),passes=3,mode='spectral')
