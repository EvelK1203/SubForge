"""Per-input manual spellings and conservative identity checks."""
import os,json,re
import quality as qc,library_cache as lc,editorial as ed

def key(p):
    st=p.stat()
    return qc.signature([os.path.normcase(str(p.absolute())),st.st_size,st.st_mtime_ns])
def file(p):return qc.reports().parent/'MovieNames186'/(key(p)+'.json')
def load(p):
    try:doc=json.loads(file(p).read_text(encoding='utf8'))
    except FileNotFoundError:return ''
    if not isinstance(doc,dict) or not isinstance(doc.get('names'),str):raise ValueError('Unreadable name list for '+p.name)
    return doc['names']
def store(p,text):
    dest=file(p)
    if text.strip():lc.write(dest,dict(names=text.strip()))
    else:dest.unlink(missing_ok=True)
def resolve(book,p):
    if '__per_input__' in book:return book['__per_input__'].get(key(p),{})
    return book

def identity(ja,en,locks):
    required=set(ed.required(ja,locks).values())
    if len(required)!=1:return None
    wanted=next(iter(required))
    def pattern(s):return r'(?<!\w)'+re.escape(s)+r'(?!\w)'
    if re.search(pattern(wanted),en,re.I):return None
    hits=[]
    for v in set(locks.values()):
        if len(v)<3 or not v.isascii() or not v.istitle() or v.lower() in {'may','will','rose','mark','hope','bill','joy','summer','grace','angel'}:continue
        hits.extend(re.finditer(pattern(v),en))
    if len(hits)!=1:return None
    m=hits[0]
    if re.search(r'[A-Z][a-z]+ $',en[:m.start()]) or re.match(r' [A-Z][a-z]+',en[m.end():]):return None
    return en[:m.start()]+wanted+en[m.end():]

def protect(rows,done,locks):
    for i,(_,_,ja) in enumerate(rows,1):
        item=done[str(i)]
        replacement=identity(ja,item['en'],locks)
        if replacement:
            item.setdefault('name_before',item['en'])
            item['en']=replacement

# Only unify known glyph variants in repeated forms of address. Homophones
# can refer to different people, so never fuzzy-replace ordinary dialogue.
VARIANTS=str.maketrans('瀧髙﨑澤齋齊邊濱廣櫻國龍嶋','滝高崎沢斎斉辺浜広桜国竜島')
ADDRESS=re.compile(r'([一-鿿﨑]{2,4})(?=さん|くん|君|ちゃん|課長|部長|先生|様|さま)')


def reconcile(rows,locks,meta,log):
    from collections import Counter,defaultdict
    groups=defaultdict(Counter)
    for _,_,t in rows:
        for term in ADDRESS.findall(t):
            groups[term.translate(VARIANTS)][term]+=1
    aliases={}
    for base,counts in groups.items():
        if len(counts)<2:continue
        explicit=[k for k in counts if k in locks]
        if len(explicit)>1:continue
        preferred=explicit[0] if explicit else max(counts,key=lambda k:(counts[k],k==base))
        for term in counts:
            if term!=preferred and term not in locks:aliases[term]=preferred
    result=[]
    for a,b,t in rows:
        new=ADDRESS.sub(lambda m:aliases.get(m[1],m[1]),t) if not ed.required(t,locks) else t
        if new!=t:
            log(f'Address spelling | {a} ms | {t} -> {new}')
            meta.setdefault(a,{})['address_before']=t
        result.append((a,b,new))
    return result
