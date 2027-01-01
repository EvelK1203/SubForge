import json, os, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch, Mock
import numpy as np
import deep_whisper as dw
import library_cache as cache
import local
import model_compare as mc
import speech_worker


def segment(text='ちょっと待って',start=1):
    return NS(text=text,words=[NS(start=start,end=start+1,probability=.93)],
              avg_logprob=-.25,compression_ratio=1.2,no_speech_prob=.12)


class Recovery(unittest.TestCase):
    def check_scan(self,passes,seconds=8):
        model=Mock()
        model.transcribe.side_effect=[(p,None) for p in passes]
        events=[]
        result=dw.scan([],np.ones(16000*seconds,dtype='float32')*.01,4153000,3,model,
                       lambda *x:events.append(x),lambda x:None,lambda x:x)
        return result,events

    def test_timing_and_dedup(self):
        x,events=self.check_scan([[segment()]]*3)
        self.assertEqual(len(x),1)
        self.assertEqual(dw.interval(x[0]),(4154000,4155000))
        self.assertEqual(events[-1][-1]['added'],1)

    def test_conservative(self):
        x,events=self.check_scan([[],[segment()],[segment()]])
        self.assertFalse(x)
        self.assertIn('whisper review only',[e[0] for e in events])
        for t in ('おやすみなさい','ご視聴ありがとうございました','ああああ','はいはいはい'):
            self.assertFalse(self.check_scan([[segment(t)]]*3)[0])
        self.assertFalse(self.check_scan([[segment()],[segment(start=4)],[]])[0])
        self.assertFalse(self.check_scan([[segment(start=2+pad)] for pad in [0,0,0]+[.45,.95,1.45]*2],24)[0])

    def test_silence_and_gaps(self):
        m=Mock()
        dw.scan([],np.zeros(160000),0,5,m,Mock(),Mock())
        m.transcribe.assert_not_called()
        self.assertEqual(list(dw.windows([dict(start=1,end=8)],0,14000,5)),[(8000,14000,8000,14000)])
        self.assertEqual(len(list(dw.windows([],4153000,4709000,20))),70)

    def test_cache_and_worker(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.mp4'
            p.touch()
            args=(0,'large-v3',556)
            a=dict(start=4153,profile='Ultimate Accuracy')
            b=dict(a,deep_whisper=True)
            self.assertNotEqual(cache.identity(p,a,*args),cache.identity(p,b,*args))
            key=cache.primary_identity(p,a,*args)
            self.assertEqual(key,cache.primary_identity(p,b,*args))
            calls=[]
            def stage(folder,name,*args):
                calls.append(name)
                (folder/(name+'.json')).write_text('[]')
                return True
            with patch.object(cache,'primary_data',return_value=[[],{}]),patch.object(speech_worker,'run',stage):
                speech_worker.recognize(np.zeros(16000),0,'cpu',b,Mock(),Mock(),key)
            self.assertEqual(calls,['secondary','whisper'])


class Compare(unittest.TestCase):
    def test_failure_and_resume(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,LOCALAPPDATA=d):
            p=Path(d)/'test.ja.srt'
            ref=Path(d)/'en.srt'
            p.write_text(local.srt([(0,3000,'ちょっと待って')]),encoding='utf8')
            ref.write_text(local.srt([(50,2350,'<script>'),(5000,7000,'Extra')]),encoding='utf8')
            calls=[]
            def api(path,payload=None):
                if path=='tags':return dict(models=[dict(name=n) for n in ('bad','a','b')]+[dict(name='cloud',remote_host='remote')])
                if path=='ps':return dict(models=[])
                if payload['model']=='bad':raise RuntimeError('Model failed')
                if not payload['messages']:return {}
                calls.append(payload['model'])
                return dict(message=dict(content=json.dumps({'1':dict(en='Hold on.',unsure=False,artifact=False)})))
            with patch.object(local,'api',api),patch.object(mc,'sample'):
                out=mc.run(p,ref,['bad','a','b'],Mock())
                self.assertEqual(len(list(out.glob('*.en.srt'))),2,(out/'Comparison.log').read_text())
                report=(out/'Comparison.html').read_text()
                self.assertIn('&lt;script&gt;',report)
                self.assertIn('Extra',report)
                self.assertIn('Model failed',report)
                self.assertEqual(set(calls),{'a','b'})
                calls.clear()
                newer=mc.run(p,ref,['a'],Mock())
                self.assertFalse(calls)
                self.assertNotEqual(newer,out)
                mc.run(p,ref,['a'],Mock(),fresh=True)
                self.assertTrue(calls)

class Preview(unittest.TestCase):
    def test_empty_and_nonempty_preview(self):
        import detection,sys
        from types import ModuleType
        import types
        models=ModuleType('faster_whisper')
        models.WhisperModel=Mock()
        mods={'faster_whisper':models,'ctranslate2':types.SimpleNamespace(get_cuda_device_count=lambda:0),
              'imageio_ffmpeg':types.SimpleNamespace(get_ffmpeg_exe=lambda:'ffmpeg')}
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,LOCALAPPDATA=d),patch.dict(sys.modules,mods):
            p=Path(d)/'video.mp4'
            p.touch()
            settings=dict(profile='Ultimate Accuracy',deep_whisper=True,only=True,start=4153,
                          level=70,gap=20,bypass=False,recover=True,cache=False)
            target=Path(d)/'preview.ja.srt'
            hit=dict(start=4154,end=4155,text='ちょっと待って',extra=True,aligned=True,
                     evidence='whisper original + compressed',no_speech_prob=.1,
                     compression_ratio=1.2,avg_logprob=-.3)
            def run():
                return detection.transcribe([(p,[('ja',target)])],0,556,'large-v3',settings,Mock())
            with patch.object(detection,'decode',return_value=np.zeros(48000)),patch.object(speech_worker,'recognize',side_effect=[[],[hit]]):
                self.assertEqual(run(),{p})
                self.assertFalse(target.exists())
                self.assertEqual(run(),set())
                self.assertEqual(local.parse(target),[(4154000,4155000,hit['text'])])
                self.assertEqual(len(list(Path(d).rglob('*.whisper.ja.srt'))),1)
