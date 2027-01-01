"""Local checks for related speech. Never use the movie title as name evidence."""
import re
from collections import Counter
import sentence_links
import editorial

NEG = re.compile(r"(?i)\b(?:not|never|cannot|nothing|nobody|neither|without|forbidden|prohibited|no)\b|n['’]t\b")
WARNING = re.compile('決して|絶対に.{0,18}ない|てはいけない|ちゃいけない|てはならない|禁止')
OPEN = re.compile(r'(?:をさ|はさ|がさ|けれども|ならば|ないと|てはいけない|てはならない|ながら|と思い|しまい|つつ|を見て|と同時に|たら|お前を|ことを|ために|ので|ずに|ように|、)$')
REPLY = re.compile(r'^(?:はい|うん|えっ|いや|いいえ|そうです|もしもし|ねえ|だけど|ところで)')
GUIDE = """ Check the surrounding English and Japanese in neighbors. A translation
may distribute meaning across captions. Read the full passage before and after
an edit. Never duplicate a nearby clause or lose a warning, negation, subject,
condition or question just because its source words occur in a nearby cue.
Keep an accurate fragment when a sentence-level correction is needed."""

def neighbors(rows,i,done):
    result=[]
    if not done:return result
    for direction in (-1,1):
        for distance in (1,2):
            k=i+direction*distance
            if not 1<=k<=len(rows):break
            p=min(k,k-direction)
            if rows[p][0]-rows[p-1][1]>2000:break
            result.append(dict(offset=k-i,ja=rows[k-1][2][:140],
                               en=done.get(str(k),{}).get('en','')[:160]))
    return sorted(result,key=lambda x:x['offset'])

def warning_lost(ja,old,new):
    if not WARNING.search(ja):return False
    if NEG.search(old) and not NEG.search(new):return True
    return bool(re.search(r"(?i)\bnever\b|\bmust(?: not|n['’]t)",old) and
                not re.search(r"(?i)\bnever\b|\bmust(?: not|n['’]t)|forbidden|prohibited",new))

def echo(a,b):
    def content(t):
        return {w for w in sentence_links.words(t) if len(w)>=3 and w not in
                {'the','and','that','you','your','this','was','are','there','what','with','for','just','but'}}
    x,y=content(a),content(b)
    return bool(len(x&y)>=2 and len(x&y)==min(len(x),len(y)))

def veto(ctx,old,new):
    if old==new:return ''
    near=ctx.get('neighbors',[])
    source=''.join(x['ja'] for x in near if x['offset']==-1)+ctx['target']
    if warning_lost(source,old,new):return 'lost warning'
    if '[unclear]' in old:return ''
    for x in near:
        if x['ja']==ctx['target'] or len(x['ja'])<3:continue
        if echo(x['en'],new) and not echo(x['en'],old):
            return 'neighbor meaning repeated'
    return ''

def edge(rows,i,done,meta):
    a,b,x=rows[i-1]
    c,d,y=rows[i]
    if (REPLY.search(x) and not x.startswith('だけど')) or not 0<=c-b<=1500 or min(b-a,d-c)<500:return False
    if (x==y or x in y or y in x or REPLY.search(y) or re.search('[「」『』|｜]',x+y)
        or re.search('[。？！!?]$',x)):return False
    for k in (i,i+1):
        t=done[str(k)]
        if (t.get('guard') or t.get('artifact') or editorial.turns(rows[k-1][2])
            or meta.get(rows[k-1][0],{}).get('source_warning')
            or re.search(r'[|｜\[\]\n]|^[-—]',t['en'])):return False
    left,right=[done[str(k)]['en'] for k in (i,i+1)]
    if left.endswith(('!','?')):return False
    if OPEN.search(x) or sentence_links.linked(rows,i):return True
    return bool(WARNING.search(x) or (x.endswith(('を','は','が')) and echo(left,right)))

def groups(rows,done,meta,pair_test):
    # Only extend through source-language connections. No overlapping edits.
    i=1
    while i<len(rows):
        end=i
        while end<len(rows) and end-i<4 and edge(rows,end,done,meta):
            end+=1
        if end-i>=2 or (end>i and (OPEN.search(rows[i-1][2]) or WARNING.search(rows[i-1][2]))):
            yield list(range(i,end+1))
            i=end+1
        elif not REPLY.search(rows[i-1][2]) and not REPLY.search(rows[i][2]) and pair_test(rows,i,done,meta):
            yield [i,i+1]
            i+=2
        else:i+=1

def chants(rows):
    """Identify only repeated, short katakana runs with chant-like openings."""
    hits=set()
    for i in range(2,len(rows)):
        run=rows[i-2:i+1]
        if (len({t for _,_,t in run})==1 and
            re.fullmatch(r'(?:アソーレ|ソーレ|ヨイショ|ワッショイ|オイオイ|エイエイ)[ァ-ヿー・]*',rows[i][2])
            and all(b-a<=3500 for a,b,_ in run)
            and all(0<=y[0]-x[1]<=1200 for x,y in zip(run,run[1:]))):
            hits.update((i-1,i,i+1))
    return hits

# Only resolve attested variants of the same source name. Explicit entries win.
ALIASES={'メアリー':('Mary','Merī','Mearī','Meari','Merii'),
         'ジョン':('John','Jon'), 'マイケル':('Michael','Maikeru'),
         'ジェームズ':('James','Jēmuzu'), 'デイビッド':('David','Deibiddo'),
         'サラ':('Sarah','Sara'), 'エミリー':('Emily','Emirī')}
def normalize(rows,done,locks,log,metrics):
    result=dict(done)
    changes=[]
    for ja,variants in ALIASES.items():
        pattern=re.compile(r'(?<!\w)(?:'+'|'.join(map(re.escape,variants))+r')(?!\w)')
        hits={}
        for k,(_,_,src) in enumerate(rows,1):
            if not re.search(r'(?<![ァ-ヿー])'+ja+r'(?![ァ-ヿー])',src):continue
            matches=pattern.findall(result[str(k)]['en'])
            if len(matches)==1:hits[str(k)]=matches[0]
        counts=Counter(hits.values())
        if ja in locks:
            name=locks[ja]
            if name not in variants:continue
        elif any(ja in key or key in ja for key in locks):continue
        elif len(counts)>1 and counts.most_common(1)[0][1]>=max(2,len(hits)*0.6):
            name=counts.most_common(1)[0][0]
        else:continue
        for k,old in hits.items():
            if old==name:continue
            item=result[k]
            result[k]=dict(item,name_before=item['en'],en=pattern.sub(name,item['en']))
            changes.append(int(k))
    if metrics is not None:metrics['consistent_names']=changes
    if changes:log('Recurring name spelling | cues '+str(changes))
    return result

def mark_chants(rows,done,log,metrics):
    done=dict(done)
    chant_ids=chants(rows)
    if metrics is not None:metrics['possible_chants']=sorted(chant_ids)
    if chant_ids:log('Possible chant | cues '+str(sorted(chant_ids)))
    for i in chant_ids:
        item=dict(done[str(i)],chant=True)
        if re.match(r'(?i)^a sore\b',item['en']) and rows[i-1][2].startswith('アソーレ'):
            item.update(blocked_text=item['en'],en='[unclear]',unsure=True,guard='phonetic chant')
        done[str(i)]=item
    return done
