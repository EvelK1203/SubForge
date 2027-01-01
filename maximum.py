"""Maximum Accuracy. Keep the two recognizers sequential and use the movie clock."""
import re,unicodedata
from collections import Counter
from bisect import bisect_left
import profiles as pf
import quality as qc
import agreement as ag
import whisper_recovery as wr


def key(text):
    text=unicodedata.normalize('NFKC',text)
    return ''.join(chr(ord(x)-96) if 'ァ'<=x<='ヶ' else x.casefold() for x in text if x.isalnum())

def excluded(r):
    from detection import reject
    text=key(r['text'])
    why=reject(r)
    if why=='short or nonverbal' and r.get('engine')=='primary' and text in ('はい','うん','え','いいえ'):why=''
    if why and why not in ('low confidence','implausible duration'):return why
    if text in ('お疲れ様でした','お疲れさまでした','ありがとうございました','ごちそうさまでした') and r['end']-r['start']>=6:return 'extended sign-off'
    if qc.stock(r['text']) or re.search('最後の動画でお会い|ご視聴|ご清聴|おやすみなさい|ちゃんねる登録|字幕作成',text):return 'stock'
    if re.search(r'(.)\1{8,}|(.{2,10})\2{4,}',text):return 'loop'
    if r['no_speech_prob']>.75 or r['avg_logprob']<-1.15 or r['compression_ratio']>2.6:return 'very weak'
    if not .15<=r['end']-r['start']<=max(10,len(text)*.85):return 'duration'
    return ''

