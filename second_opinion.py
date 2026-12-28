"""Ultimate-only sequential local model review."""
import finishing,re,time,collections,targeted,readings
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
    why=list(info.get('checks',[]))
    if item.get('unsure') or item.get('artifact') or risk or recovery.marker.search(en):why.append('uncertain')
    if (info.get('conflict') and (info.get('edge') or info.get('avg_logprob',0)<-.5 or info.get('no_speech_prob',0)>.15)) or qc.weak(info) or info.get('evidence') in ('AI confirmation','single model for review'):why.append('speech')
    if ed.polarity(ja,en):why.append('negative')
    if ed.missing(ja,en,locks):why.append('name')
    if ed.turns(ja):why.append('speakers')
    if re.search('ないで|ませんか|ないですよね|いただ|もらっ|くれま|聞い|びー?っ?ちょ|ビー?ッ?チョ|バレ|ばれ|ですか|じゃない|わけない',ja):why.append('meaning')
    return why

def context(rows,i,locks):
    a,b,t=rows[i-1]
    return dict(target=t,speaker_parts=readings.segments(t),scene_terms=readings.terms(rows,i),seconds=round((b-a)/1000,2),
                spellings=ed.required(t,locks),possible_two_speakers=ed.turns(t))

def norm(text):
    return ' '.join(re.findall(r"[a-z0-9]+",text.casefold()))

def duplicate(done,i,old,new):
    # Compare whole turns, sentences and appended phrases. Leave pre-existing
    # repetitions alone. Never delete an original cue.
    def pieces(t):
        return {norm(x) for x in [t]+re.split(r'[|.!?\n]+',t) if norm(x)}
    added=pieces(new)-pieces(old)
    for j in (i-1,i+1):
        other=done.get(str(j),{}).get('en','')
        if added & pieces(other):return True
        phrase=norm(other)
        if phrase and norm(new) in (norm(old)+' '+phrase,phrase+' '+norm(old)):return True
        if len(phrase.split())>=4 and phrase not in norm(old) and (' '+phrase+' ') in (' '+norm(new)+' '):return True
    return False

def screen(done,i,ctx,old,new,locks):
    ja=ctx['target']
    mismatch=readings.mismatch(ctx.get('scene_terms',{}),new)
    if finishing.shift(ja,old,new):return 'perspective'
    if mismatch:return mismatch
    if ctx.get('speaker_parts') and not ed.dialogue(new):return 'missing speaker turn'
    parts=ctx.get('speaker_parts',[])
    if parts and re.search('ですか|ますか|ですよね|[?？]',parts[0]) and '?' not in new.split('|')[0]:return 'missing question'
    if duplicate(done,i,old,new):return 'duplicate'
    if ctx['possible_two_speakers'] and ed.dialogue(old) and '?' in old.split('|')[0] and '?' not in new.split('|')[0]:return 'lost question'
    if '|' in new and not (ctx['possible_two_speakers'] or '|' in old):return 'format'
    if ctx['possible_two_speakers'] and '?' in old and '?' not in new:return 'lost question'
    issue=guard(ja,old,new,locks)
    if issue:return issue
    if ja.strip('。！!?？ ')=='はい' and {norm(old),norm(new)} <= {'okay','ok','yes','yeah','yep','sure'}:
        return 'style'
    return ''

def clean(text):
    text=text.strip()
    if len(text)>1 and (text[0],text[-1]) in [('"','"'),('“','”')]:text=text[1:-1]
    return ' | '.join(x.strip() for x in re.split(r'[|｜]|\r?\n+',text))

def guard(ja,old,new,locks):
    if not new or len(new)>110 or not re.search('[a-zA-Z]',new) or re.search(r'[\x00-\x1f<>\[\]{}ぁ-ヿ一-鿿�]|-->',new):return 'invalid'
    if recovery.loop_pattern.search(new) or qc.english_stock(new):return 'artifact'
    if ed.missing(ja,new,locks):return 'name'
    if ed.polarity(ja,new):return 'negative'
    if re.search(r"(?i)\b(not|never|nobody|cannot|nothing|without)\b|n['’]t\b",old) and not re.search(r"(?i)\b(no|not|never|nobody|cannot|nothing|without|impossible)\b|n['’]t\b",new) and re.search('ない|無理|なく|なかった|ませんでした',ja):
        return 'negative'
    nums=readings.numbers
    if nums(ja)!=nums(new):return 'number'
    if '|' in new and not ed.dialogue(new):return 'format'
    if '|' in old and '|' not in new:return 'lost turn'
    if len(new)>84 and len(new)>len(old):return 'length'
    if re.sub(r'[^a-z0-9]','',new.lower())==re.sub(r'[^a-z0-9]','',old.lower()) and ('|' in new)==('|' in old) and ('?' in new)==('?' in old):return 'same'
    return ''

