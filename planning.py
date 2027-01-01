"""Read-only preflight descriptions and rough wall-time estimates."""
import math
import profiles


def settings(s,export,dialogue,second,embed,japanese,default,movies):
    def yn(v):return 'on' if v else 'off'
    def options(pairs):return '  •  '.join(f'{label} {yn(value)}' for label,value in pairs)
    lines=[]
    only=s.get('only') or s.get('compare')
    if movies:
        lines.extend([
            f"Speech sensitivity {s.get('level',70)}  •  gap {s.get('gap',20)} s  •  save Japanese SRT {yn(s.get('only') or s.get('save_ja'))}",
            options([('Bypass VAD',s.get('bypass')),('Rescan',s.get('recover')),('Limit Kotoba',s.get('adaptive')),('Enhanced recovery',s.get('whisper'))]),
            options([('AI denoising',s.get('ai')),('Whisper recovery',s.get('deep_whisper')),('Extra unconfirmed pass',s.get('retry_unconfirmed'))]),
            options([('Timing support',s.get('timing_support')),('Short phrases',s.get('short_whispers')),('Save unconfirmed',s.get('whisper_review'))]),
            options([('Speech cache',s.get('cache',True)),('Force new recognition',s.get('fresh'))])])
    if not only:
        lines.append('Primary '+s.get('translation_model','qwen3:14b')+'  •  Reviewer '+(s.get('reviewer','gemma3:12b') if s.get('dual') else 'off'))
        if s.get('translation_model')=='qwen4:35b-a3b':lines.append('Qwen3 fallback '+yn(s.get('fallback',True)))
        if movies and s.get('profile')==profiles.ULTIMATE:
            lines.append(options([('Suspicious audio',s.get('target_audio')),('Unresolved audio retry',s.get('retry_audio')),('Quiet scan',s.get('quiet_scan'))]))
            lines.append('Audio window limit per pass '+str(s.get('audio_limit',60) or 'unlimited'))
        lines.extend([options([('Dialogue only',dialogue),('Recheck uncertain',second),('Review recovered',s.get('recheck',True))]),
                      options([('Detect names',s.get('auto',True)),('Reconcile names',s.get('reconcile')),('Text repair',s.get('check_text'))]),
                      options([('Extend timing',s.get('adjust',True)),('Review reports',export),('Dashboard',s.get('show_batch')),('Open folder',s.get('open'))])])
        if embed:lines.append(options([('Embed Japanese',japanese),('English default',default)]))
        if s.get('burn'):lines.append('Hardcode • '+'  •  '.join(f'{k} {v}' for k,v in s['burn'].items()))
    return lines


def estimate(s,span=0,recognize=False,translate=False,cues=None):
    """Reference rates for a 2 h, ~360-cue GPU job. Seconds in and out."""
    ratio=span/7200
    total=0
    if recognize:
        cost={profiles.STANDARD:450,profiles.ENHANCED:750,profiles.MAXIMUM:1350,
              profiles.ULTIMATE:1800}.get(s.get('profile'),450)
        total+=ratio*(cost+300*bool(s.get('ai'))+900*bool(s.get('deep_whisper'))+
                      300*bool(s.get('retry_unconfirmed')))+15
    if translate:
        if cues is None:
            total+=ratio*(330*bool(s.get('quiet_scan'))+50*bool(s.get('target_audio'))+45*bool(s.get('retry_audio')))
        large=s.get('translation_model','').startswith('qwen4')
        rate=1.25 if large else .57
        if s.get('dual'):rate*=1.48
        total+=(cues if cues is not None else ratio*360)*rate+(28 if large else 14)
    return total


def window(seconds):
    def label(value):
        h,m=divmod(max(1,math.ceil(value/60)),60)
        return f'{h}h {m:02}m' if h else f'{m} min'
    return f'{label(seconds*.75)} to {label(seconds*1.4)}'
