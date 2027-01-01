"""Conservative final pass for Ultimate. Times in ms except recognizer rows."""
from collections import Counter
import re
import numpy as np
from profiles import interval
from quiet_scan import norm
from detection import reject, silent
from quality import stock
from whisper_recovery import enhance


def windows(rows, offset, end, minimum):
    for start, stop in silent(map(interval, rows), offset, end):
        if stop-start < minimum*1000:
            continue
        # Equal-sized cores avoid dropping the end of a gap.
        count = (stop-start+7999)//8000
        for i in range(count):
            yield (start, stop, start+(stop-start)*i//count,
                   start+(stop-start)*(i+1)//count)


def compress(x):
    # Smooth level changes and soft-limit loud transients.
    points = np.arange(0,len(x),800)
    rms = np.array([np.sqrt(np.mean(x[max(0,i-1600):i+1600]**2)) for i in points])
    gain = np.interp(np.arange(len(x)),points,np.clip(.085/(rms+.001),.5,18))
    return np.tanh(x*gain).astype('float32')


def recognize(model, clip, start, mode, record, short):
    segments,_ = model.transcribe(clip, language='ja', task='transcribe',
        beam_size=5, temperature=0., word_timestamps=True, vad_filter=False,
        condition_on_previous_text=False, no_speech_threshold=.82)
    for seg in segments:
        words=seg.words or []
        if not words:
            record('whisper rejected',start,start+len(clip)//16,dict(mode=mode,reason='no word timing',text=seg.text))
            continue
        prob=float(np.mean([w.probability for w in words]))
        if prob < .55:
            record('whisper rejected',start,start+len(clip)//16,dict(mode=mode,reason='weak words',text=seg.text))
            continue
        t=seg.text.strip()
        key=norm(t)
        row=dict(text=t,start=start/1000+words[0].start,end=start/1000+words[-1].end,
                 no_speech_prob=seg.no_speech_prob,avg_logprob=seg.avg_logprob,
                 compression_ratio=seg.compression_ratio,mode=mode)
        brief=len(key)<4
        reason=reject(row)
        if not reason and (stock(t) or re.search(r'(.{1,6})\1{2,}',key)):reason='stock or repeated'
        if not reason and brief and not (short and len(set(key))>=2 and prob>=.78
                and seg.no_speech_prob<=.18 and seg.avg_logprob>=-.48 and re.search('[一-鿿]|[か-ぢつ-みむ-わ]',key)):
            reason='short expression without strong evidence'
        if not reason and not brief and len(set(key))<3:reason='repetitive'
        if reason:
            record('whisper rejected',*interval(row),dict(row,reason=reason))
            continue
        record('whisper candidate',*interval(row),row)
        yield row


def agrees(x,y):
    a,b=interval(x)
    c,d=interval(y)
    return (norm(x['text'])==norm(y['text']) and min(b,d)-max(a,c)>=
            max(400,.60*max(b-a,d-c)))


def scan(rows,audio,offset,minimum,model,record,log,denoise=enhance,short=False):
    todo=list(windows(rows,offset,offset+len(audio)//16,minimum))
    possible=[]
    counts=Counter(windows=len(todo))
    for i,(lo,hi,a,b) in enumerate(todo,1):
        if i==1 or i%10==0:
            log(f'Whisper recovery | {i}/{len(todo)}')
        core=audio[(a-offset)*16:(b-offset)*16]
        if not len(core) or np.max(np.abs(core))<.001 or np.mean(core**2)<1e-8:
            counts['silence']+=1
            continue
        passes=[]
        for name,pad,process in [('original',450,None),('compressed',950,compress),
                                 ('denoised',1450,denoise)]:
            start,stop=max(lo,a-pad),min(hi,b+pad)
            clip=audio[(start-offset)*16:(stop-offset)*16]
            passes.append(list(recognize(model,process(clip) if process else clip,start,name,record,short)))
        raw,boost,filtered=passes
        # When both enhancements agree, the first raw window may have
        # clipped the onset. Check one fresh raw window with different padding.
        if short and any(agrees(x,y) and not any(agrees(x,z) for z in raw)
                         for x in boost for y in filtered):
            alt=(max(lo,a-1800),min(hi,b+1800))
            if alt!=(max(lo,a-450),min(hi,b+450)):
                start,stop=alt
                clip=audio[(start-offset)*16:(stop-offset)*16]
                counts['raw retries']+=1
                raw.extend(recognize(model,clip,start,'original retry',record,short))
        for x in raw:
            if not any(agrees(x,y) for y in boost+filtered):
                record('whisper unsupported',*interval(x),dict(x,reason='original only'))
        for x in boost+filtered:
            l,r=interval(x)
            if not lo<=l<r<=hi or not a<=(l+r)/2<b:
                record('whisper rejected',l,r,dict(x,reason='outside core'))
                continue
            if any(agrees(x,y) for y in raw):
                possible.append(x)
            elif x in boost and any(agrees(x,y) for y in filtered):
                counts['review only']+=1
                record('whisper review only',l,r,dict(x,reason='processed agreement only'))
            else:
                counts['unconfirmed']+=1
                record('whisper unsupported',l,r,dict(x,reason='no original match'))
    # A matching boosted and filtered hypothesis counts only once.
    chosen=[]
    for x in sorted(possible,key=lambda q:-q['avg_logprob']):
        l,r=interval(x)
        if not any(l<y and r>z for z,y in map(interval,chosen)):
            chosen.append(x)
        else:
            record('whisper rejected',l,r,dict(x,reason='duplicate timing'))
    freq=Counter(norm(x['text']) for x in chosen)
    result=list(rows)
    for x in sorted(chosen,key=lambda q:q['start']):
        l,r=interval(x)
        if freq[norm(x['text'])]>2 or any(norm(x['text'])==norm(y['text']) and
            min(abs(l-interval(y)[1]),abs(r-interval(y)[0]))<2500 for y in result):
            counts['repeat']+=1
            record('whisper repeat rejected',l,r,x)
            continue
        x.update(extra=True,aligned=True,evidence='whisper original + '+x['mode'])
        result.append(x)
        record('whisper accepted',l,r,x)
    counts['added']=len(result)-len(rows)
    record('whisper summary',offset,offset+len(audio)//16,dict(counts))
    log('Whisper recovery | '+str(dict(counts)))
    return sorted(result,key=lambda q:q['start'])


def recheck_unconfirmed(rows,candidates,audio,offset,model,record,log):
    """Require two new, timed, raw readings of a review-only candidate."""
    import evidence
    from maximum import key
    todo=evidence.review(candidates,rows)
    out=list(rows)
    summary=Counter(eligible=len(todo),added=0)
    for index,x in enumerate(todo,1):
        if index==1 or index%10==0:log(f'Unconfirmed audio | {index}/{len(todo)}')
        a,b=interval(x)
        if len(key(x['text']))<3 or stock(x['text']):
            summary['short or stock']+=1
            continue
        spans={(max(offset,a-pad),min(offset+len(audio)//16,b+pad)) for pad in (320,1240)}
        if len(spans)!=2:continue
        confirmed=[]
        for start,end in sorted(spans):
            clip=audio[(start-offset)*16:(end-offset)*16]
            if not len(clip) or np.max(np.abs(clip))<.001:break
            matches=[r for r in recognize(model,clip,start,'unconfirmed retry',record,True)
                     if r['avg_logprob']>=-.52 and r['no_speech_prob']<=.20 and agrees(x,r)]
            if len(matches)!=1:break
            confirmed.append(matches[0])
        if len(confirmed)!=2 or not agrees(*confirmed):
            summary['unconfirmed']+=1
            continue
        row=max(confirmed,key=lambda r:r['avg_logprob'])
        lo,hi=interval(row)
        if any((l<hi and h>lo) or (key(y['text'])==key(row['text']) and abs(lo-l)<30000)
               for y in out for l,h in [interval(y)]):
            summary['overlap or repeat']+=1
            continue
        row.update(extra=True,aligned=True,evidence='whisper original double retry')
        record('unconfirmed recovered',lo,hi,row)
        out.append(row)
        summary['added']+=1
    record('unconfirmed summary',offset,offset+len(audio)//16,dict(summary))
    log('Unconfirmed audio summary | '+str(dict(summary)))
    return sorted(out,key=lambda x:x['start'])
