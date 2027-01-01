"""Review adjacent subtitles together and apply only complete approved groups."""
import collections
import context_checks as cc
import re
import editorial
import finishing
import readings
import recovery
import safeguards
import second_opinion as opinion
import sentence_links as links

DRAFT = """Read both Japanese fragments as a unit. Only repair a broken English
sentence or duplicated meaning across a cut. For a single speaker and one
continuous thought, translate jointly into natural spoken English, distributing
the meaning once across left and right, close to the original delivery. Leave
left open and continue in right with appropriate capitalization and final
punctuation. Respect the two max_chars limits including spaces. Preserve tone, names, numbers, negation and questions. No invented
subject, object or missing ending. Context lines are never dialogue to add.
If already fluent, separate turns, actual repetition or uncertain, set repair
false and return both originals unchanged."""
VERIFY = """Independently read the two Japanese cues as a whole. Approve only
if they clearly form one thought by one speaker AND the proposed pair fixes
a real continuity problem. Verify each half against its timing and Japanese,
and read the combined English for natural grammar. Reject omissions, invented
details, altered roles, tone, numbers, names, polarity or questions, lost real
repetition, borrowed context, mere synonyms and uncertain readings. Return
approve and a short English reason."""

GROUP = """Translate the full Japanese passage as ONE continuous thought from
one speaker. Look for repeated meanings, misplaced subjects, dangling fragments,
lost conditions and omitted warnings across the entire passage. Fix these
together. Reconstruct the natural English order without inventing events.
Use a single sentence distributed across part1 through partN in playback order.
Use all fields, keeping each fragment within its corresponding max_chars.
Keep names, perspective, tone, number, condition, negation and question.
If complete and fluent, actual repeated speech, multiple speakers, unreliable
recognition or insufficient time, set repair=false and return the originals."""
CHECK_GROUP = """Compare the complete proposal with the whole Japanese passage
and original English. Approve only a clear fix to a single continuous thought
from one speaker. Reject borrowed context, any lost warning, condition, role,
quantity, genuine repetition or change of intent. Check the timing of each
fragment and the combined grammar. If uncertain reject. Give a short reason."""

def candidate(rows, i, done, meta):
    a,b,x = rows[i-1]
    c,d,y = rows[i]
    if not -150 <= c-b <= 1500 or min(b-a,d-c)<500:
        return False
    x,y = x.strip(),y.strip()
    if not x or not y or re.search(r'[「」『』|｜]|[。！？!?]$',x) or re.search('[「」『』|｜]',y):
        return False
    if re.match(r'^(はい|うん|いいえ|いや|えっ|そうです|ねえ)',y):
        return False
    norm = lambda t: re.sub(r'[\s。！？!?、…]','',t)
    u,v = norm(x),norm(y)
    if not u or not v or u in v or v in u or (min(len(u),len(v))>=3 and u[:3]==v[:3]):
        return False
    for k in (i,i+1):
        start,_,ja = rows[k-1]
        item = done[str(k)]
        if (editorial.turns(ja) or meta.get(start,{}).get('source_warning')
                or item.get('guard') or item.get('artifact')
                or re.search(r'[|\[\]｜\n]|^[-—]',item['en'])):
            return False
    left,right = (done[str(k)]['en'].strip() for k in (i,i+1))
    if not left or not right or left.endswith(('?','!')):
        return False
    duplicate = links.repeated(left,right)
    connector = links.linked(rows,i) or re.search(
        r'(?:しまい|しており|続いていく|ままで|たり|けれども|なくて|ので|ても|のに|ように|ずに|つつ|まして|たら|ながら|から|ここで)$',x)
    return bool(duplicate or (connector and not (left.endswith((',', '…','...')) and
                (right[0].islower() or re.match(r"^I\b",right)))))

def block(data, new):
    old = ' '.join(data['original'])
    text = ' '.join(new)
    ja = ''.join(data['ja'])
    locks = data['spellings']
    import film_context
    if film_context.veto(ja,old,text):return 'participant change'
    if new == data['original']:
        return 'unchanged'
    if any(re.search(r'[.!?…](?:\s|$)',part) for part in new[:-1]) or re.search(r'[.!?]\s',new[-1]):
        return 'sentence break'
    if any(p.endswith(('.', '!', '?', ':','…','—')) for p in new[:-1]) or not new[-1].endswith(('.', '?', '!','…')):
        return 'incomplete sentence'
    if ('?' in old or re.search('[?？]',ja)) and '?' not in text:
        return 'lost question'
    if cc.warning_lost(ja,old,text):return 'lost warning'
    if re.search('もし|たら|ならば',ja) and re.search(r'(?i)\bif\b',old) and not re.search(r'(?i)\b(if|unless|provided|suppose|assuming)\b',text):
        return 'lost condition'
    if any(cc.echo(x,y) and not cc.echo(data['original'][n],data['original'][m])
           for n,x in enumerate(new) for m,y in enumerate(new) if m>n):
        return 'neighbor meaning repeated'
    if len(new)>2:
        if any(links.repeated(x,y) for n,x in enumerate(new) for y in new[n+1:]):
            return 'repeated clause'
        if editorial.missing(ja,text,locks):return 'name'
    tail = links.words(new[1])
    if len(new)==2 and (links.repeated(*new) or (len(tail)==1 and tail[0] in links.words(new[0]))):
        return 'repeated clause'
    if finishing.shift(ja,old,text):
        return 'perspective'
    if readings.numbers(old)!=readings.numbers(text):
        return 'quantity'
    neg = r"(?i)\b(?:never|not|no|nobody|cannot|nothing|without|neither|none)\b|n['’]t\b"
    if bool(re.search(neg,old))!=bool(re.search(neg,text)):
        return 'polarity'
    reason = safeguards.revision(ja,old,text,locks) or opinion.guard(ja,old,text,locks)
    if reason and reason not in ('same','length'):
        return reason
    for fragment,part,ms in zip(data['ja'],new,data['duration_ms']):
        if (not re.search('[a-zA-Z]',part) or re.search(r'[|｜\r\n]|^[-—]',part)
                or recovery.text_defect(part) or (len(new)==2 and editorial.missing(fragment,part,locks))):
            return 'invalid fragment'
        if len(part)>84 or len(part)*1000>21*ms or finishing.oversize(part):
            return 'reading speed or layout'
    return ''

