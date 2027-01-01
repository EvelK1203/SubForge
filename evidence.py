"""Conservative corroboration for delayed starts in gap recognition."""
import re
import maximum
from profiles import interval


def plausible(row,review_only=False):
    key=maximum.key(row['text'])
    return (not maximum.excluded(row) and 2<=len(key)<=42 and len(set(key))>=2
            and not re.search(r'(.{1,6})\1{2,}|^([あいうえおぁぃぅぇぉーんっはふ]+|ありがとう|お疲れ様でした|ごちそうさまでした)$',key)
            and row['compression_ratio']<=2 and row['avg_logprob']>=(-.92 if review_only and row.get('aligned') and not row.get('edge') else -.75))


def corroborated(anchor,others,offsets):
    if (anchor.get('engine') not in ('quiet','primary') or not anchor.get('aligned')
            or anchor.get('edge') or not plausible(anchor)
            or anchor['no_speech_prob']>.46 or anchor['avg_logprob']<-.65):
        return False
    a,b=interval(anchor)
    key=maximum.key(anchor['text'])
    if not 400<=b-a<=min(4500,950*len(key)):return False
    def match(r):
        c,d=interval(r)
        return (maximum.key(r['text'])==key and plausible(r)
                and r['avg_logprob']>=-.65 and r['no_speech_prob']<=.25
                and d-c<=9000 and abs(d-b)<=400 and min(b,d)-max(c,a)>=.75*(b-a))
    return any(abs(k['window']-o['window'])>=650
               for k in others if k['engine']=='Kotoba' and match(k)
               for o in offsets if o['engine']=='offset' and match(o))


def review(candidates,accepted):
    """Never change an accepted track. Avoid overlapping or looping review text."""
    keep=[]
    busy=list(map(interval,accepted))
    for r in sorted(candidates,key=lambda x:(not x.get('aligned'),-x['avg_logprob'])):
        a,b=interval(r)
        if not plausible(r,True) or r['no_speech_prob']>.5 or b-a<350 or b-a>5000:continue
        if any(l<b and h>a for l,h in busy):continue
        if any(maximum.key(x['text'])==maximum.key(r['text']) and abs(x['start']-r['start'])<30 for x in keep):continue
        keep.append(r)
        busy.append((a,b))
    return sorted(keep,key=lambda x:x['start'])