PROMPT="""Independently translate only target Japanese into natural English. Preserve the speaker's intent, negation, numbers and questions. Respect explicit spellings. Use exact spellings and scene_terms. Translate each supplied speaker_part separately in order. Never add a reply or continuation. Use one line unless possible_two_speakers is true. Use two short utterances separated by | only for clearly different speakers inside target. No names as labels. Return en and confident. If the Japanese is unreliable, set confident=false. Do not reconstruct missing audio."""
JUDGE="""Reject changes of speaker, subject or ownership unless explicitly required by Japanese. Nearby lines and word senses are hints for disambiguation only. Never accept added dialogue, labels, or facts from outside target. Reject a literal reading that conflicts with the scene. Evaluate two English subtitles against the Japanese target. The original is A. Select B only if it clearly corrects a material error in A and preserves every meaningful part of target. Check speaker direction, statements versus questions, negatives, numbers, locked names and any two-speaker split. Never prefer a mere stylistic change. If unsure or if both are wrong set prefer_B=false. Reject any addition unsupported by target. Return prefer_B, a very short reason in English and category from meaning, omission, name, number, polarity, speaker, question, recovery, style, uncertain."""

def run(rows,risk,meta,locks,state,api,save,log,metrics):
    start=time.monotonic()
    done=state['done']
    if 'dual' not in state:
        state['dual']={}
        for i,(a,b,t) in enumerate(rows,1):
            k=str(i);item=done[k]
            why=reasons(t,item['en'],meta.get(a,{}),item,i in risk,locks)
            if readings.mismatch(readings.terms(rows,i),item['en']):why.append('scene term')
            if item.get('perspective_block'):why.append('perspective')
            if finishing.oversize(item['en']):why.append('length')
            if why==['speech'] and len(item['en'])<=12 and not meta.get(a,{}).get('conflict') and not qc.weak(meta.get(a,{})):continue
            if why==['meaning'] and t.rstrip('？?。').endswith('ですか') and '?' in item['en'] and not re.search('ない|ません|誰|どっち|どちら|いただ|くれ|わけ|じゃ',t):continue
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
                    v=recovery.ask(api,name,JUDGE,dict(ctx,A=d['original'],B=d['candidate'],**targeted.scene(rows,i)),dict(prefer_B='boolean',reason='string',category='string'))
                    d['note']=v['reason'][:180]
                    d['category']=v['category'].strip().lower()[:32]
                    block=screen(done,i,ctx,d['original'],d['candidate'],locks)
                    if d['category']=='name' and not ed.missing(ctx['target'],d['original'],locks):
                        block=block or 'unverified name'
                    if block:d['decision']=block
                    elif v['prefer_B'] and d['category'] in ('meaning','omission','name','number','polarity','speaker','question','recovery'):
                        done[k].update(en=d['candidate'],unsure=False,artifact=False)
                        if recovery.marker.search(d['original']):done[k]['retry']='dual recovery'
                        d['decision']='changed'
                    else:
                        d['decision']='kept'
                        d['blocked_by']='judge declined' if not v['prefer_B'] else 'non-material category'
                else:
                    v=recovery.ask(api,name,PROMPT,ctx,dict(en='string',confident='boolean'))
                    new=clean(v['en'])
                    issue=screen(done,i,ctx,d['original'],new,locks)
                    if v['confident'] and issue in ('duplicate','format','invalid','length','missing speaker turn'):
                        d.update(first_issue=issue,first_candidate=new[:180])
                        # Regenerate from source instead of blindly cutting off a turn.
                        retry=PROMPT+' Translate this single caption again, concisely. No commentary or extra dialogue. '
                        retry+=('At most two turns, each at most 40 characters.' if ctx['possible_two_speakers'] else 'One line only. No bars or line breaks.')
                        v=recovery.ask(api,name,retry,dict(ctx,limit=84),dict(en='string',confident='boolean'))
                        new=clean(v['en'])
                        issue=screen(done,i,ctx,d['original'],new,locks)
                    d['candidate']=new[:180]
                    if not v['confident'] or issue:
                        d['decision']=issue or 'uncertain'
                        d['blocked_by']='candidate check' if issue else 'reviewer uncertainty'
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
    summary=dict(selected=len(audit),regenerated=sum('first_issue' in d for d in audit.values()),duplicate_blocks=sum('duplicate' in (d.get('first_issue'),d['decision']) for d in audit.values()),decisions=counts,seconds=round(time.monotonic()-start,1))
    if metrics is not None:metrics['dual']=summary
    for k,d in audit.items():done[k]['dual']=d
    for k,d in audit.items():
        if d['decision']=='changed':
            log(f"Dual revised {k} | {d['original']} -> {d['candidate']} | {d.get('note','')}")
    log('Dual review summary | '+str(summary))

