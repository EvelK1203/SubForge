"""Offline evidence reconciliation. All internal intervals are absolute ms."""
import re
from collections import Counter
from bisect import bisect_left
from difflib import SequenceMatcher
import maximum
from profiles import interval
from quality import stock

RAW={'primary','quiet','offset','Kotoba','enhanced','AI'}
ORIGINAL={'primary','quiet','offset','original','original retry','unconfirmed retry','gap retry','gap shifted'}
BAD=re.compile(r'ご視聴|ご清聴|お疲れ|おやすみ|チャンネル|次回予告|おめでとう|字幕作成|ごちそうさま|[�А-Яа-я가-힣]|[♪★]|(.{1,6})\1{2,}')

def collect(pool,event,a,b,d):
    method=event.split()[0]
    boundary=event.endswith(' outside core')
    if event in ('whisper candidate','whisper rejected'):
        if not isinstance(d,dict) or 'avg_logprob' not in d:return
        method=d['mode']
        boundary=d.get('reason')=='outside core'
    elif method not in RAW or not (boundary or event.endswith(' raw')):return
    if not isinstance(d,dict):d={'text':d}
    text=d.get('text','').strip()
    pool.append(dict(a=a,b=b,method=method,text=text,boundary=boundary or bool(d.get('padding')),
                     edge=bool(d.get('edge')),aligned=bool(d.get('aligned') or 'mode' in d),
                     lp=d.get('avg_logprob'),ns=d.get('no_speech_prob'),cr=d.get('compression_ratio'),
                     reason=d.get('reason','')))

def valid(x):
    k=x['key']
    if not 200<=x['b']-x['a']<=min(5500,1100*len(k)):return 'duration'
    if not 2<=len(k)<=64 or not re.search('[ぁ-ヿ一-鿿]',k):return 'length or language'
    if re.fullmatch('[あいうえおぁぃぅぇぉっんーはふへほむ]+',k) or len(set(k))<2:return 'nonverbal'
    if BAD.search(x['text']) or stock(x['text']) or re.search(r'(.{1,6})\1{2,}',k):return 'stock or loop'
    if x['lp'] is None:return '' if x['boundary'] else 'missing confidence'
    if x['lp']<-.93 or x['ns']>.52 or x['cr']>2.15:return 'weak recognition'
    return ''

def near(x,y):
    return min(x['b'],y['b'])-max(x['a'],y['a'])+20>=.50*min(x['b']-x['a'],y['b']-y['a'])

def similar(x,y):
    # A soft match can raise priority, never supply the required exact vote.
    if min(len(x),len(y))<7 or abs(len(x)-len(y))>2:return False
    if re.findall(r'ない|ません|ぬ|[0-9一二三四五六七八九十]+',x)!=re.findall(r'ない|ません|ぬ|[0-9一二三四五六七八九十]+',y):return False
    return SequenceMatcher(None,x,y,autojunk=False).ratio()>=.88

def overlap(a,b,busy):
    i=bisect_left(busy,(b,))
    return i>0 and busy[i-1][1]>a

def merge(spans):
    out=[]
    # JSON restores cached pairs as lists. New detector intervals are tuples.
    for a,b in sorted((start,end) for start,end in spans):
        if out and out[-1][1]>=a:out[-1]=(out[-1][0],max(out[-1][1],b))
        else:out.append((a,b))
    return out

