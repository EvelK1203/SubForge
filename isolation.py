"""Local GTCRN inference for 16 kHz mono. Download only on explicit preparation."""
import hashlib,os,sys
from pathlib import Path
import quality as qc
URL='https://github.com/k2-fsa/sherpa-onnx/releases/download/speech-enhancement-models/gtcrn_simple.onnx'
DIGEST='e77603ac0c23dac3227dd2d7135b3a585cbee2679048aecfa886657d3ae1b534'
def path():return qc.reports().parent/'Models'/'gtcrn_simple.onnx'
def ready():
    p=path()
    return p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==DIGEST

def disable_telemetry():
    import onnxruntime as ort
    ort.disable_telemetry_events()

class Denoise:
    def __init__(self):
        import onnxruntime as ort
        ort.disable_telemetry_events()
        if not ready():raise RuntimeError('Run Prepare Ultimate.cmd once online before using AI isolation.')
        opt=ort.SessionOptions()
        opt.intra_op_num_threads=1
        opt.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(path()),opt,providers=['CPUExecutionProvider'])
    def __call__(self,clip):
        import numpy as np
        n=len(clip)
        x=np.pad(clip,(256,256+(-n)%256))
        win=np.sqrt(.5-.5*np.cos(2*np.pi*np.arange(512)/512))
        y=np.zeros_like(x,dtype=np.float32)
        state={v.name:np.zeros(v.shape,np.float32) for v in self.session.get_inputs()[1:]}
        names=list(state)
        for i in range(0,len(x)-511,256):
            z=np.fft.rfft(x[i:i+512]*win).astype(np.complex64)
            state['mix']=z.view(np.float32).reshape(1,257,1,2)
            spec,*caches=self.session.run(None,state)
            state.update(zip(names,caches))
            y[i:i+512]+=np.fft.irfft(spec.reshape(257,2).view(np.complex64).reshape(-1))*win
        y=y[256:256+n]
        if not np.isfinite(y).all():raise ValueError('Invalid GTCRN result')
        peak=float(np.max(np.abs(y)))
        return y*min(6.,.94/max(.001,peak))

def prepare():
    import urllib.request,tempfile
    import numpy as np
    p=path()
    if not ready():
        p.parent.mkdir(parents=True,exist_ok=True)
        with urllib.request.urlopen(URL,timeout=90) as response:data=response.read(2000000)
        if hashlib.sha256(data).hexdigest()!=DIGEST:raise ValueError('Unexpected GTCRN model checksum. No changes made.')
        with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
            f.write(data)
        os.replace(f.name,p)
    assert len(Denoise()(np.zeros(16000,np.float32)))==16000
    print('Ultimate denoising ready:',p)
if __name__=='__main__':prepare()
