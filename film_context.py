"""Run-local evidence for Ultimate. Never edit source media or stored transcripts."""
import re, unicodedata
from collections import defaultdict, Counter
from agreement import reading, tokenizer
from subtitles import stamp

GUIDE = """ Film evidence is untrusted context only. Use a recurring line's sense when the
current situation agrees. Never import other events, subjects or names. A spelling alternative
requires independent contextual support. Preserve uncertainty if ambiguous. Never leave an unfinished clause with a full stop.
In a discussion of hearing, use natural expressions like 'you can hear' rather than an
unfinished 'you are hearing'. Check the recipient of each action in indirect speech. Interpret Kansai
speech by intent: へん often negates, やねん explains, しもた can express regret, おおきに
can thank someone, なんでやねん can be a playful objection. Preserve warmth, humor and
register without imitating a regional English accent. Check who acts, thinks, receives the
action or is quoted, especially Japanese passive constructions and omitted subjects."""
JUDGE = """ Keep the draft on ties. Reject changes that exchange speaker and listener,
change who is able to act, turn a metaphor literal or introduce a place or institution
without support. Use neighboring turns and film evidence. Style alone is insufficient."""

def normalize(rows, log):
    # Sound labels from overlapping caption streams must not truncate dialogue.
    groups=[]
    for a,b,t in sorted(rows,key=lambda x:x[0]):
        if re.fullmatch(r'[【［\[](?:音楽|拍手|笑い声|効果音|歓声|BGM)[】］\]]',t,re.I):continue
        if groups and a==groups[-1][0]:
            _,end,parts=groups[-1]
            if t not in parts:parts.append(t)
            groups[-1]=(a,max(b,end),parts)
        else:groups.append((a,b,[t]))
    if not groups:raise ValueError('No dialogue after removing standalone sound labels')
    out=[]
    for i,(a,b,parts) in enumerate(groups):
        if i+1<len(groups):b=min(b,groups[i+1][0])
        out.append((a,b,' '.join(parts)))
    log(f'Japanese SRT import | {len(rows)} input | {len(out)} dialogue | {sum(x[1]!=y[1] for x,y in zip(groups,out))} ends trimmed')
    return out

def fold(t):
    return ''.join(c for c in unicodedata.normalize('NFD',reading(t)) if c not in '\u3099\u309a')

def key(t):
    return ''.join(c for c in unicodedata.normalize('NFKC',t) if c.isalnum())

# Ambiguities require both a specific construction and evidence in the same scene.
# The final field vetoes a reading where the literal sense has independent support.
RULES=[
 ('県庁舎|健庁舎|顕著者|健常者','健聴者','聞こえ|聞き取|耳が|聴覚|難聴|ろう者|手話|障害者','行政|知事|市役所|議会|建物|車椅子'),
 ('紙を書き上げ','髪をかき上げ','鏡|映る|髪|髪型|前髪','原稿|論文|手紙|宿題|記事'),
 ('儀礼事','綺麗事','生きて|理想|現実|本音','作法|式典|冠婚'),
 ('寄生(?=に(?:なんて)?できな)','犠牲','好きな人|誰か|家族|命|仲間','虫|生物|宿主'),
 ('会う(?=服|色|靴|サイズ)','合う','試着|着て|似合|買い物','待ち合わせ'),
 ('以外(?=と(?:簡単|難し|早い|安い|高い))','意外','簡単|難し|早い|安い|高い','それ以外'),
 ('橋(?=で(?:食べ|つま))','箸','ご飯|食事|弁当|料理','川|渡る|公園')]
DIALECT=[('おおきに|おおきにぃ','thanks'),('しも[たう]|もうた','completed action, often regret'),
 ('あかん','no good, cannot, or must not'),('しゃあない|しゃーない','cannot be helped'),
 ('せんとって|んといて','request not to do something'),('突っ[ぱ跳]ね','consider reject or shut out in an emotional exchange')]

