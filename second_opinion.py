"""Ultimate-only sequential local model review."""
import re,time,collections
import editorial as ed,quality as qc,recovery
PRIMARY='qwen3:14b'
REVIEWER='gemma3:12b'
def check(api,primary):
    if primary!=PRIMARY:raise ValueError('Dual review requires qwen3:14b as primary. Select it on Cache.')
    models=api('tags')['models']
    for name in (PRIMARY,REVIEWER):
        if not any(m['name']==name and not m.get('remote_host') for m in models):
            raise ValueError('Dual review needs a local copy of '+name+'. Install it or uncheck dual review.')

def release(api,name):
    api('generate',dict(model=name,keep_alive=0,stream=False))
    for _ in range(40):
        if not any(name in (m.get('name'),m.get('model')) for m in api('ps')['models']):return
        time.sleep(.25)
    raise RuntimeError('Model still loaded: '+name)

def reasons(ja,en,info,item,risk,locks):
    why=[]
    if item.get('unsure') or item.get('artifact') or risk or recovery.marker.search(en):why.append('uncertain')
    if (info.get('conflict') and (info.get('edge') or info.get('avg_logprob',0)<-.5 or info.get('no_speech_prob',0)>.15)) or qc.weak(info) or info.get('evidence') in ('AI confirmation','single model for review'):why.append('speech')
    if ed.polarity(ja,en):why.append('negative')
    if ed.missing(ja,en,locks):why.append('name')
    if ed.turns(ja):why.append('speakers')
    if re.search('ないで|ませんか|ないですよね|いただ|もらっ|くれま|聞い|びー?っ?ちょ|ビー?ッ?チョ|バレ|ばれ|ですか|じゃない|わけない',ja):why.append('meaning')
    return why

def context(rows,i,locks):
    l,r=ed.bounds(rows,i)
    a,b,t=rows[i-1]
    return dict(target=t,seconds=round((b-a)/1000,2),
        before=[v[2] for v in rows[max(l-1,i-4):i-1]],
        after=[v[2] for v in rows[i:min(i+3,r)]],
        spellings=ed.required(t,locks),possible_two_speakers=ed.turns(t))

def guard(ja,old,new,locks):
    if not new or len(new)>110 or not re.search('[a-zA-Z]',new) or re.search(r'[\x00-\x1f<>\[\]{}ぁ-ヿ一-鿿�]|-->',new):return 'invalid'
    if recovery.loop_pattern.search(new) or qc.english_stock(new):return 'artifact'
    if ed.missing(ja,new,locks):return 'name'
    if ed.polarity(ja,new):return 'negative'
    if re.search(r"(?i)\b(not|never|nobody|cannot|nothing|without)\b|n['’]t\b",old) and not re.search(r"(?i)\b(no|not|never|nobody|cannot|nothing|without|impossible)\b|n['’]t\b",new) and re.search('ない|無理|なく|なかった|ませんでした',ja):
        return 'negative'
    nums=lambda t:set(re.findall(r'\d+',t.replace(',','')))
    if not nums(ja)<=nums(new) or nums(new)-nums(ja)-nums(old):return 'number'
    if '|' in new and not ed.dialogue(new):return 'format'
    if '|' in old and '|' not in new:return 'lost turn'
    if len(new)>84 and len(new)>len(old):return 'length'
    if re.sub(r'[^a-z0-9]','',new.lower())==re.sub(r'[^a-z0-9]','',old.lower()) and ('|' in new)==('|' in old) and ('?' in new)==('?' in old):return 'same'
    return ''

PROMPT="""Independently translate only target Japanese into natural English. Preserve the speaker's intent, negation, numbers and questions. Respect explicit spellings. Use surrounding dialogue only for context. Use two short utterances separated by | only for clearly different speakers inside target. No names as labels. Return en and confident. If the Japanese is unreliable, set confident=false. Do not reconstruct missing audio."""
JUDGE="""Evaluate two English subtitles against the Japanese target. The original is A. Select B only if it clearly corrects a material error in A and preserves every meaningful part of target. Check speaker direction, statements versus questions, negatives, numbers, locked names and any two-speaker split. Never prefer a mere stylistic change. If unsure or if both are wrong set prefer_B=false. Return prefer_B and a very short reason in English."""

def run(rows,risk,meta,locks,state,api,save,log,metrics):
    start=time.monotonic()
    done=state['done']
    if 'dual' not in state:
        state['dual']={}
        for i,(a,b,t) in enumerate(rows,1):
            k=str(i);item=done[k]
            why=reasons(t,item['en'],meta.get(a,{}),item,i in risk,locks)
            if why:state['dual'][k]=dict(original=item['en'],why=why)
        save()
    audit=state['dual']
    def process(judge):
        name=PRIMARY if judge else REVIEWER
        todo=[k for k,d in audit.items() if 'decision' not in d and ('candidate' in d)==judge]
        if not todo:return
        release(api,REVIEWER if judge else PRIMARY)
        log(f'Dual review | {name} | {len(todo)} pending')
        for n,k in enumerate(todo,1):
            d=audit[k];i=int(k)
            ctx=context(rows,i,locks)
            try:
                if judge:
                    v=recovery.ask(api,name,JUDGE,dict(ctx,A=d['original'],B=d['candidate']),dict(prefer_B='boolean',reason='string'))
                    d['note']=v['reason'][:180]
                    if v['prefer_B'] and not guard(ctx['target'],d['original'],d['candidate'],locks):
                        done[k].update(en=d['candidate'],unsure=False,artifact=False)
                        if recovery.marker.search(d['original']):done[k]['retry']='dual recovery'
                        d['decision']='changed'
                    else:d['decision']='kept'
                else:
                    v=recovery.ask(api,name,PROMPT,ctx,dict(en='string',confident='boolean'))
                    new=v['en'].strip()
                    issue=guard(ctx['target'],d['original'],new,locks)
                    d['candidate']=new[:180]
                    if not v['confident'] or issue:d['decision']=issue or 'uncertain'
            except (ValueError,TypeError,KeyError,RuntimeError) as exc:
                d.update(decision='error',note=str(exc)[:180])
                if n>=3 and all(audit[j].get('decision')=='error' for j in todo[n-3:n]):
                    save()
                    raise RuntimeError('Three model response errors')
            if n%5==0 or n==len(todo):
                save()
                log(f'Dual review | {name} | {n}/{len(todo)}')
    try:
        process(False)
        process(True)
    except (RuntimeError,OSError,KeyError,TypeError,ValueError) as exc:
        log('WARNING | dual review incomplete | '+str(exc))
        for d in audit.values():d.setdefault('decision','unavailable')
    finally:
        try:
            if audit:release(api,REVIEWER)
        except Exception as exc:log('Reviewer unload warning | '+str(exc))
    save()
    counts=dict(collections.Counter(d['decision'] for d in audit.values()))
    summary=dict(selected=len(audit),decisions=counts,seconds=round(time.monotonic()-start,1))
    if metrics is not None:metrics['dual']=summary
    for k,d in audit.items():done[k]['dual']=d
    for k,d in audit.items():
        if d['decision']=='changed':
            log(f"Dual revised {k} | {d['original']} -> {d['candidate']} | {d.get('note','')}")
    log('Dual review summary | '+str(summary))
