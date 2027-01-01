import unittest
from unittest.mock import Mock,patch
import numpy as np
import safeguards as s, second_opinion as op, deep_whisper as dw, targeted

class Safety(unittest.TestCase):
    def test_bad_source(self):
        lines=['ますますスキブラ目になってる','バイトロットする勇気もないんでしょ','死ぬれよれが好き','この消え立派なチェンポの']
        rows=[(i*3000,i*3000+2000,t) for i,t in enumerate(lines)]
        self.assertEqual(len(targeted.select(rows,{})),4)
        self.assertFalse(s.source_risk('お口に合えば'))
        self.assertFalse(s.unsupported('スキーが好き','I love skiing.',{}))
        d={'1':dict(en='It feels like a ski trip.')}
        s.inspect(rows[:1],d,{},Mock())
        self.assertEqual(d['1']['en'],'[unclear]')
    def test_review(self):
        self.assertTrue(op.screen({},1,dict(target='何ですか'),'What?','Skibidi Toilet?',{}))
        self.assertTrue(s.revision('知らない','[unclear]',"I know.",{}))
        self.assertTrue(s.revision('待って','Hold on.','Wait for Derek.',{}))
        self.assertFalse(s.revision('デレクを待って','Hold on.','Wait for Derek.',{'デレク':'Derek'}))
        self.assertFalse(s.revision('本当ですか','Is that true?','Really?',{}))
    def test_fallback(self):
        installed=[dict(name=s.LARGE),dict(name=s.SMALL)]
        def api(path,data=None):
            if path=='tags':return dict(models=installed)
            if path=='ps':return dict(models=[])
            if data['model']==s.LARGE:raise RuntimeError('out of memory')
        with patch.object(s,'available',return_value=20000):
            self.assertEqual(s.choose(api,s.LARGE,s.REVIEW,True,Mock(),True),s.SMALL)
            with self.assertRaises(RuntimeError):s.choose(api,s.LARGE,s.REVIEW,False,Mock(),True)
        with patch.object(s,'available',return_value=3000):
            self.assertEqual(s.choose(api,s.LARGE,s.REVIEW,True,Mock(),True),s.SMALL)
            with self.assertRaises(RuntimeError):s.choose(api,s.LARGE,s.SMALL,True,Mock(),True)
            installed[1]['remote_host']='remote'
            with self.assertRaises(RuntimeError):s.choose(api,s.LARGE,s.REVIEW,True,Mock(),True)
    def test_new_raw_window(self):
        x=dict(start=6.9,end=7.9,text='待ってください',avg_logprob=-.2,mode='compressed')
        for retry in ([],[x]):
            with patch.object(dw,'recognize',side_effect=[[],[x],[x],retry,[],[],[]]):
                rows=dw.scan([],np.ones(16000*16,dtype='float32')*.02,0,5,None,Mock(),Mock(),lambda a:a,True)
                self.assertEqual(len(rows),len(retry))