def rank(pool,rows,voice,lo,hi):
    busy=merge(interval(r) for r in rows)
    voice=merge(voice)
    skip=Counter()
    available=[]
    for raw in pool:
        x=dict(raw,key=maximum.key(raw['text']))
        a,b=x['a'],x['b']
        reason='outside range' if a<lo or b>hi else 'occupied' if overlap(a,b,busy) else valid(x)
        if reason:skip[reason]+=1
        else:available.append(x)
    available.sort(key=lambda x:x['a'])
    starts=[x['a'] for x in available]
    choices=[]
    for x in available:
        a,b,k=x['a'],x['b'],x['key']
        nearby=[y for y in available[bisect_left(starts,a-5500):bisect_left(starts,b)] if near(x,y)]
        votes=[y for y in nearby if y['key']==k]
        methods={y['method'] for y in votes}
        timed={y['method'] for y in votes if not y['boundary'] and y['lp'] is not None}
        soft={y['method'] for y in nearby if y['method'] not in methods and similar(k,y['key'])}
        anchor=x['lp'] is not None and not x['boundary'] and x['aligned']
        strong=anchor and x['lp']>=-.65 and x['ns']<=.28 and x['cr']<=2
        vad=overlap(a,b,voice)
        # Multiple boundary observations can corroborate a weak, precisely timed
        # original but can never set the exported start or end themselves.
        corroborated=(anchor and x['method'] in ORIGINAL and vad and len(k)>=5
            and 'Kotoba' in methods and len(methods)>=5 and len(timed)>=3
            and x['lp']>=-.82 and x['ns']<=.25 and x['cr']<=1.8 and b-a<=3000
            and len({y['method'] for y in votes if abs(y['b']-b)<=550})>=4)
        fresh=({'gap retry','gap shifted'}<=timed and vad and len(k)>=4
            and all(any(y['method']==mode and y['lp'] is not None and y['lp']>=-.45
                        and y['ns']<=.15 and abs(y['a']-a)<350 and abs(y['b']-b)<350
                        for y in votes) for mode in ('gap retry','gap shifted')))
        score=(int(fresh)+2*min(3,len(timed))+min(2,len(methods-timed))+2*('Kotoba' in methods)
               +int(bool(methods&ORIGINAL))+2*strong+int(vad)+int(bool(soft))-int(x['edge'])-2*x['boundary'])
        reason=''
        if re.fullmatch(r'[ァ-ヿー]{2,}(?:さん|ちゃん|くん|君|様)?',x['text'].strip('。、！？ ')) and 'Kotoba' not in timed:
            reason='unverified phonetic name or chant'
        elif not (strong or corroborated):reason='needs reliable word timing'
        elif len(timed)<2 or not timed&ORIGINAL:reason='needs original and second timed reading'
        elif len(k)<4 and (not vad or len(methods)<3 or x['lp']<-.48):reason='short expression'
        elif score<9:reason='insufficient support'
        elif not (vad or 'Kotoba' in methods or len(timed)>=3):reason='needs independent support'
        elif not any(not y['boundary'] and y['method']!=x['method'] and y['lp']>=-.75 and
                     y['ns']<=(.40 if vad and x['ns']<=.20 and abs(y['a']-a)<=200 and abs(y['b']-b)<=200 else .35)
                     and abs(y['b']-b)<=700 and (corroborated or abs(y['a']-a)<=max(900,(b-a)*.4)) for y in votes):reason='weak or displaced second reading'
        choices.append(dict(x,score=score,methods=sorted(methods),timed=sorted(timed),similar=sorted(soft),
                            voice=vad,boundary_support=corroborated,decision=reason or 'accept'))
    choices.sort(key=lambda x:(x['decision']=='accept',x['score'],x['aligned'],-(x['b']-x['a']),x['lp'] if x['lp'] is not None else -10),reverse=True)
    chosen=[]
    for x in choices:
        if any(y['key']==x['key'] and near(x,y) for y in chosen):continue
        chosen.append(x)
    return chosen,skip

def combine(rows,pool,voice,lo,hi,record,log):
    choices,skip=rank(pool,rows,voice,lo,hi)
    out=list(rows)
    for x in choices:
        a,b=x['a'],x['b']
        if x['decision']=='accept':
            if any((a<d and b>c) or (maximum.key(y['text'])==x['key'] and abs(a-c)<30000)
                   for y in out for c,d in [interval(y)]):
                x['decision']='overlap or repeat'
            else:
                out.append(dict(start=a/1000,end=b/1000,text=x['text'],extra=True,aligned=True,
                                evidence='speech consensus',engine=x['method'],avg_logprob=x['lp'],
                                no_speech_prob=x['ns'],compression_ratio=x['cr'],edge=x['edge']))
        record('consensus decision',a,b,x)
    summary=dict(added=len(out)-len(rows),excluded=dict(skip),decisions=dict(Counter(x['decision'] for x in choices)))
    record('consensus summary',lo,hi,summary)
    log('Speech consensus | '+str(summary))
    return sorted(out,key=interval)

