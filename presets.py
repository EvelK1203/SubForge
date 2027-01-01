"""User-facing profile names mapped to the existing speech pipeline IDs."""
import profiles as pf
from safeguards import SMALL,LARGE,REVIEW

LABELS={pf.STANDARD:'Fast',pf.ENHANCED:'Balanced',pf.MAXIMUM:'Maximum Accuracy',pf.ULTIMATE:'Ultimate Accuracy'}
BY_LABEL={v:k for k,v in LABELS.items()}
TEMPORARY=('offset','duration','only')

def options(profile):
    dual=profile in pf.DUAL
    ultimate=profile==pf.ULTIMATE
    level,gap={pf.STANDARD:(50,'30'),pf.ENHANCED:(65,'25'),pf.MAXIMUM:(70,'20'),pf.ULTIMATE:(70,'20')}[profile]
    return dict(translator=LARGE if ultimate else SMALL,reviewer=REVIEW,dual_review=dual,
                level=level,gap=gap,adaptive=False,bypass=False,recover=True,whisper=dual,
                ai=ultimate,deep=ultimate,deeper=ultimate,timing_support=ultimate,
                short_whispers=ultimate,whisper_review=ultimate,target_audio=ultimate,
                retry_audio=ultimate,quiet_scan_on=ultimate,audio_limit='0' if ultimate else '60',
                fallback=ultimate,cache_on=True,second=profile!=pf.STANDARD,
                recheck=profile!=pf.STANDARD,auto=True,adjust=True,dialogue=False,
                check_text=ultimate,reconcile=ultimate)

def snapshot(values,kotoba):
    data={k:v for k,v in values.items() if k not in TEMPORARY}
    data['kotoba']=kotoba
    return data

def custom(values,kotoba):
    return bool(kotoba or any(values.get(k)!=v for k,v in options(values['profile']).items()))
