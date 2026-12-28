"""Short-time spectral analysis for gap triage. No network or new packages."""
import numpy as np

def frames(x):
    return np.lib.stride_tricks.sliding_window_view(x,512)[::160]

def rank(x):
    if len(x)<1600 or np.max(np.abs(x))<.001:return 0.,False
    f=frames(x)[::2]
    rms=np.sqrt(np.mean(f*f,axis=1))
    spec=np.abs(np.fft.rfft(f*np.hanning(512),axis=1))[:,3:125]
    bands=spec.reshape(len(f),-1,2).sum(axis=2)
    bands/=np.maximum(1e-7,bands.sum(axis=1,keepdims=True))
    onset=np.maximum(0,np.diff(bands,axis=0)).sum(axis=1)
    voiced=(rms[1:]>.0006)&(bands[1:,:32].sum(axis=1)>.28)
    if voiced.sum()<8:return 0.,False
    change=onset[voiced]
    score=float(np.percentile(change,75)*min(1.,len(change)/45))
    overlap=bool(np.percentile(rms,90)>max(.008,3.5*np.percentile(rms,30)))
    return score,overlap

def soften(x):
    # Compress strong narrow spectral peaks while preserving the phase.
    win=np.sqrt(np.hanning(512))
    raw=np.pad(x,(512,512))
    z=np.fft.rfft(frames(raw)*win,axis=1)
    mag=np.abs(z)
    floor=np.percentile(mag[:,4:115],75,axis=1,keepdims=True)
    cap=np.maximum(.015,2.5*floor)
    scale=np.minimum(1.,(cap/np.maximum(1e-6,mag))**.65)
    scale[:,0:3]*=.15
    scale[:,150:]*=.35
    y=np.fft.irfft(z*scale,axis=1)*win
    out=np.zeros(len(raw));weight=np.zeros(len(raw))
    for i,frame in enumerate(y):
        k=160*i
        out[k:k+512]+=frame
        weight[k:k+512]+=win*win
    out=(out/np.maximum(weight,.001))[512:512+len(x)]
    return (out*min(6.,.93/max(.001,np.max(np.abs(out))))).astype('float32')

def plausible(x,score):
    if score<.045:return False
    try:
        from faster_whisper.vad import VadOptions,get_speech_timestamps
        scaled=(x*min(8.,.92/max(.001,float(np.max(np.abs(x)))))).astype('float32')
        spans=get_speech_timestamps(scaled,VadOptions(threshold=.20,min_speech_duration_ms=120,speech_pad_ms=80),sampling_rate=16000)
        return bool(spans) or score>=.32
    except (ImportError,AttributeError,TypeError,ValueError,RuntimeError,OSError):
        return True