def scan(audio,lo,model,engine,spans,record,counts,pad=1400,quiet=False,denoise=None):
    import numpy as np
    hi=lo+len(audio)//16
    for x,y in spans:
        a,b=max(lo,x-pad),min(hi,y+pad)
        clip=audio[(a-lo)*16:(b-lo)*16]
        if len(clip)<1600:continue
        peak=float(np.max(np.abs(clip)))
        if peak<.002:
            counts['near silence']+=1
            continue
        # Estimate the level over active frames. Limit gain and avoid clipping.
        gain=1.
        if denoise is not None:
            clip=denoise(clip)
            if np.max(np.abs(clip))<.002:
                counts['AI near silence']+=1
                continue
        elif engine=='enhanced':
            clip=wr.enhance(clip)
        elif quiet:
            frames=clip[:len(clip)//320*320].reshape(-1,320)
            rms=np.sqrt(np.mean(frames**2,axis=1))
            level=float(np.percentile(rms,85))
            gain=min(5.,max(1.,.065/max(level,.001)),max(1.,.97/peak))
            if gain>1.01:clip=clip*gain
        record(engine+' window',a,b,dict(gain=round(gain,2),core=[x,y]))
        segments,_=model.transcribe(clip,language='ja',task='transcribe',temperature=0.,
            beam_size=5,condition_on_previous_text=False,word_timestamps=getattr(model,'use_words',True),
            no_speech_threshold=None if quiet else .55,log_prob_threshold=-1.,vad_filter=False)
        for seg in segments:
            words=[w for w in getattr(seg,'words',None) or [] if w.word.strip() and w.end>w.start]
            start,end=(words[0].start,words[-1].end) if words else (seg.start,seg.end)
            u=max(a,a+round(1000*start));v=min(b,a+round(1000*end))
            if v<=u:continue
            outside=not x<=(u+v)/2<y
            if outside:
                record(engine+' outside core',u,v,seg.text)
                # Enhanced padding can supply evidence, never a standalone line.
                if engine!='enhanced' or min(abs(v-x),abs(u-y))>1700:continue
            row=dict(start=u/1000,end=v/1000,text=seg.text.strip(),engine=engine,
                window=a,edge=u-a<=120 or b-v<=120,aligned=bool(words),
                avg_logprob=seg.avg_logprob,compression_ratio=seg.compression_ratio,
                no_speech_prob=seg.no_speech_prob)
            if outside:row['padding']=True
            record(engine+' raw',u,v,row)
            why=excluded(row)
            if why:
                counts['excluded '+why]+=1
                record(engine+' rejected '+why,u,v,row['text'])
            else:yield row

def near(a,b):
    return min(a['end'],b['end'])-max(a['start'],b['start'])>=.12

def rank(r):
    return (ag.confidence(r),r.get('aligned',False))

def combine(left,right,confirm,record,counts):
    from detection import reject
    left=sorted(left,key=lambda r:r['start'])
    right=sorted(right,key=lambda r:r['start'])
    starts=[r['start'] for r in right]
    consumed=set()
    proposals=[]
    def decision(r,why,priority,extra=True,**kwargs):
        counts[why]+=1
        record(why,*pf.interval(r),r['text'])
        proposals.append((priority,dict(r,extra=extra,evidence=why,**kwargs)))
    def single(r,primary=False,conflict=False):
        if primary and not pf.suspect(r) and not conflict:
            decision(r,'primary retained',5,False);return
        check=confirm(r)
        if check and check.get('corroborated'):
            decision(r,'word timing corroborated',5,True,kotoba=True)
        elif check:
            best=max((check,r),key=rank)
            decision(best,'split confirmation' if check.get('split') else 'offset confirmed',4 if ag.similarity(check['text'],r['text'])>=.96 else 3,conflict=conflict,kotoba=True)
        elif not primary and ag.standalone(r) and not reject(r):
            decision(r,'single model for review',3 if r.get('aligned') else 2,conflict=conflict,kotoba=r['engine']=='Kotoba')
        elif primary and not qc.weak(r) and (not r.get('edge') or r.get('aligned')):
            decision(r,'primary for review',2,False,conflict=True)
        else:
            counts['unconfirmed']+=1
            record('review candidate',*pf.interval(r),dict(r,reason='insufficient confirmation'))
            record('unconfirmed',*pf.interval(r),r['text'])
    for r in left:
        primary=r.get('engine')=='primary'
        candidates=[j for j in range(bisect_left(starts,r['start']-24),bisect_left(starts,r['end']))
                    if j not in consumed and near(r,right[j])]
        pairs=[(ag.pair(r,right[j]),j) for j in candidates]
        score,j=max(pairs,default=(0,None))
        if score:
            other=right[j]
            if not reject(r) or not reject(other):
                consumed.add(j)
                best=max((r,other),key=rank)
                # Prefer an aligned reading when the two scores are close.
                if r.get('aligned') and not r['edge'] and ag.confidence(r)+.15>=ag.confidence(other):best=r
                approx=key(r['text'])!=key(other['text'])
                record('agreement evidence',*pf.interval(best),dict(score=round(score,3),left=r['text'],right=other['text']))
                decision(best,'cross-model agreement',6,not primary,kotoba=best is other,approx=approx)
                continue
        if candidates:
            counts['disagreements']+=1
            record('disagreement',*pf.interval(r),dict(primary=r['text'],kotoba=[right[n]['text'] for n in candidates]))
            # A second decode must support an alternative before it can win.
            if primary and not pf.suspect(r):
                decision(r,'primary retained',5,False,conflict=True)
            else:single(r,primary,True)
        else:single(r,primary)
    for j,r in enumerate(right):
        if j not in consumed:single(r)
    result=[];times=[]
    for _,r in sorted(proposals,key=lambda pair:(pair[0],rank(pair[1])),reverse=True):
        a,b=pf.interval(r)
        i=bisect_left(times,a)
        adjacent=result[max(0,i-1):i+1]
        if any(pf.interval(p)[0]<b and pf.interval(p)[1]>a for p in adjacent):
            record('overlap suppressed',a,b,r['text']);counts['overlaps']+=1;continue
        if r['extra'] and any(abs(p['start']-r['start'])<3 and ag.similarity(p['text'],r['text'])>=.96 for p in adjacent):
            counts['duplicates']+=1;continue
        times.insert(i,a);result.insert(i,r)
    return result

def primary(audio,offset,load,settings,record,log):
    from detection import windows,chunks,silent
    hi=offset+len(audio)//16
    counts=Counter()
    main=load('large-v3')
    groups=list(chunks(offset,hi,21000)) if settings['bypass'] else windows(audio,min(100,settings['level']+8),offset,record)
    # Split even a long VAD group so that padding stays within 30 s.
    cores=[pair for a,b in groups for pair in chunks(a,b,21000)]
    first=list(scan(audio,offset,main,'primary',cores,record,counts))
    first.sort(key=lambda r:r['start'])
    log(f'Maximum | {len(first)} primary candidates')
    gaps=[]
    if settings['recover']:
        for a,b in silent(map(pf.interval,first),offset,hi):
            if b-a>=min(settings['gap'],5)*1000:gaps.extend(wr.grid(a,b,9000))
    log(f'Quiet speech | {len(gaps)} overlapping windows')
    extra=list(scan(audio,offset,main,'quiet',gaps,record,counts,1600,True))
    for r in extra:r['extra']=True
    left=sorted(first+extra,key=lambda r:r['start'])
    del main
    return left,dict(counts)

def confirmation(r,checks,record):
    from detection import reject
    matches=[(ag.pair(r,c,True),c) for c in checks if not reject(c) or not reject(r)]
    score,best=max(matches,key=lambda x:x[0],default=(0,None))
    if score:
        record('offset evidence',*pf.interval(r),dict(score=round(score,3),original=r['text'],check=best['text'],edge=best['edge']))
        return best
    parts=wr.split_support(r,checks)
    if parts:
        record('split evidence',*pf.interval(r),dict(original=r['text'],parts=[q['text'] for q in parts]))
        return dict(r,split=True)
    return None

def secondary(audio,offset,load,settings,record,log,left,counts):
    hi=offset+len(audio)//16
    work=pf.plan(left,offset,hi,settings.get('adaptive',False),settings['recover'],settings['gap'])
    if not settings.get('adaptive'):work=list(wr.grid(offset,hi,18000))
    if settings.get('adaptive'):
        # Target uncertain and audio-window-boundary readings as well.
        needs=[pf.interval(r) for r in left if r['edge'] or not r['aligned']]
        work+= [(max(offset,a-900),min(hi,b+900)) for a,b in needs if not any(u<=a and b<=v for u,v in work)]
    log(f'Kotoba | {len(work)} overlapping windows')
    kotoba=load(pf.KOTOBA)
    right=list(scan(audio,offset,kotoba,'Kotoba',work,record,counts,2200,True))
    cache={}
    def confirm(r):
        from detection import reject
        a,b=pf.interval(r)
        # Shift the window without shifting the movie clock.
        x=max(offset,a-2750);y=min(hi,b+1950)
        if abs(x-r['window'])<450 and r['engine'] not in ('enhanced','AI'):
            x=max(offset,a-950);y=min(hi,b+3150)
        if abs(x-r['window'])<450 and r['engine']=='Kotoba':return None
        if (x,y) not in cache:
            counts['offset checks']+=1
            cache[x,y]=list(scan(audio,offset,kotoba,'offset',[(x,y)],record,counts,0,True))
        if r['engine'] in ('enhanced','AI'):
            return wr.support(r,cache[x,y])
        if settings.get('timing_support'):
            from evidence import corroborated
            if corroborated(r,right,cache[x,y]):
                return dict(r,corroborated=True)
        return confirmation(r,cache[x,y],record)
    result=combine(left,right,confirm,record,counts)
    enabled=settings['recover'] and settings.get('whisper',True)
    counts['enhanced enabled']=int(enabled)
    if enabled:
        from detection import silent
        spans=[(a,b) for a,b in silent(map(pf.interval,result),offset,hi) if b-a>=settings['gap']*1000]
        windows=[pair for a,b in spans for pair in wr.grid(a,b,12000) if pair[1]-pair[0]>=500]
        counts['enhanced windows']=len(windows)
        log(f'Enhanced whisper recovery | {len(windows)} windows')
        enhanced=scan(audio,offset,kotoba,'enhanced',windows,record,counts,1700,True)
        offset_rows=[r for batch in cache.values() for r in batch]
        wr.recover(result,left,right+offset_rows,spans,enhanced,confirm,record,counts)
    else:
        log('Enhanced audio recovery | disabled')
    if settings.get('ai') and settings['recover'] and settings.get('profile')==pf.ULTIMATE:
        from isolation import Denoise
        from detection import silent
        import time
        t=time.monotonic()
        denoise=Denoise()
        spans=[(a,b) for a,b in silent(map(pf.interval,result),offset,hi) if b-a>=settings['gap']*1000]
        windows=[w for a,b in spans for w in wr.grid(a,b,10000) if w[1]-w[0]>=500]
        counts['AI windows']=len(windows)
        log(f'GTCRN | {len(windows)} gap windows | original audio confirmation required')
        def filtered():
            for i,span in enumerate(windows,1):
                if i%25==0:log(f'GTCRN | {i}/{len(windows)} windows')
                yield from scan(audio,offset,kotoba,'AI',[span],record,counts,2000,True,denoise)
        original=right+[q for batch in cache.values() for q in batch]
        wr.recover(result,left,original,spans,filtered(),confirm,record,counts,'AI')
        counts['AI seconds']=round(time.monotonic()-t,1)
        log(f"GTCRN | {counts['AI confirmation']} additional cues | {counts['AI seconds']}s")
    counts['final split confirmations']=sum(r['evidence']=='split confirmation' for r in result)
    counts['final cues']=len(result)
    counts['final single for review']=sum(r['evidence']=='single model for review' for r in result)
    counts['final reading matches']=sum(bool(r.get('approx')) for r in result)
    counts['word timed']=sum(r.get('aligned',False) for r in result)
    counts['near edge']=sum(r.get('edge',False) for r in result)
    counts['final agreements']=sum(r['evidence']=='cross-model agreement' for r in result)
    counts['final offset confirmed']=sum(r['evidence']=='offset confirmed' for r in result)
    record('Maximum summary',offset,hi,dict(counts))
    log('Maximum speech decisions | '+str(dict(counts)))
    return result
