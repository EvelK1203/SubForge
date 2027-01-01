import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import numpy as np
import speech_consensus as sc, replay_speech, speech_worker, library_cache, profiles

def emit(pool,mode='original',text='明日は晴れます',a=1200,b=2300,lp=-.31):
    sc.collect(pool,'whisper candidate',a,b,dict(mode=mode,text=text,avg_logprob=lp,
               no_speech_prob=.10,compression_ratio=1.05))

class Consensus(unittest.TestCase):
    def setUp(self):
        self.pool=[]
        self.voice=[(900,2600)]
    def run_pool(self,rows=None):
        return sc.combine(rows or [],self.pool,self.voice,0,8000,Mock(),Mock())
    def test_two_clean_fresh_windows(self):
        emit(self.pool,'gap retry')
        emit(self.pool,'gap shifted')
        self.assertEqual(len(self.run_pool()),1)
        self.voice=[]
        self.assertEqual(self.run_pool(),[])
    def test_same_pass_not_independent(self):
        for _ in range(6):emit(self.pool)
        self.assertFalse(self.run_pool())
    def test_boundary_alone(self):
        for name in sc.RAW:sc.collect(self.pool,name+' outside core',1000,2500,'明日は晴れます')
        self.assertFalse(self.run_pool())
        self.assertTrue(sc.retry_targets(self.pool,[],[],[],0,9000))
    def test_no_overlap(self):
        for name in ['quiet','original','denoised']:emit(self.pool,name)
        keep=[dict(start=2,end=3,text='そのまま')]
        self.assertEqual(self.run_pool(keep),keep)
        self.assertEqual(len(self.run_pool()),1)
    def test_loop_and_stock(self):
        for text in ('ご視聴ありがとうございました','おやすみなさい','んーんーんー','はぁぁぁ'):
            for name in ['quiet','original','denoised']:emit(self.pool,name,text)
        self.assertEqual(self.run_pool(),[])
    def test_weak_retry(self):
        for name in ['gap retry','gap shifted']:emit(self.pool,name,lp=-.8)
        self.assertFalse(self.run_pool())
    def test_different_meaning(self):
        self.assertFalse(sc.similar('これは絶対しないで','これは絶対してね'))
        self.assertFalse(sc.similar('あと20分で到着します','あと10分で到着します'))
        self.assertTrue(sc.similar('ちょっと待ってください','ちょっと待ってくださいね'))
    def test_no_confidence_override(self):
        emit(self.pool,'original')
        for mode in ['compressed','denoised']:emit(self.pool,mode,'明日は晴れません')
        self.assertFalse(self.run_pool())
    def test_two_attempts_when_empty(self):
        def fake(model,clip,start,mode,record,short):return []
        with patch('speech_consensus.gap_voice',return_value=[(2000,2800)]),patch('deep_whisper.recognize',side_effect=fake) as calls:
            sc.recover([],[],[],np.full(80000,.03),0,None,Mock(),Mock())
            self.assertEqual([x.args[3] for x in calls.call_args_list],['gap retry','gap shifted'])
    def test_replay_preserves_source(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'sample.jsonl'
            for mode in ['original','compressed','denoised']:emit(self.pool,mode)
            lines=[]
            def record(t,d,a=0,b=8000):
                lines.append(json.dumps(dict(event=t,detail=d,start=replay_speech.stamp(a),end=replay_speech.stamp(b))))
            record('source',{})
            record('cached evidence',dict(readings=self.pool,voice=self.voice))
            record('primary candidate',dict(start=4,end=6,text='別の文'),4000,6000)
            original='\n'.join(lines).encode()
            path.write_bytes(original)
            output=replay_speech.replay(path,Mock())
            self.assertIn('明日は晴れます',(output/'proposed.ja.srt').read_text(encoding='utf-8-sig'))
            self.assertEqual(path.read_bytes(),original)
            self.assertNotEqual(output,replay_speech.replay(path,Mock()))
    def test_cache_and_worker(self):
        for mode in ['original','compressed','denoised']:emit(self.pool,mode)
        s=dict(profile=profiles.ULTIMATE,deep_whisper=True,retry_unconfirmed=True)
        def stage(folder,name,*args):
            if name=='primary':self.fail('expected primary cache hit')
            if name=='whisper':
                self.assertEqual(json.loads((folder/'readings.json').read_text())[0],self.pool)
            (folder/(name+'.json')).write_text('[]')
            return True
        with patch.object(library_cache,'primary_data',return_value=[[],{},self.pool,self.voice]),patch.object(speech_worker,'run',stage):
            speech_worker.recognize(np.zeros(80000),0,'cpu',s,Mock(),Mock(),['cache'])

    def test_voice_only_budget(self):
        for i in range(12):
            for mode in ('quiet','Kotoba'):
                sc.collect(self.pool,mode+' outside core',1000*i,1000*i+600,'明日は晴れます')
        targets=sc.retry_targets(self.pool,[],[],[(14000,15300)],0,20000)
        self.assertIn((14000,15300),targets)
        self.assertLessEqual(len(targets),8)
    def test_vad_mock_offset_and_existing_speech(self):
        import types,sys
        module=types.ModuleType('faster_whisper.vad')
        module.VadOptions=lambda **kw:kw
        module.get_speech_timestamps=lambda audio,opts:[dict(start=1600,end=6400),dict(start=9600,end=14400)]
        with patch.dict(sys.modules,{'faster_whisper.vad':module}):
            spans=sc.gap_voice(np.ones(16000),5000,[dict(start=5.2,end=5.35)],Mock(),Mock())
        self.assertEqual(spans,[(5600,5900)])
    def test_detector_failure_keeps_evidence(self):
        for mode in ('original','denoised','compressed'):emit(self.pool,mode)
        with patch('speech_consensus.gap_voice',side_effect=RuntimeError('unavailable')):
            result=sc.recover([],self.pool,self.voice,np.zeros(80000),0,None,Mock(),Mock())
        self.assertEqual(len(result),1)
