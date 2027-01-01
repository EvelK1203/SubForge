"""Preserve open sentences through final English punctuation and wrapping."""
import re
import continuity
import context_checks as cc
import editorial
import finishing
import sentence_links

def balance(left, right, durations):
    """Move a cut only within an approved sentence. Never change its words."""
    words = (left + ' ' + right).split()
    split = len(left.split())
    if min(split, len(words)-split) != 1 or len(words)<4:
        return left,right
    choices = []
    for cut in range(2,len(words)-1):
        parts = (' '.join(words[:cut]),' '.join(words[cut:]))
        if any(len(p)*1000>ms*21 or finishing.oversize(p) for p,ms in zip(parts,durations)):
            continue
        if words[cut][:1].isupper() and words[cut-1][:1].isupper():
            continue
        # Prefer a clause boundary over a dangling article, auxiliary or preposition.
        penalty = 10 if words[cut-1].lower() in {
            'a','the','an','to','of','on','in','for','and','or','with','would','could','should','will','can'
        } else 0
        if words[cut].lower() in ('on','off','up','down','out','away','back','over'):
            penalty += 12
        if words[cut].lower() in ('would','could','should','will','can'):
            penalty -= 3
        if words[cut-1].endswith(','):
            penalty -= 6
        rates = [1000*len(p)/ms for p,ms in zip(parts,durations)]
        choices.append((penalty+abs(rates[0]-rates[1])+abs(cut-split)*0.4,parts))
    return min(choices)[1] if choices else (left,right)

def plan(rows,done,meta,log,stats):
    layout = {}
    for i in range(1,len(rows)):
        if i in layout:
            continue
        first,second = done[str(i)],done[str(i+1)]
        a,b,_ = rows[i-1]
        c,d,_ = rows[i]
        left,right = (' '.join(item['en'].split()) for item in (first,second))
        ids=first.get('group_ids',[])
        if len(ids)>2:
            for k in ids:layout[k]=done[str(k)]['en']
            stats['protected multi-caption groups']+=1
            continue
        if second.get('group_ids') and ids!=second['group_ids']:continue
        if first.get('joined') or second.get('joined'):
            if not (first.get('joined') and second.get('joined')):
                continue
            pair = balance(left,right,(b-a,d-c))
            if pair != (left,right):
                stats['balanced sentence pairs']+=1
                log(f'Formatting | redistributed words | cues {i} and {i+1}')
        else:
            if (cc.WARNING.search(rows[i-1][2]) and cc.edge(rows,i,done,meta)
                    and re.match(r'(?i)^(?:that|which|who) (?:must|should|can|may|will) ',right)
                    and cc.NEG.search(right) and not left.endswith(('..','?','!'))):
                left=left.removesuffix('.')
                right=right[:1].lower()+right[1:]
                if left and not any(finishing.oversize(t) for t in (left,right)):
                    layout[i],layout[i+1]=left,right
                    stats['sentence punctuation fixes']+=1
                    log(f'Formatting | preserved warning | cues {i} and {i+1}')
                    continue
            # Preserve the translator's lower-case continuation, including a final question.
            if not (right[:1].islower() and left and left[-1].isalnum()
                    and right.endswith(('.', '?', '!')) and not re.search(r'[!?]|[.]\s',left)
                    and not re.search(r'[.!?]\s',right)
                    and continuity.candidate(rows,i,done,meta)
                    and not sentence_links.repeated(left,right)):
                continue
            pair = (left[:1].upper()+left[1:],right)
            if any(finishing.oversize(t) for t in pair):
                continue
            prior = tuple(sentence_links.polish(rows,done,k,t,editorial.polish)
                          for k,t in zip((i,i+1),pair))
            if prior != pair:
                stats['sentence punctuation fixes']+=1
                log(f'Formatting | preserved continuation | cues {i} and {i+1}')
        layout[i],layout[i+1] = pair
    return layout

def verify(actual,expected,protected):
    """Check the published file, allowing line wrapping but no content or timing drift."""
    def flat(t):
        return ' '.join(t.split())
    if len(actual)!=len(expected):
        raise ValueError('Exported subtitle count changed')
    index = {}
    for n,((a,b,t),(x,y,u)) in enumerate(zip(actual,expected),1):
        if (a,b,flat(t))!=(x,y,flat(u)):
            raise ValueError(f'Export mismatch at cue {n}')
        index[a]=(b,flat(t))
    for a,b,t in protected:
        if index.get(a)!=(b,flat(t)):
            raise ValueError(f'Sentence formatting changed at {a} ms')
