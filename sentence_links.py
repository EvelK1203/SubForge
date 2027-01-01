"""Conservative relationships between adjacent captions. IDs are one-based."""
import re
from difflib import SequenceMatcher

GUIDE=""" A sentence can span two linked captions. Read linked Japanese together and distribute the English once across their original IDs. Keep the first fragment open and the continuation grammatical. Do not repeat the subject, action or challenge in the second fragment. Preserve separate speakers and actual repeated speech. Linked English is context only. When reviewing one fragment, read the result with the linked English and reject changes which restate a neighbouring clause."""

def linked(rows,left):
    if left<1 or left>=len(rows):return False
    a,b,first=rows[left-1]
    c,d,second=rows[left]
    first,second=first.strip(),second.strip()
    if not first or not second or first==second or not -150<=c-b<=1200:return False
    if re.search(r'[!！?？。|「」]',first) or re.search(r'^[「『]|[|]',second):return False
    if re.match(r'^(?:はい|いいえ|いや|うん|えっ|そうです)',second):return False
    return bool(re.search(r'(?:[、,]|には|では|からは|なら|たら|けれど|けど|なのに|だから|のに|ために|ながら|という|ことを|ここで|そこで|を|が|は|のため)$',first))

def links(rows,i,done=None):
    result={}
    for left,j,name in ((i-1,i-1,'previous'),(i,i+1,'next')):
        if not linked(rows,left):continue
        entry=dict(ja=rows[j-1][2][:160])
        if done:
            en=done.get(str(j),{}).get('en','')
            if en and '[unclear]' not in en.lower():entry['en']=en[:180]
        result[name]=entry
    return result

def words(text):
    # Compare the content of clauses even after a change in register.
    aliases={'guts':'courage','nerve':'courage','bravery':'courage','brave':'courage',
             'dare':'courage','telling':'tell','told':'tell','taking':'take','took':'take',
             'wants':'want','wanted':'want','got':'get'}
    tokens=re.findall("[a-z]+",text.lower().replace('’',"'"))
    return [aliases.get(x,x) for x in tokens if x not in ('a','an','the','even','really','just','so','to','do','t','have')]

def repeated(left,right):
    a,b=words(left),words(right)
    if not a or not b:return False
    shared=SequenceMatcher(None,a,b,autojunk=False).find_longest_match()
    if shared.size>=3:return True
    if shared.size>=2 and ('courage' in a[shared.a:shared.a+shared.size] or
                           min(len(a),len(b))==shared.size):return True
    return False

def continuation(first,second):
    if not first or not second or re.search(r'[?!|\[\]]',first+second):return False
    if first.endswith('.'):
        # A previously formatted first cue can already have a full stop.
        return bool(re.match(r'^(?:to |that |which |who )',second) and not first.endswith('..')
                    and re.match(r'^(?:because|if|when|unless|since) ',first,re.I))
    return bool(re.match(r'^(?:to |and |or |but |because |that |with |for |which |when |who |then |so |if )',second)
                or (first.endswith(',') and second[0].islower()))

def conflict(context,old,new):
    if old==new:return ''
    linked=context.get('linked',{})
    for side,item in linked.items():
        other=item.get('en','')
        if not other:continue
        if repeated(other,new) and not repeated(other,old):return 'repeated adjacent clause'
        if side=='previous' and continuation(other,old) and not continuation(other,new):
            return 'broken sentence link'
    return ''

def polish(rows,done,i,text,regular):
    joined=links(rows,i,done)
    previous=joined.get('previous',{}).get('en','')
    following=joined.get('next',{}).get('en','')
    cleaned=regular(text)
    if continuation(previous,text) and cleaned and cleaned[0].isalpha():
        cleaned=cleaned[0].lower()+cleaned[1:]
    if continuation(text,following) and cleaned.endswith('.') and not cleaned.endswith('..'):
        cleaned=cleaned[:-1]
    return cleaned