def run(rows, state, meta, locks, api, primary, reviewer, save, log, metrics):
    done = state['done']
    audit = state.setdefault('continuity',{})
    pending = []
    errors = (RuntimeError,OSError,KeyError,ValueError,TypeError,AttributeError)
    selections = list(cc.groups(rows,done,meta,candidate))
    active = {str(ids[0]):ids for ids in selections}
    for key in list(audit):
        if key not in active:del audit[key]
    for ids in selections:
        i,end = ids[0],ids[-1]
        pair = rows[i-1:end]
        data = dict(ja=[t for _,_,t in pair],
                    original=[done[str(k)]['en'] for k in ids],
                    duration_ms=[b-a for a,b,_ in pair],
                    max_chars=[min(84,(b-a)*21//1000) for a,b,_ in pair],
                    before=rows[i-2][2] if i>1 and pair[0][0]-rows[i-2][1]<3000 else '',
                    after=rows[end][2] if end<len(rows) and rows[end][0]-pair[1][1]<3000 else '',
                    spellings={k:v for k,v in locks.items() if k in ''.join(t for _,_,t in pair)})
        key = str(i)
        if audit.get(key,{}).get('input')!=data:
            audit[key] = dict(input=data,start_ms=pair[0][0],ids=ids)
        item = audit[key]
        if 'decision' in item:
            continue
        try:
            if 'proposal' not in item:
                fields=['left','right'] if len(ids)==2 else ['part'+str(n+1) for n in range(len(ids))]
                result = recovery.ask(api,primary,DRAFT if len(ids)==2 else GROUP,data,
                                      dict(repair='boolean',**dict.fromkeys(fields,'string')))
                if not result['repair']:
                    item['decision']='keep'
                    continue
                new = [result[k].strip() for k in fields]
                reason = block(data,new)
                if reason:
                    item['decision']=reason
                    continue
                item['proposal']=new
            pending.append(item)
        except errors as exc:
            item.update(decision='draft unavailable',reason=str(exc)[:160])
    save()
    if pending:
        log(f'Sentence review | {len(pending)} groups for {reviewer}')
        try:
            if any(primary in (m.get('name'),m.get('model')) for m in api('ps')['models']):
                opinion.release(api,primary)
            for item in pending:
                try:
                    vote = recovery.ask(api,reviewer,VERIFY if len(item['ids'])==2 else CHECK_GROUP,dict(**item['input'],proposal=item['proposal']),
                                        dict(approve='boolean',reason='string'))
                    item.update(decision='approved' if vote['approve'] else 'rejected',reason=vote['reason'][:180])
                except errors as exc:
                    item.update(decision='review unavailable',reason=str(exc)[:160])
                save()
        except errors as exc:
            for item in pending:
                item.setdefault('decision','review unavailable')
            log('Sentence review unavailable | '+str(exc))
        finally:
            try: opinion.release(api,reviewer)
            except errors as exc: log('Reviewer release warning | '+str(exc))
    # Leave checkpoint drafts intact so a resume never reviews an applied edit twice.
    result = dict(done)
    used = set()
    for key,item in sorted(audit.items(),key=lambda pair:int(pair[0])):
        i = int(key)
        if item.get('decision')!='approved':
            continue
        ids=item['ids']
        if (used.intersection(ids) or ids!=active[key]
                or item['input']['original']!=[done[str(k)]['en'] for k in ids]):
            item['decision']='overlap or stale'
            continue
        for k,text in zip(ids,item['proposal']):
            result[str(k)] = dict(done[str(k)],en=text,joined=True,group_ids=ids)
            used.add(k)
    save()
    counts = dict(collections.Counter(x['decision'] for x in audit.values()))
    if metrics is not None:
        metrics['sentence_review']=dict(pairs=sum(len(x)==2 for x in selections),groups=len(selections),sizes=dict(collections.Counter(map(len,selections))),decisions=counts,items=list(audit.values()))
    log(f'Sentence review | {len(audit)} groups | {counts}')
    return result
