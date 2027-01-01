"""Bounded Ultimate speech retries. Clock values are absolute milliseconds."""
import re
from collections import Counter
from difflib import SequenceMatcher
import numpy as np
import deep_whisper as dw
import speech_consensus as sc
import speech_focus as focus
from maximum import key
from profiles import interval
from detection import silent

def credits(rows,raw,offset,full):
    """Look for a sustained rhythmic tail after a long pause. Never cut the film."""
    end=offset+len(raw)//16
    if not full or offset or end<1200000:return None
    last=0
    for n,row in enumerate(rows):
        a,b=interval(row)
        gap=a-last
        last=max(last,b)
        if not (gap>=40000 and 50000<=end-a<=min(390000,end*.09) and n>=10 and len(rows)-n>=6):continue
        # Repeated onset patterns across the tail are more indicative of music
        # than one loud passage. Test separate 10 second blocks at 50 Hz.
        hits=0
        for t in np.linspace(a,end-11000,5,dtype=int):
            x=raw[t*16:t*16+160000].reshape(-1,320)
            rms=np.sqrt(np.mean(x*x,axis=1))
            if np.percentile(rms,15)<.003:continue
            onset=np.maximum(0,np.diff(np.log(.0001+rms)))
            onset-=onset.mean()
            corr=np.correlate(onset,onset,'full')[len(onset)-1:]
            if max(corr[16:86])>.14*max(1e-7,corr[0]):hits+=1
        if hits>=3:return a
    return None

