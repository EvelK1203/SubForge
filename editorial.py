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
def polarity(ja,en):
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
    if any(x in reasons for x in ('unresolved translation','possible false caption','possible missing negative','repeated sentence')):return 'high'
    if any(x in reasons for x in ('uncertain','check recognition','fast','long','check transcript','possible phonetic Japanese','AI confirmation','single model for review')):return 'review'
    return 'info'
