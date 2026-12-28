"""Compare readings for evidence only. Preserve original text and timestamps."""
import re,sys,unicodedata
from pathlib import Path
from functools import lru_cache
from difflib import SequenceMatcher

@lru_cache(maxsize=1)
def tokenizer():
    sys.path.insert(0,str(Path(__file__).resolve().parent/'vendor'))
    from janome.tokenizer import Tokenizer
    return Tokenizer()

def kana(t):
    return ''.join(chr(ord(c)-96) if 'ァ'<=c<='ヶ' else c.lower() for c in t if c.isalnum())

@lru_cache(maxsize=16384)
def reading(t):
    t=unicodedata.normalize('NFKC',t)
    if re.search('[一-鿿々]',t):
        t=''.join(w.surface if w.reading=='*' else w.reading for w in tokenizer().tokenize(t))
    return kana(t)

def base(t):
    for n in range(3,len(t)//2+1):
        if len(t)%n==0 and t[:n]*(len(t)//n)==t:return t[:n]
    return t

def similarity(t,u):
    # A conflicting kanji spelling can represent a different word even
    # when the spoken form is identical. Kana-only alternatives remain valid.
    kanji=lambda s:set(re.findall('[一-鿿]',s))
    x,y=kanji(t),kanji(u)
    if (x-y and y-x) or re.findall('[0-9]+',t)!=re.findall('[0-9]+',u):return 0
    a,b=reading(t),reading(u)
    if not a or not b:return 0
    if a==b:return 1
    a,b=base(a),base(b)
    if a==b:return .96
    if min(len(a),len(b))<6:return 0
    # Protect negation, requests and questions against near matches.
    for pat in ('ない|ません|ぬ$|なく|なかった|ずに','ください|なさい','か$'):
        if bool(re.search(pat,a))!=bool(re.search(pat,b)):return 0
    score=SequenceMatcher(None,a,b,autojunk=False).ratio()
    return score if score>=.87 else 0

def confidence(r):
    # Ranking heuristic, not a calibrated probability.
    return (1 + .56*r['avg_logprob'] - .48*r['no_speech_prob']
            -.16*max(0,r['compression_ratio']-1.45)
            +.09*bool(r.get('aligned'))-.18*bool(r.get('edge')))

def pair(a,b,offset=False):
    span=min(a['end'],b['end'])-max(a['start'],b['start'])
    if span<.2:return 0
    match=similarity(a['text'],b['text'])
    if not match:return 0
    fraction=span/max(.15,min(a['end']-a['start'],b['end']-b['start']))
    if fraction<.22 or (match<.96 and fraction<.5):return 0
    if a.get('edge') and b.get('edge'):return 0
    if offset and abs(a['window']-b['window'])<450:return 0
    if (a.get('edge') or b.get('edge')) and (len(base(reading(a['text'])))<4 or match<.96):return 0
    score=.43*match+.40*(confidence(a)+confidence(b))/2+.17*fraction
    if match<.96 and min(confidence(a),confidence(b))<.48:return 0
    return score if score>=(.755 if offset else .685) else 0

def standalone(r):
    if r.get('edge') or r['no_speech_prob']>.22:return False
    if r['avg_logprob']<-.59 or confidence(r)<.67:return False
    text=base(reading(r['text']))
    if len(text)<4 or re.fullmatch('ごめん.*|すみません|ありがとう.*|お疲れ.*|おつかれ.*|ちょっと|まって',text):return False
    if not r.get('aligned') and (len(text)<6 or confidence(r)<.73):return False
    return .28<=r['end']-r['start']<=max(3,len(text)*.58)