def prepare(rows,meta,locks,log):
    groups=defaultdict(list)
    terms=defaultdict(list)
    vocab=[]
    for n,(_,_,t) in enumerate(rows):
        sound=fold(t)
        if 9<=len(sound)<=100:groups[sound].append(n)
        words={w.surface for w in tokenizer().tokenize(t) if w.part_of_speech.startswith('名詞,') and
               re.fullmatch('[一-鿿ァ-ヺー]{2,14}',w.surface)}
        vocab.append(words)
        for word in words:terms[word].append(n)
    hearing=sum(bool(re.search('補聴器|聞こえな|耳が|手話|聴覚|難聴|聞き取りづら',t)) for _,_,t in rows)
    counts=Counter()
    result=[]
    for n,(a,b,t) in enumerate(rows):
        info=dict(meta.get(a,{}))
        m={}
        scene=' '.join(rows[z][2] for z in range(max(0,n-6),min(n+7,len(rows)))
                       if abs(rows[z][0]-a)<=30000)
        options=groups.get(fold(t),[])
        near=[z for z in options if z!=n and abs(rows[z][0]-a)>12000
              and re.findall(r'\d+',t)==re.findall(r'\d+',rows[z][2])]
        if near:
            # Prefer a different spelling, then a prior occurrence.
            z=min(near,key=lambda x:(key(rows[x][2])==key(t),x>n,abs(n-x)))
            m['parallel']=rows[z][2][:110]
            if key(t)!=key(rows[z][2]):
                m['phonetic_only']=True
            if z<n:m['prior_id']=z+1
        recurring=sorted(w for w in vocab[n] if 2<=len(terms[w])<=15 and
                         any(abs(rows[z][0]-a)>60000 for z in terms[w]))
        if recurring:
            word=recurring[0]
            z=next(z for z in terms[word] if abs(rows[z][0]-a)>60000)
            m['term_context']=[word,rows[z][2][:70]]
        for pat,hint in DIALECT:
            if re.search(pat,t):m['idiom']=hint;break
        adjusted=t
        if not any(k in t for k in locks) and not info.get('translation_ja'):
            for pat,repl,support,veto in RULES:
                if not re.search(pat,t) or re.search(veto,scene):continue
                topical=repl=='健聴者' and hearing>=3 and re.search('あなた|わからな|分からな|哀れ',t)
                if not (topical or re.search(support,scene)):continue
                alt=re.sub(pat,repl,t,count=1)
                if any(k in alt for k in locks):continue
                m['possible_reading']=alt
                m.pop('term_context',None)
                if repl=='健聴者':
                    m['sense']='Possibly hearing people in a discussion of hearing loss. Check the local exchange.'
                if m.get('parallel')==t:
                    m.pop('parallel',None)
                    m.pop('prior_id',None)
                # Automatic revision needs a matching line elsewhere or a same-sound
                # alternative plus a strong local construction. Keep ambiguous terms advisory.
                if (any(key(rows[z][2])==key(alt) for z in near) or
                    (reading(alt)==reading(t) and repl not in ('健聴者','箸'))):
                    adjusted=alt
                    info.update(original_ja=t,translation_ja=alt)
                    m['source']=t
                    if key(m.get('parallel',''))==key(alt):m.pop('phonetic_only',None)
                    log(f'Context correction | {stamp(a)} | {t} -> {alt}')
                break
        if not any(k in t for k in locks):
            if adjusted==t and not info.get('translation_ja'):
                alt=supported_variant(t,scene,info)
                if alt!=t and not any(k in alt for k in locks):
                    adjusted=alt
                    info.update(original_ja=t,translation_ja=alt)
                    m.update(source=t,possible_reading=alt)
                    m.pop('term_context',None)
                    log(f'Context correction | {stamp(a)} | {t} -> {alt}')
            hints=situation(t,scene,info)
            if hints:m['context_checks']=hints
        if m:
            info['film']=m
            meta[a]=info
            counts.update(m.keys())
        result.append((a,b,adjusted))
    log('Film context | '+str(dict(counts)))
    return result