def plan(rows,pool,voice,raw,offset,tail=None):
    end=offset+len(raw)//16
    ranges=sc.merge(interval(r) for r in rows)
    voice=sc.merge(voice)
    options=[]
    # Inspect surviving fragments, including readings clipped by occupied edges.
    for x in pool:
        a,b=x['a'],x['b']
        k=key(x['text'])
        if a<offset or b>end or b-a<230 or b-a>8500 or len(k)<3 or sc.BAD.search(x['text']) or sc.stock(x['text']):continue
        hits=[r for r in rows if r['start']*1000<b and r['end']*1000>a]
        if hits:
            if len(hits)!=1:continue
            base=key(hits[0]['text'])
            if k in base or base in k or SequenceMatcher(None,k,base).ratio()>.54:continue
            if x['lp'] is None or x['lp']<-.74 or x['ns']>.38:continue
        options.append((a,b,x['method'],k,bool(hits)))
    # Collapse evidence into small retry windows. Do not process every quiet second.
    groups=[]
    for a,b,m,k,mixed in sorted(options):
        if groups and a<groups[-1][1]+300 and b-groups[-1][0]<=7200:
            g=groups[-1];g[1]=max(b,g[1]);g[2].add(m);g[3]=max(g[3],len(k));g[4]|=mixed
        else:groups.append([a,b,{m},len(k),mixed])
    tasks=[]
    for a,b,methods,length,mixed in groups:
        if tail and a>=tail:continue
        vad=sc.overlap(a,b,voice)
        if mixed and len(methods)<2 and length<6:continue
        if not vad and length<4 and len(methods)<2:continue
        score=3*min(3,len(methods))+min(length,12)*.4+vad
        tasks.append((score,a,b,'overlap' if mixed else 'fragment'))
    # Untranscribed breaks shorter than the normal 20-second gap setting.
    # Reserve part of the budget for gaps with no recognizer output at all.
    brief=[interval(r)[0] for r in rows if interval(r)[1]-interval(r)[0]<=1800 and len(key(r['text']))<=10]
    for a,b in silent(ranges,offset,tail or end):
        if not 1250<=b-a<=24000:continue
        # Keep short narrative pauses whole. Rapid, brief exchanges interspersed
        # with long breaks are also worth checking when VAD missed the voices.
        sparse=b-a>=6500 and sum(a-25000<t<b+25000 for t in brief)>=4
        width=9500 if b-a<=9500 or sparse else 6500
        for start in range(a,b,width-1000):
            stop=min(b,start+width)
            if start!=a and stop-start<=1000:continue
            if stop-start<950:continue
            clip=raw[(start-offset)*16:(stop-offset)*16]
            if len(clip)<1600:continue
            movement,contrast=focus.rank(clip)
            if movement<.055:continue
            voiced=sc.overlap(start,stop,voice)
            rms=float(np.sqrt(np.mean(clip*clip)))
            if rms<.0008:continue
            kind='sparse' if sparse else 'quiet' if rms<.028 else 'background'
            # A persistent background can obscure short replies even when
            # the detector has no speech interval. Prefer it over a loud peak.
            floor=0.
            if sparse:
                frames=clip[:len(clip)//640*640].reshape(-1,640)
                floor=float(np.percentile(np.sqrt(np.mean(frames*frames,axis=1)),20))
            tasks.append((min(6.,floor*100)+movement*10+2*voiced+contrast+.2*min(6,(stop-start)/1000),start,stop,kind))
    budget=min(120,max(6,(end-offset)//52500))
    tasks.sort(reverse=True)
    selected=[]
    def take(kind,limit):
        for _,a,b,tag in tasks:
            if not limit or len(selected)>=budget:break
            if kind and tag!=kind:continue
            if any(min(d,b)-max(c,a)>.4*min(d-c,b-a) for c,d,_ in selected):continue
            selected.append((a,b,tag));limit-=1
    for kind in ('fragment','quiet','background','overlap','sparse'):take(kind,max(1,budget//6))
    take(None,budget)
    return sorted(selected)

def add_turns(rows,pool,reads,record):
    """Preserve original words. Combine distinct, staggered, well timed turns only."""
    out=list(rows)
    count=0
    for x in reads:
        if x['method']!='detail original' or x['lp']<-.42 or x['ns']>.12:continue
        a,b=x['a'],x['b']
        k=key(x['text'])
        if len(k)<4 or sc.valid(dict(x,key=k)):continue
        hits=[i for i,r in enumerate(out) if interval(r)[0]<b and interval(r)[1]>a]
        if len(hits)!=1:continue
        i=hits[0];row=out[i];c,d=interval(row)
        base=key(row['text'])
        if not row.get('aligned') or row.get('extra') or len(base)+len(k)>32:continue
        if not (c+500<=a<d and d-a<=650 and b>=d+500 and b-c<=6500):continue
        if re.search('[「」『』]',row['text']+x['text']) or k in base or base in k:continue
        if SequenceMatcher(None,k,base).ratio()>.45:continue
        votes={z['method'] for z in pool if abs(a-z['a'])<400 and abs(b-z['b'])<450 and
               not z['boundary'] and (z['aligned'] or z['method']=='Kotoba') and z['lp'] is not None and z['lp']>=-.6
               and z['ns']<=.2 and key(z['text'])==k}
        if not {'Kotoba','detail original','detail focus'}<=votes:continue
        if any(key(r['text'])==k and abs(interval(r)[0]-a)<10000 for r in out):continue
        out[i]=dict(row,text='「'+row['text']+'」「'+x['text']+'」',end=b/1000,
                    evidence='confirmed overlapping turns',extra=True)
        record('confirmed overlapping turns',c,b,out[i]['text']);count+=1
    return out,count

def run(rows,pool,voice,raw,offset,model,record,log,full):
    end=offset+len(raw)//16
    tail=credits(rows,raw,offset,full)
    if tail:
        record('possible end credits',tail,end,dict(action='preserve captions, skip extra retries'))
        log(f'Possible end credits | {tail/1000:.1f}s | earlier captions retained')
    tasks=plan(rows,pool,voice,raw,offset,tail)
    log(f'Dialogue recovery | {len(tasks)} windows | '+str(dict(Counter(t for _,_,t in tasks))))
    reads=[]
    weighted=[]
    def capture(event,a,b,d):
        if event in ('whisper candidate','whisper rejected') and a<b and (not tail or b<=tail):
            sc.collect(weighted,event,a,b,d)
        record(event,a,b,d)
    for n,(a,b,kind) in enumerate(tasks,1):
        if n%10==0:log(f'Dialogue recovery | {n}/{len(tasks)}')
        record('dialogue retry window',a,b,kind)
        for mode,pad in [('detail original',360),('detail focus',880)]:
            lo=max(offset,a-pad);hi=min(end,b+pad)
            clip=raw[(lo-offset)*16:(hi-offset)*16]
            if len(clip)<1600 or np.max(np.abs(clip))<.002:continue
            if mode=='detail focus':
                clip=dw.compress(clip if kind=='quiet' else focus.soften(clip))
            for r in dw.recognize(model,clip,lo,mode,capture,True):
                u,v=interval(r)
                if not (lo<=u<v<=hi and u<b and v>a and (not tail or v<=tail)):continue
                sc.collect(reads,'whisper candidate',u,v,r)
    # Require exact fresh agreement, close word times and an independent signal.
    # Rejected guesses never enter this vote.
    voice=sc.merge(voice)
    accepted=[]
    additional=0
    for x in reads:
        if x['method']!='detail original':continue
        a,b=x['a'],x['b'];k=key(x['text'])
        if sc.valid(dict(x,key=k)) or x['lp']<-.58 or x['ns']>.23:continue
        if not any(z['method']=='detail focus' and key(z['text'])==k and abs(a-z['a'])<=350 and
                   abs(b-z['b'])<=400 and z['lp']>=-.55 and z['ns']<=.22 and not sc.valid(dict(z,key=k)) for z in reads):continue
        prior=any(z['lp'] is not None and z['lp']>=-.83 and not z['boundary'] and
                  key(z['text'])==k and sc.near(x,z) for z in pool)
        if not prior and not sc.overlap(a,b,voice):
            if additional>=16 or len(k)<4 or x['lp']<-.36 or x['ns']>.1:continue
            if any(interval(r)[0]<b and interval(r)[1]>a for r in rows):continue
            lo=max(offset,a-1300);hi=min(end,b+1150)
            additional+=1
            probe=raw[(lo-offset)*16:(hi-offset)*16]
            match=False
            for r in dw.recognize(model,probe,lo,'detail verification',record,True):
                u,v=interval(r)
                if (key(r['text'])==k and abs(u-a)<320 and abs(v-b)<350 and
                    r['avg_logprob']>=-.42 and r['no_speech_prob']<=.16):match=True
            if not match:continue
        elif not prior and (len(k)<5 or x['lp']<-.4):continue
        if len(k)<3 or (len(k)<5 and (x['lp']<-.4 or (prior and not sc.overlap(a,b,voice)))):continue
        if re.fullmatch('[ァ-ヿー]+',x['text']):continue
        accepted.append(x)
    out,turns=add_turns(rows,pool+reads,accepted,record)
    for x in accepted:
        a,b=x['a'],x['b']
        if any((a<d and b>c) or (abs(a-c)<20000 and key(x['text'])==key(r['text']))
               for r in out for c,d in [interval(r)]):continue
        out.append(dict(start=a/1000,end=b/1000,text=x['text'],extra=True,aligned=True,
                        evidence='dialogue recovery',engine=x['method'],avg_logprob=x['lp'],
                        no_speech_prob=x['ns'],compression_ratio=x['cr']))
        record('dialogue recovered',a,b,x['text'])
    def verify(a,b):
        left=max(offset,a-950)
        right=min(tail or end,b+1550)
        checks=[]
        clip=raw[(left-offset)*16:(right-offset)*16]
        for r in dw.recognize(model,dw.compress(clip),left,'detail confirm',record,True):
            u,v=interval(r)
            if left<=u<v<=right:sc.collect(checks,'whisper candidate',u,v,r)
        return checks
    import weighted_dialogue
    before=len(out)
    out=weighted_dialogue.extend(out,pool+weighted,voice,offset,tail or end,record,log,verify)
    stats=dict(weighted=len(out)-before,windows=len(tasks),third_checks=additional,added=len(out)-len(rows),overlapping_turns=turns,possible_credits_ms=tail)
    record('dialogue summary',offset,end,stats)
    log('Dialogue summary | '+str(stats))
    return sorted(out,key=interval)
