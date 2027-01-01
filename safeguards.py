"""Local translation safeguards and resource policy. No model downloads."""
from functools import lru_cache
import ctypes,time
import os
import re
import unicodedata

LARGE='qwen4:35b-a3b'
SMALL='qwen3:14b'
REVIEW='gemma3:12b'
MIN_FREE=15*1024  # MiB, conservative floor above the observed ~14 GiB increase.
STYLE=""" Write spoken English with natural contractions and idioms. Match politeness, emotion and register without exaggeration. Preserve the speaker and listener. Use adjacent turns to resolve fragments, never to supply new facts. Translate everyday Japanese expressions into English. Do not guess a name, brand, meme or cultural reference from a sound-alike. When a reading is garbled translate only defensible meaning, or return [unclear] if none."""

@lru_cache(maxsize=8192)
def source_risk(text):
    t=unicodedata.normalize('NFKC',text)
    if re.search(r'�|[\x00-\x08]|(?:[?？□]\s*){3,}',t):
        return 'damaged source'
    # Flag unlikely verb runs and fragmented loanwords, never discard on
    # morphology alone. Janome is bundled for the existing speech pipeline.
    import agreement
    words=list(agreement.tokenizer().tokenize(t))
    for a,b,c in zip(words,words[1:],words[2:]):
        if (all(x.part_of_speech.startswith('動詞') for x in (a,b,c))
                and b.infl_form.startswith('命令')):
            return 'suspect word boundary'
        if (all(re.fullmatch('[ァ-ヺー]+',x.surface) for x in (a,b))
                and (c.surface=='目' or c.surface=='する')):
            return 'suspect word boundary'
    if (any(w.node_type=='UNKNOWN' and re.fullmatch('[ァ-ヺー]{3,}',w.surface) for w in words)
            and re.search(r'[一-鿿][ぁ-ん][一-鿿]{2,}な',t)):
        return 'mixed reading'
    return ''

def unsupported(ja,en,locks):
    if re.search(r'\[unclear\]',en,re.I):return ''
    source=unicodedata.normalize('NFKC',ja).casefold()
    if re.search(r'\b(?:Mr|Mrs|Ms|Miss)\.?\s+[A-Z][a-z]+',en) and re.fullmatch(r'(?:奥さん|奥様|先生|課長)(?:どうも)?(?:ありがとう(?:ございます)?|こんにちは|こんばんは)?[！!。、 ]*',ja):
        if not any(k in ja and str(v).casefold() in en.casefold() for k,v in locks.items()):
            return 'unsupported title'
    if re.search(r'\bphilosoph(?:er|y)\b',en,re.I) and (re.search('哲学(?:君|さん|くん)',ja) or '哲学' not in ja):
        return 'unverified literal name'
    for pattern,japanese in ((r'\bskibidi\b','スキビディ'),(r'\bski(?:ing| trip| resort| slopes?)?\b','スキー'),
                             (r'\bpart[- ]time job\b','バイト|パート'),(r'\bchenpo\b','チェンポ')):
        if re.search(pattern,en,re.I) and not any(k in ja and re.search(pattern,str(v),re.I) for k,v in locks.items()) and not re.search(japanese,source) and not re.search(pattern,source,re.I):
            return 'unsupported reference'
    # Require source support for conspicuous invented titles. Ignore ordinary
    # sentence-initial capitalization and registered spellings.
    known=' '.join(str(v) for k,v in locks.items() if k in ja).casefold()
    for name in re.findall(r"(?<![\w'])\b[A-Z][a-z]{2,}(?: [A-Z][a-z]{2,})+\b",en):
        if name.casefold() in known or name.casefold() in source:continue
        if not re.search('[ァ-ヺ]{2,}|[一-鿿]{2,}',ja) or source_risk(ja):
            if not re.fullmatch(r'(?:Thank You|Good (?:Night|Morning|Evening)|Oh God|New Year|Merry Christmas)',name):
                return 'unverified title'
    return ''