def gap_voice(audio,offset,rows,record,log):
    """Run a fresh VAD on boosted original audio in bounded chunks."""
    import numpy as np
    from faster_whisper.vad import get_speech_timestamps,VadOptions
    spans=[]
    options=VadOptions(threshold=.32,min_speech_duration_ms=130,max_speech_duration_s=8,
                       min_silence_duration_ms=260,speech_pad_ms=100)
    busy=merge(interval(r) for r in rows)
    for base in range(0,len(audio),16000*60):
        core=max(0,base-16000)
        part=audio[core:base+16000*61]
        # Gentle compression increases quiet voices without normalizing silence.
        samples=np.tanh(part*2.6).astype('float32')
        for seg in get_speech_timestamps(samples,options):
            a=offset+(core+seg['start'])//16
            b=offset+(core+seg['end'])//16
            if not overlap(a,b,busy):spans.append((a,b))
    spans=merge(spans)
    for a,b in spans:record('gap voice',a,b,None)
    log(f'Gap voice detection | {len(spans)} unoccupied intervals')
    return spans

def retry_targets(pool,rows,voice,extra,lo,hi):
    choices,_=rank(pool,rows,voice,lo,hi)
    reserved=merge([interval(r) for r in rows]+[(x['a'],x['b']) for x in choices if x['decision']=='accept'])
    todo=[]
    for x in choices:
        a,b=x['a'],x['b']
        if overlap(a,b,reserved):continue
        if len(x['methods'])<2 and not x['voice']:continue
        if x['score']<3 and not (x['voice'] and x['boundary']) and len(x['methods'])<2:continue
        boundary_bonus=6 if len(x['methods'])>=2 and x['boundary'] and len(x['key'])>=4 else 0
        todo.append((x['score']+2*x['voice']+min(3,len(x['methods']))+boundary_bonus,a,b))
    # Reserve a share for voice intervals that have no surviving text.
    unseen=[(4,a,b) for a,b in extra if 350<=b-a<=6500 and not overlap(a,b,reserved)
            and not any(a<d and b>c for _,c,d in todo)]
    unseen.sort(key=lambda t:abs(t[2]-t[1]-1800))
    limit=min(160,max(8,(hi-lo)//60000))
    selected=[]
    first=min(len(unseen),limit//3)
    ordered=unseen[:first]+sorted(todo,key=lambda q:(-q[0],q[1]))+unseen[first:]
    for priority,a,b in ordered:
        if any(a<d+300 and b>c-300 for c,d in selected):continue
        selected.append((a,b))
        if len(selected)>=limit:break
    return sorted(selected)

def recover(rows,pool,voice,raw,offset,model,record,log):
    from deep_whisper import recognize
    end=offset+len(raw)//16
    try:
        extra=gap_voice(raw,offset,rows,record,log)
    except Exception as exc:
        log('Additional speech detector unavailable | '+str(exc))
        extra=[]
    voice[:]=merge(voice+extra)
    targets=retry_targets(pool,rows,voice,extra,offset,end)
    record('gap retry plan',offset,end,dict(intervals=targets))
    log(f'Targeted speech recovery | {len(targets)} unresolved intervals')
    def capture(event,a,b,d):
        collect(pool,event,a,b,d)
        record(event,a,b,d)
    for n,(a,b) in enumerate(targets,1):
        if n%10==0 or n==1:log(f'Targeted speech recovery | {n}/{len(targets)}')
        previous=None
        for mode,pad in [('gap retry',500),('gap shifted',1450)]:
            start,stop=max(offset,a-pad),min(end,b+pad)
            if previous==(start,stop):continue
            previous=start,stop
            clip=raw[(start-offset)*16:(stop-offset)*16]
            if not len(clip) or max(abs(clip.min()),abs(clip.max()))<.002:break
            record('gap retry window',start,stop,dict(mode=mode,target=[a,b]))
            # Collect both reads even when the first one fails confidence checks.
            list(recognize(model,clip,start,mode,capture,True))
    return combine(rows,pool,voice,offset,end,record,log)
