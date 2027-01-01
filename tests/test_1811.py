"""Offline tests using deterministic recognizer and Ollama responses."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch

import deep_whisper
import evidence
import local
import model_compare as mc
import movie_names
import recovery
import second_opinion as opinion


class Evidence(unittest.TestCase):
    def test_three_way(self):
        x=dict(engine='quiet',text='明日行きます',start=12.0,end=14.0,edge=False,aligned=True,
               no_speech_prob=.43,compression_ratio=.6,avg_logprob=-.55,window=9500)
        k=dict(x,engine='Kotoba',start=6.1,end=14.31,edge=True,aligned=False,
               no_speech_prob=.08,window=6100)
        o=dict(k,engine='offset',start=9.25,end=14.12,window=9250)
        self.assertTrue(evidence.corroborated(x,[k],[o]))
        for alt in (dict(o,end=14.5),dict(o,text='明日行きません'),dict(o,window=6100)):
            self.assertFalse(evidence.corroborated(x,[k],[alt]))
        self.assertFalse(evidence.corroborated(dict(x,aligned=False),[k],[o]))
        self.assertFalse(evidence.corroborated(x,[k],[]))
        self.assertFalse(evidence.review([x],[o]))
        self.assertEqual(evidence.review([x,x],[]),[x])

    def test_short(self):
        import numpy as np
        from types import SimpleNamespace as S
        m=Mock()
        word=S(start=1,end=2,probability=.93)
        s=S(text='待って',words=[word],avg_logprob=-.25,no_speech_prob=.1,compression_ratio=.8)
        m.transcribe.return_value=([s],None)
        def run(short):
            return deep_whisper.scan([],np.full(80000,.01),0,3,m,Mock(),Mock(),lambda x:x,short)
        self.assertFalse(run(False))
        self.assertEqual(len(run(True)),1)
        word.probability=.65
        self.assertFalse(run(True))

    def test_names(self):
        rows=[(1,2,'髙橋さん'),(3,4,'高橋さん'),(5,6,'高橋君'),(6,7,'橋本さん')]
        result=movie_names.reconcile(rows,{}, {},Mock())
        self.assertEqual(result[0][2],'高橋さん')
        self.assertEqual(result[3],rows[3])
        self.assertEqual(movie_names.reconcile(rows,{'髙橋':'A','高橋':'B'}, {},Mock()),rows)
        self.assertEqual(rows[0][2],'髙橋さん')

    def test_text(self):
        self.assertTrue(recovery.text_defect('Mrs. [Name], thank you.'))
        self.assertTrue(recovery.text_defect('Hello,先生'))
        self.assertFalse(recovery.text_defect('My name is May.'))
        self.assertFalse(recovery.text_defect('[unclear]'))

    def test_relisten(self):
        def reads(p,track,jobs,meta,log):
            meta[0].update(audio_windows=['明日行きます']*2,audio_consensus='明日行きます')
        rows=[(0,1500,'明日行きます')]
        done={'1':dict(en='[unclear]')}
        def run():
            return recovery.relisten(Path('file.mp4'),0,5,rows,done,{},lambda _:dict(models=[]),'m',Mock())
        with patch('targeted.recheck'),patch('recovery.rescue') as rescue:
            run()
            rescue.assert_not_called()
        with patch('targeted.recheck',reads),patch('recovery.rescue',return_value="I'll go tomorrow."):
            self.assertEqual(run()['1']['result'],'verified')
            self.assertTrue(done['1']['unsure'])


class Combinations(unittest.TestCase):
    def test_pairs(self):
        installed={n for pair in mc.PAIRS for n in pair}
        running=set()
        roles=[]
        def api(path,payload=None):
            if path in ('tags','ps'):
                return dict(models=[{'name':k,'digest':k} for k in (installed if path=='tags' else running)])
            name=payload['model']
            if path=='generate':
                running.discard(name)
                return {}
            running.add(name)
            self.assertEqual(len(running),1)
            if not payload.get('messages'):return {}
            required=payload['format']['required']
            if 'prefer_B' in required:
                roles.append(('judge',name))
                obj=dict(prefer_B=True,reason='question',category='question')
            elif 'confident' in required:
                roles.append(('review',name))
                obj=dict(en='Really?',confident=True)
            else:
                obj={'1':dict(en='Is that true?',unsure=True,artifact=False)}
            return dict(message=dict(content=json.dumps(obj)))
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,LOCALAPPDATA=d),patch.object(local,'api',api),patch.object(mc,'sample',lambda v:v.update(system_used_MiB=10)):
            src=Path(d)/'test.ja.srt'
            src.write_text(local.srt([(0,2500,'本当ですか')]),encoding='utf8')
            folder=mc.run(src,None,[],Mock(),fresh=True,paired=True)
            stats=json.loads((folder/'Performance.json').read_text())
            self.assertEqual(len(list(folder.glob('*.en.srt'))),3,stats)
            self.assertEqual(roles,[role for p,r in mc.PAIRS for role in [('review',r),('judge',p)]])
            self.assertFalse(running)
            for v in stats.values():
                self.assertEqual(v['baseline_MiB'],v['after_unload_MiB'])
                self.assertIn('primary_load_seconds',v)
            self.assertEqual(len(list(folder.glob('*-audit.json'))),3)
            with self.assertRaises(ValueError):opinion.check(api,'a','a')
            roles.clear()
            installed.discard('qwen3.5:9b')
            folder=mc.run(src,None,[],Mock(),fresh=True,paired=2)
            self.assertEqual(len(list(folder.glob('*.en.srt'))),2)
            self.assertEqual(roles,[role for p,r in mc.PAIRS[:2] for role in [('review',r),('judge',p)]])