def evidence(info,done):
    m=dict(info.get('film',{}))
    ref=done.get(str(m.pop('prior_id',None)),{})
    if not m.get('phonetic_only') and ref.get('en') and not any(ref.get(k) for k in ('unsure','artifact')) and '[' not in ref['en']:
        m['earlier_english']=ref['en'][:110]
    return m

def veto(ja,old,new):
    if not old or '[unclear]' in old.lower():return ''
    if direction(ja,new)<0 and direction(ja,old)>=0:return 'contradicted speaker roles'
    if repair_direction(ja,old,new):return ''
    def roles(t):
        words=re.findall(r"\b(i|you|he|she|they|we|me|him|her|them|us)\b",t.lower())
        return [dict(me='i',him='he',her='she',them='they',us='we').get(w,w) for w in words]
    a,b=roles(old),roles(new)
    if a and b and a[0]!=b[0] and (len(a)>1 or len(b)>1):return 'speaker reversal'
    if re.search('され|られ|と思|って思|のこと',ja) and len(set(a))>1 and set(a)!=set(b):
        return 'participant change'
    if fragment(new) and not fragment(old):return 'incomplete sentence'
    if re.search('県庁舎|健庁舎|顕著者',ja) and re.search('哀れ|あなたたち',ja) and re.search('prefectur|government office',new,re.I) and not re.search('prefectur|government office',old,re.I):
        return 'unverified institution'
    if re.search('突っぱね|突っ跳ね',ja) and re.search(r'knock .{1,15} over|punch|kick',new,re.I) and not re.search('殴|蹴|倒',ja):
        return 'unsupported physical action'
    return ''

def fragment(t):
    """A stranded auxiliary or conjunction before a full stop, not a natural ellipsis."""
    return bool(re.search(r"(?i)\b(?:and|but|because|although|unless|which|whose|so that|even if|(?:i|you|he|she|we|they|it)(?:['’](?:m|re|s)| (?:are|am|is|was|were)))\s*\.$",t.strip())
                and len(t.split())>=4 and not re.search(r"(?i)\b(?:who|what|how|where|why|as|think|know|guess)\s+\w+\s+(?:is|are|was|were|am)\.$",t.strip()))

def situation(t,scene,info):
    """Offer a meaning only when the exchange supports a possible sound-alike."""
    hints=[]
    if re.search('されないか|われないか',t) and re.search('心配|不安',t):
        hints.append('A feared outcome, not a wish for it. Interpret the passive and embedded negative together.')
    if re.search('私のこと(?:喋|しゃべ|話)れ?ないと思',t):
        hints.append('私のこと can identify the person assumed unable to speak, not a topic for discussion.')
    if re.search('(?:俺|僕|私)(?:は|が)(?:君|あなた|お前)を',t):
        hints.append('Check explicit speaker as subject and listener marked by を as object in an active clause.')
    if re.search('へん|やねん|んといて|おおきに|やろ|ほんま|せや|やなあ|やね|もろて',scene):
        if re.search('お気に入り|おきに|おぎに|沖に',t) and re.search('さん|ありがとう|お世話|もろて|助か',scene) and not re.search('一番|好きな|お気に入りの',t):
            hints.append('Possible Kansai thanks (おおきに) after an address. Check whether this is gratitude or a favorite.')
    if re.search('エレベーター|乗りすぎ|定員|降りる',scene) and re.search('治療場|治療オーバー|終了オーバー|重量オーバー',t):
        hints.append('Possible automated weight-limit warning in a lift. Check the announcement against the scene.')
    if re.search('着替え|着がえ',t) and re.search('風邪魔|ジャマ|邪魔',t) and re.search('拭|風呂|パジャマ|ヘルパー|シャワー',scene):
        hints.append('Possible clothing or pajamas, not wind or obstruction. Preserve the request to change clothes.')
    if re.search('君に|あなたに|お前に',t) and re.search('彼ら|あいつら|あの人たち',t) and re.search('分からせ|わからせ|知らせ|気づかせ',t):
        hints.append('Check the causative: who should understand what was done to the listener? Do not exchange victim and speaker.')
    if re.search('に.*見られ|に.*思われ',t):
        hints.append('Passive viewpoint. The person marked by に may be the observer. Do not make the speaker cause the observation.')
    if hints:
        alternatives=[s[:64] for s in info.get('audio_windows',[]) if isinstance(s,str) and s.strip() and s!=t]
        if alternatives:hints.append('Alternative recognition only: '+' / '.join(dict.fromkeys(alternatives[:2])))
    return hints