def refine(rows,meta,locks,state,api,model,save,log):
    """One source-bound pass before Gemma, with separate fields for speaker turns."""
    history=state.setdefault('focused',{})
    done=state['done']
    for i,(a,b,t) in enumerate(rows,1):
        k=str(i)
        if k in history:continue
        old=done[k]['en']
        info=meta.get(a,{})
        scene=targeted.scene(rows,i)
        split=ed.turns(t) and not ed.dialogue(old)
        missing=ed.missing(t,old,locks)
        alt=info.get('translation_ja','')
        term=readings.mismatch(readings.terms(rows,i),old)
        bad_number=bool(alt and readings.numbers(old)-readings.numbers(t))
        if not (split or missing or term or bad_number or finishing.oversize(old)):continue
        payload=dict(context(rows,i,locks),**scene)
        # Rebuild a failed translation from the source without priming it with the error.
        prompt='''Translate this target from scratch. Nearby lines are only for interpreting terms. Never borrow surrounding dialogue. Include each required Roman spelling verbatim in its correct role. Follow scene_terms. Preserve numbers, negatives and questions. With speaker_parts, translate part 1 in first and part 2 in reply, at most 40 characters each. Keep an audible question as a question. Otherwise put the whole translation in first with reply empty. Set correct=true only for a faithful rendering. Do not invent missing text.'''
        event=dict(original=old,decision='kept',missing_names=missing,term_conflict=term,speaker_parts=payload['speaker_parts'],number_conflict=bad_number)
        try:
            if len(missing)==1 and not ed.turns(t) and '|' not in old:
                # The translator must choose the name's position and may decline.
                task='''Translate only target, honoring scene_terms and every locked spelling. Return the English words before and after required_name in separate fields, omitting only that name itself. The app joins before + required_name + after with spaces. Either field may be empty. Preserve the speaker, meaning and negation. Never include neighboring dialogue. Set correct=false if the name cannot be placed faithfully.'''
                ans=recovery.ask(api,model,task,dict(payload,required_name=missing[0]),dict(before='string',after='string',correct='boolean'))
                left,right=ans['before'].strip(),ans['after'].strip()
                joined=re.sub(r" +([,?.!]|['’]s\b)",r"\1",' '.join([left,missing[0],right]).strip())
                ok=ans['correct'] and missing[0].casefold() not in (left+' '+right).casefold() and bool(left or right)
                v=dict(first=joined,reply='',correct=ok)
                event['mode']='name placement'
            else:
                v=recovery.ask(api,model,prompt,payload,dict(first='string',reply='string',correct='boolean'))
            new=v['first'].strip()
            if v['reply'].strip():new+=' | '+v['reply'].strip()
            event['candidate']=new[:180]
            if (finishing.oversize(new) or (split and not ed.dialogue(new)) or
                re.search('[ぁ-ヿ一-鿿]',new) or not new):
                event['rejected_attempt']=new[:220]
                # An English-only editing pass avoids copying Japanese back.
                shorter="""Shorten the English subtitle. Return English only. Preserve speaker, pronouns, negation, numbers, required names and meaning. Never add dialogue. Remove filler and repetition. Use one line up to 68 characters, or two turns separated by | up to 36 characters each if two_turns is true. If a faithful edit is impossible, set confident=false."""
                example=new if new and not re.search('[ぁ-ヿ一-鿿]',new) and not finishing.shift(t,old,new) else old
                if split and '|' not in example:example=old
                ans=recovery.ask(api,model,shorter,dict(english=example,required_names=list(payload['spellings'].values()),two_turns=bool(split or '|' in old)),dict(en='string',confident='boolean'))
                new=clean(ans['en'])
                v=dict(first=new,reply='',correct=ans['confident'])
                event['candidate']=new[:180]
                event['english_retry']=True
            issue=screen(done,i,payload,old,new,locks)
            if not issue and finishing.oversize(new):issue='length'
            if not issue and '?' in old and '?' not in new:issue='lost question'
            if not issue and split and not ed.dialogue(new):issue='missing reply'
            if split and re.search('ですか|ますか|ですよね|[?？]',t) and '?' not in new.split('|')[0]:issue='missing question'
            if not v['correct'] and not issue:issue='uncertain'
            if v['reply'].strip() and not v['first'].strip():issue='empty first turn'
            if issue:
                event['decision']=issue
                event['blocked_by']='focused validation'
            else:
                if finishing.oversize(old):done[k]['shortened']=True
                done[k].update(en=new,artifact=False)
                event['decision']='changed'
        except (ValueError,KeyError,RuntimeError,TypeError,OSError) as exc:
            event.update(decision='error',detail=str(exc)[:120])
        history[k]=event
        done[k]['focused']=event
        log(f"Focused review | {i} | {event['decision']}")
        save()
