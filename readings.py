"""Ultimate translation evidence. Never edit the transcript or its speech cache."""
import re,unicodedata,difflib
from decimal import Decimal
import editorial as ed

def compact(t):
    return re.sub(r'[\W_]','',unicodedata.normalize('NFKC',t))

def numbers(t):
    t=unicodedata.normalize('NFKC',t)
    t=re.sub(r'(?<=\d),(?=\d{3}(?:\D|$))','',t)
    return {Decimal(n)*{'':1,'千':1000,'万':10000,'億':100000000,'兆':1000000000000}[u]
            for n,u in re.findall(r'(\d+(?:\.\d+)?)\s*([千万億兆]?)',t)}

def segments(t):
    # Only split an explicit exchange or a question with a recognizable response.
    if not ed.turns(t):return []
    m=re.search(r'(?<=[?？])\s*(?=はい|ええ|うん|いいえ|そう|いや|違|大丈夫)|(?<=[」』])\s*(?=[「『])|\s+(?=はい|いいえ|いや|そう|違|大丈夫)|(?=普通の.{1,12}です[。！]?$)',t)
    if not m or not m.start():return []
    return [t[:m.start()].strip(),t[m.end():].strip()]

def ending(text):
    return re.sub('でしょう$', 'でしょ',compact(text))

def clipped(reads):
    """Only a clipped start and optional elongated question ending may differ."""
    if len(reads)!=2:return ''
    long,short=sorted(reads,key=lambda x:len(ending(x)),reverse=True)
    full,tail=ending(long),ending(short)
    gap=len(full)-len(tail)
    if not (1<=gap<=3 and len(tail)>=8 and len(tail)>=.75*len(full) and full.endswith(tail)):return ''
    if re.search(r'ない|なく|ません|[0-9一二三四五六七八九十百千万億]|[私僕俺君彼誰]',full[:gap]):return ''
    if segments(long) or segments(short) or numbers(long)!=numbers(short):return ''
    return long

def verified(reads,third):
    long=clipped(reads)
    return long if long and ending(long)==ending(third) else ''

def select(t,info,locks):
    reads=info.get('audio_windows',[])
    if len(reads)!=2:return t,'insufficient readings'
    a,b=map(compact,reads)
    original=compact(t)
    if not a or not b:return t,'empty reading'
    if original==a==b:return t,'confirmed'
    # Never splice partial readings together. A near match needs agreement
    # on the beginning and end of a mixed-speaker caption.
    cand=max(reads,key=lambda x:len(compact(x)))
    new=compact(cand)
    confirmed=verified(reads,info.get('third_reading',''))
    if confirmed:
        import safeguards,quality
        if safeguards.source_risk(confirmed) or quality.stock(confirmed):return t,'third reading suspect'
        cand=confirmed
        new=compact(cand)
    if a!=b and not confirmed:
        if not (segments(t) and segments(cand) and a[:3]==b[:3] and a[-8:]==b[-8:] and
                difflib.SequenceMatcher(None,a,b).ratio()>=.78 and
                difflib.SequenceMatcher(None,original,new).ratio()>=.82):
            return t,'windows disagree'
    if len(new)<6 or not .68<=len(new)/max(1,len(original))<=1.38:return t,'coverage'
    match=difflib.SequenceMatcher(None,original,new)
    if match.ratio()<.56 or match.find_longest_match().size<6:return t,'weak alignment'
    if any(k not in cand for k in ed.required(t,locks)):return t,'protected name'
    if segments(t) and not segments(cand):return t,'lost speaker'
    if re.search('ない|ません|なく',t) and not re.search('ない|ません|なく',cand):return t,'lost negative'
    if re.search('[?？]',t) and not re.search('[?？]|ですか|ますか|ですよね',cand):return t,'lost question'
    if numbers(t)!=numbers(cand):
        if (a!=b or 'unusual quantity' not in info.get('checks',[]) or not info.get('conflict')
            or numbers(cand) or len(numbers(t))!=1 or max(numbers(t))<1000
            or re.search('[一二三四五六七八九十百千万億兆]+[個本枚匹台人点冊杯足着箱]',cand)):
            return t,'protected number'
        return cand,'disputed quantity removed from translation input'
    if confirmed:
        if not (info.get('conflict') or info.get('source_warning') or (info.get('checks') and 'suspect word boundary' in info['checks'])):
            return t,'insufficient evidence'
        if match.ratio()<.63:return t,'weak alignment'
        negative='ない|ません|なく|なかった|じゃねえ'
        if bool(re.search(negative,t))!=bool(re.search(negative,cand)):return t,'changed negative'
        if bool(re.search('[?？]|ですか|ますか',t))!=bool(re.search('[?？]|ですか|ますか',cand)):return t,'changed question'
        return cand,'third window confirmed clipped start'
    if not info.get('conflict') or (a==b and match.ratio()<.78):return t,'insufficient evidence'
    return cand,'aligned audio alternative'

def terms(rows,i):
    a,_,t=rows[i-1]
    hints={}
    if 'マジックミラー' in t:hints['マジックミラー']='one-way mirror or one-way glass'
    if '鬼' in t and '鬼ごっこ' not in t and not re.search('鬼神|鬼滅|鬼嫁|鬼畜|鬼門|鬼才|鬼役以外',t):
        gap=60000 if re.search('逃げ|捕ま|追いかけ',t) else 30000
        for step in (-1,1):
            j=i-1
            while 0<=j+step<len(rows):
                k=j+step
                if abs(rows[k][0]-a)>300000 or rows[max(k,j)][0]-rows[min(k,j)][1]>gap:break
                if '鬼ごっこ' in rows[k][2]:
                    hints['鬼']='the chaser in a game of tag. Use chaser consistently'
                    break
                j=k
    return hints

def mismatch(hints,en):
    if '鬼' in hints and re.search(r"(?i)\b(ghosts?|demons?|ogres?|oni|devils?|monsters?)\b",en):return 'tag role'
    if 'マジックミラー' in hints and re.search(r'(?i)magic(?:al)? mirror',en):return 'one-way mirror'
    return ''

def prepare(rows,meta,locks,log):
    out=[]
    for i,(a,b,t) in enumerate(rows,1):
        info=dict(meta.get(a,{}))
        ja=t
        if 'audio_windows' in info:
            ja,reason=select(t,info,locks)
            info['reading_decision']=reason
            log(f'Reading {i} | {reason}')
            if ja!=t:info.update(original_ja=t,translation_ja=ja)
        hints=terms(rows,i)
        if hints:info['scene_terms']=hints
        turns=segments(ja)
        if turns:info['speaker_parts']=turns
        if info:meta[a]=info
        out.append((a,b,ja))
    return out
