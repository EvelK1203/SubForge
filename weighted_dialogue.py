"""Additional agreement checks shared by live Ultimate recovery and offline replay."""
import re
from statistics import median
from difflib import SequenceMatcher
from agreement import reading
from profiles import interval
from maximum import key
import speech_consensus as sc

DETAIL={'detail original','detail focus','detail verification','detail confirm'}
GUARD=re.compile(r'ない|ません|なかった|ぬ$|ず$|[0-9一二三四五六七八九十百千万]+|私|俺|僕|君|あなた|[?？]')
NOISE=re.compile(r'ありがとうございました|お疲れ|ご覧|おやすみ|次回|チャンネル|[♪♫]|字幕|作詞|作曲')

def match(t,u):
    a,b=key(t),key(u)
    if GUARD.findall(t)!=GUARD.findall(u):return ''
    if a==b:return 'exact'
    if min(len(a),len(b))<3:return ''
    if reading(a)==reading(b):return 'sound'
    if min(len(a),len(b))>=4 and a.endswith(('もた','やん','やで','やね','ねん')) and b==a[:-1]:return 'ending'
    if len(a)>=4 and re.sub('^(?:うわ[ぁー]*|ねえ|ああ|あ)','',b)==a:return 'interjection'
    if a and b.startswith(a) and len(a)>=5:return 'prefix'
    if min(len(a),len(b))>=9 and sc.similar(a,b) and SequenceMatcher(None,reading(a),reading(b)).ratio()>=.89:return 'close'
    return ''

def usable(x):
    if x.get('boundary') or x.get('lp') is None or x['ns']>.74 or x['lp']<-.92:return False
    if x.get('reason','') not in ('','low confidence'):return False
    if NOISE.search(x['text']):return False
    issue=sc.valid(dict(x,key=key(x['text']),ns=min(x['ns'],.52)))
    return not issue or (issue=='duration' and not x['aligned'] and 5500<x['b']-x['a']<=8000 and len(key(x['text']))>=9 and x['ns']<.12 and x['lp']>-.45)

def evaluate(x,pool,voice):
    a,b=x['a'],x['b']
    k=key(x['text'])
    if (not usable(x) or not x['aligned'] or len(k)<4 or
        x['lp']<-.7 or x['ns']>.5 or re.fullmatch('[ァ-ヿー]+',x['text'])):return None
    votes={}
    for y in pool:
        if y['method']==x['method'] or not sc.near(x,y) or not usable(y):continue
        relation=match(x['text'],y['text'])
        if not relation:continue
        # Longer lines can have more lead-in. Short trailing fragments need two
        # corroborating starts before they can move the start of the subtitle.
        min_extra=900 if relation=='interjection' and y['a']<a else 0
        margin=max(400,min(850,round((b-a)*.24)))
        tight=abs(y['a']-a)<=max(margin,min_extra) and abs(y['b']-b)<=margin
        suffix=(relation=='exact' and y['aligned'] and a<y['a']<b-500 and abs(y['b']-b)<=200)
        if not (tight or suffix or (relation=='prefix' and abs(y['a']-a)<300)
                or (relation=='exact' and abs(y['a']-a)<=margin and not y['aligned'])):continue
        reliable=y['lp']>=-.63 and y['ns']<=.38
        points={'exact':3,'sound':2,'ending':1,'close':1,'prefix':1,'interjection':1}[relation]
        if not reliable:points=min(1,points)
        m=y['method']
        if m not in votes or votes[m][0]<points:votes[m]=(points,relation,y,reliable)
    vad=sc.overlap(a,b,voice)
    good=x['lp']>=-.56 and x['ns']<=.32
    score=(3 if good else 2 if x['ns']<=.18 else 1)+int(vad)+sum(p for p,_,_,_ in votes.values())
    strong=[v for v in votes.values() if v[1]=='exact' and v[3]]
    starts=[v[2]['a'] for v in strong if v[2]['aligned']]
    focus=votes.get('detail focus')
    confirmed='detail confirm' in votes and votes['detail confirm'][1]=='exact' and votes['detail confirm'][3]
    # Never use phonetic equivalence alone to choose between different meanings.
    supported=strong and (focus or confirmed or len(strong)>=2)
    allow=bool(supported and score>=8 and (vad or confirmed) and (good or len(votes)>=2)
               and (len(k)>=5 or len(strong)>=2 or confirmed))
    if x.get('reason'):allow=bool(confirmed and strong and vad and score>=9)
    if allow and len(starts)>=2 and min(starts)>a+450 and max(starts)-min(starts)<=400:
        a=round(median(starts))
    return dict(score=score,voice=vad,methods={m:v[1] for m,v in votes.items()},
                start=a,end=b,decision='accept' if allow else 'verify' if votes and score>=4 else 'hold')

def extend(rows,pool,voice,lo,hi,record,log,verify=None):
    out=list(rows);voice=sc.merge(voice)
    pool=[x for x in pool if lo<=x['a']<x['b']<=hi]
    candidates=[x for x in pool if x['method']=='detail original' and lo<=x['a']<x['b']<=hi]
    checks=0
    for x in candidates:
        a,b=x['a'],x['b']
        if any((a<d and b>c) or (abs(a-c)<20000 and key(x['text'])==key(r['text']))
               for r in out for c,d in [interval(r)]):continue
        v=evaluate(x,pool,voice)
        if not v:continue
        if v['decision']=='verify' and verify and checks<16:
            checks+=1
            try:v=evaluate(x,pool+verify(a,b),voice)
            except (ValueError,RuntimeError,OSError) as exc:
                log('Additional confirmation unavailable | '+str(exc))
        record('weighted decision',a,b,dict(v,text=x['text']))
        if v['decision']!='accept':continue
        out.append(dict(start=v['start']/1000,end=b/1000,text=x['text'],extra=True,aligned=True,
                        evidence='weighted dialogue',engine=x['method'],avg_logprob=x['lp'],
                        no_speech_prob=x['ns'],compression_ratio=x['cr']))
    log(f'Weighted dialogue | {len(out)-len(rows)} added | {checks} extra checks')
    return sorted(out,key=interval)