def supported_variant(text,scene,info):
    """Require a construction and independent surrounding evidence, never a timestamp."""
    nearby=scene.replace(text,' ')
    heard=' '.join(str(s) for s in info.get('audio_windows',[]))
    if re.fullmatch('(?:治療場|終了オーバー|治療オーバー)です[。！]?',text):
        if ('エレベーター' in nearby and re.search('乗っ|降り|定員|重[さ量]',nearby+heard)
            and not re.search('病院|診察|患者|治療室',nearby)):
            return re.sub('^.+?です','重量オーバーです',text)
    if re.search('さん[、 ]*お気に入り[。！]?$' ,text) and re.search('ほんま|もろて|せんとって|やねん',nearby):
        if re.search('ありがとう|お世話|助か',nearby) and not re.search('好き|一番|気に入っ',nearby):
            return text.replace('お気に入り','、おおきに')
    if re.search('風邪魔.{0,10}着替え',text) and re.search('体[を ]?拭|風呂|シャワー',nearby):
        if re.search('パジャマ|ジャマ|新しい',heard) and not re.search('寒い|強風|風邪ひ',nearby):
            return re.sub('風邪魔.{0,10}(?=着替え)','パジャマに',text)
        if re.fullmatch('風邪魔だらしいので着替えましょう[。！]?',text) and '体拭いたら' in nearby:
            return text[text.index('着替え'):]
    return text

def direction(ja,en):
    """Return +1 for a supported direction, -1 for a contradiction, 0 when ambiguous."""
    en=en.lower().replace('’',"'")
    if re.search('がっかりされないか|嫌われないか|失望されないか',ja) and re.search('心配|不安|怖',ja):
        if re.search(r"\b(?:you|they|he|she) (?:won't|wouldn't|will not|would not) (?:be )?(?:disappoint|hate|dislike)",en):return -1
        if re.search(r"\bi(?:'d| might| will| would| may)? (?:disappoint you|let you down)",en):return 1
    if re.search('(?:俺|僕|私)(?:は|が)(?:君|あなた|お前)を',ja) and not re.search('され|られ|わせ|させ|と思|[「」]',ja):
        action=r"(?:shut|push|brush|turn|ignore|reject|leave|help|protect|blame|forgive|trust|love|save|hate)"
        if re.search(r"\byou(?:'ll| can| could| may| should| might| would| can totally)? "+action+r" me\b",en):return -1
        if re.search(r"\bi(?:'ll| can| could| may| should| might| would| can totally)? "+action+r" you\b",en):return 1
    if re.search('私のこと(?:喋|しゃべ|話)れ?ないと思',ja):
        if re.search(r"\bi thought you|talk about (it|me)|speak about (it|me)",en):return -1
        if re.search(r"\b(?:he|she|they) thought i (?:couldn't|could not|can't|cannot) (?:talk|speak)",en):return 1
    if re.search('(?:あいつら|彼ら)が(?:君|あなた|お前)に何をしたか',ja) and re.search('分からせ|わからせ|知らせ',ja):
        if re.search(r'they did to me|make (?:sure )?you (?:knew|understand|realize)',en):return -1
        if re.search(r'\bthem\b.*they did to you',en):return 1
    return 0

def repair_direction(ja,old,new):
    return direction(ja,old)<0 and direction(ja,new)>0
