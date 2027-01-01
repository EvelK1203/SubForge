"""Ultimate-only checks. Keep original Japanese text and timestamps."""
import re
def bounds(rows,i):
    left=right=i-1
    while left>0 and i-1-left<10 and rows[left][0]-rows[left-1][1]<=6500:left-=1
    while right+1<len(rows) and right-i+1<10 and rows[right+1][0]-rows[right][1]<=6500:right+=1
    return left+1,right+1
def groups(rows,groups):
    for group in groups:
        part=[]
        for i in group:
            if part and (i>bounds(rows,part[-1])[1] or len(part)>=6):
                yield part
                part=[]
            part.append(i)
        if part:yield part
def rhetorical(ja):
    # Only soften sentence-final tags with positive cues. Standalone denials
    # and internal negatives still need a polarity check.
    return bool(re.search(r'(?:言ってる|そう|どうでもいい|一番|[0-9０-９一二三四五六七八九十]+人|だろう|いい|ある|できる|てる)(?:なん|ん)?じゃない(?:ですか|か|の|よね)?[？！!?。]*$',ja))
def polarity(ja,en):
    if re.search('知らない人',ja) and re.search(r'(?i)\bstrangers?\b',en):
        ja=ja.replace('知らない人','人')
    if rhetorical(ja):ja=re.sub(r'じゃない(?:ですか|か|の|よね)?[？！!?。]*$','',ja)
    ja=re.sub('すいません|すみません|済みません','',ja)
    return bool(re.search('聞いてない|していない|じゃない|いません|ませんでした|できない|知らない|わからない|分からない',ja) and
                not re.search(r"(?i)\b(no|not|never|nothing|nobody|none|without|neither|cannot|hardly|unaware|impossible)\b|n['’]t\b",en))
def polish(t):
    t=' '.join(t.split())
    if t.startswith('[') or not t:return t
    t=re.sub(r'\s+([,.!?])',r'\1',t)
    if t[0].islower() and not (len(t)>1 and t[1].isupper()):t=t[0].upper()+t[1:]
    if t[-1].isalnum() and not re.search(r'(?i)\b(and|but|if|or|because|so|when|that|then|the|a|to|of)$',t):t+='.'
    return t
def priority(reasons):
    if any(x in reasons for x in ('name placeholder','untranslated Japanese','unsupported quantity','unusual quantity','unresolved translation','possible false caption','possible missing negative','repeated sentence','check locked name')):return 'high'
    if any(x in reasons for x in ('speech consensus','contradicted speaker roles','incomplete sentence','ambiguous speech','confirmed overlapping turns','dialogue recovery','weighted dialogue','repeated adjacent clause','broken sentence link','suspect word boundary','mixed reading','damaged source','word timing corroborated','whisper recovery','verified audio retry','quiet gap recovery','possible chant','wide line','short page','check scene term','audio alternative used','unusual phrase','weak conflicting speech','focused review incomplete','possible speaker change','dual review incomplete','uncertain','check recognition','fast','long','check transcript','possible phonetic Japanese','AI confirmation','single model for review')):return 'review'
    return 'info'

def required(ja,names):
    # A full-name match takes precedence over an alias within that match.
    work=ja
    matches={}
    for key in sorted(names,key=len,reverse=True):
        if key in work:
            matches[key]=names[key]
            work=work.replace(key,' ')
    return matches

def missing(ja,en,names):
    return [name for name in required(ja,names).values() if not re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',en)]

def turns(ja):
    return bool(re.search(r'[?？]\s*(はい|ええ|うん|いいえ|そう|いや|違|大丈夫)|[」』]\s*[「『]|(?:ですか|ですよね|ますか|じゃない).{0,30}(?:\s+(?:はい|いいえ|いや|そう|違|大丈夫)|普通の.{1,12}です[。！]?$)',ja))

def dialogue(t):
    parts=[x.strip().lstrip('- ').strip() for x in t.split('|')]
    if len(parts)==2 and all(0<len(polish(x))<=40 for x in parts):
        return ['- '+polish(x) for x in parts]
    return []