def revision(ja,old,new,locks):
    if new==old:return ''
    if '[unclear]' in old.lower():return 'requires independent confirmation'
    reason=unsupported(ja,new,locks)
    if reason:return reason
    if source_risk(ja):return 'uncertain source'
    # Disallow new unexplained capitalized names inside a sentence in review.
    known=(old+' '+ja+' '+' '.join(str(v) for k,v in locks.items() if k in ja)).casefold()
    for word in re.findall(r"(?<=[a-z,] )[A-Z][a-z]{2,}\b",new):
        if word.casefold() not in known and word not in ('God','Mom','Dad','Sir','Miss','Mr','Mrs','Doctor','Professor','Japanese','English','Japan','Tokyo','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'):
            return 'new proper noun'
    return ''

def available():
    if os.name=='nt':
        buf=(ctypes.c_uint64*8)()
        buf[0]=ctypes.sizeof(buf)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(buf)):
            return buf[2]//1048576
    return None

def local_tags(api):
    return {m['name'] for m in api('tags')['models'] if not m.get('remote_host') and
            not m.get('remote_model') and 'cloud' not in m['name'].lower()}

def choose(api,model,reviewer,enabled,log,load=False):
    """A preflight check never loads weights. Compare runs use their exact tags."""
    def warm(tag):
        api('chat',dict(model=tag,messages=[],stream=False,keep_alive='5m',options=dict(num_ctx=8192)))
    # Normal tags were validated by ready() before transcription.
    if model!=LARGE:
        if load:warm(model)
        return model
    tags=local_tags(api)
    free=available() if load else None
    if free is not None:log(f'Memory | {free} MiB available before {model}')
    reason=''
    if model not in tags:reason='missing local model'
    elif model==LARGE and enabled and free is not None and free<MIN_FREE:
        if not any(model in (m.get('name'),m.get('model')) for m in api('ps')['models']):
            if free>=MIN_FREE-1024:
                log('Memory near threshold | checking again in 3 seconds')
                time.sleep(3)
                retry=available()
                if retry is not None:free=retry
                log(f'Memory recheck | {free} MiB available')
            if free<MIN_FREE:reason=f'limited free RAM ({free} MiB, threshold {MIN_FREE} MiB)'
    if not reason and load:
        try:warm(model)
        except (RuntimeError,OSError,ValueError) as exc:
            if not enabled or model!=LARGE:raise
            reason=str(exc)
    if not reason:return model
    if not (enabled and model==LARGE and SMALL in tags and reviewer!=SMALL):
        raise RuntimeError(f'{model} | {reason}. Check local models, reviewer and available RAM.')
    log(f'Fallback | {model} -> {SMALL} | {reason}')
    if load:warm(SMALL)
    return SMALL

def inspect(rows,done,locks,log):
    for i,(_,_,ja) in enumerate(rows,1):
        item=done[str(i)]
        reason=unsupported(ja,item['en'],locks)
        if reason:
            item.update(guard=reason,blocked_text=item['en'],en='[unclear]',unsure=True,retry=reason)
            log(f'Guard | cue {i} | {reason}')
        elif source_risk(ja):
            item['unsure']=True

def withhold(item,draft):
    if '[unclear]' not in draft.lower():
        item.update(guard='unverified draft',blocked_text=draft,en='[unclear]',unsure=True,retry='unverified draft')

def validate(api,model,ja,draft,locks):
    """Verify a suspect draft without giving the judge a choice of guesses."""
    import recovery
    issue=unsupported(ja,draft,locks)
    if issue:return dict(supported=False,reason=issue)
    try:
        result=recovery.ask(api,model,
            'Audit only the supplied Japanese and English. The Japanese may be a corrupted transcript. '
            'Set supported=true only when every specific claim in the draft follows from clear words in this cue. '
            'Set ambiguous=true for broken wording, uncertain transliterations or guessed objects. '
            'Reject invented intent, actions, titles, people or slang. Do not propose another translation.',
            dict(japanese=ja,english=draft),dict(supported='boolean',ambiguous='boolean',reason='string'))
        result['supported']=result['supported'] and not result['ambiguous']
        result['reason']=result['reason'][:180]
        return result
    except (ValueError,RuntimeError,OSError,KeyError,TypeError) as exc:
        return dict(supported=False,reason='verification unavailable: '+str(exc)[:120])
