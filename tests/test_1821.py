import unittest, json
from unittest.mock import patch,Mock
import numpy as np
import dialogue_recovery as dr
import film_context as fc
import second_opinion as opinion
import editorial,readings

class Dialogue(unittest.TestCase):
    def restore(self,voice=True,bad='',text='明日は出かけます'):
        modes=[]
        def stub(model,clip,lo,mode,record,short):
            modes.append(mode)
            return [dict(start=11,end=12,text='全然違います' if bad==mode else text,
               mode=mode,no_speech_prob=.03,avg_logprob=-.22,compression_ratio=1.)]
        with patch.object(dr,'plan',return_value=[(10800,12400,'quiet')]),patch.object(dr.dw,'recognize',stub):
            out=dr.run([],[],[[10900,12100]] if voice else [],np.ones(64000,dtype='float32')*.03,10000,None,Mock(),Mock(),False)
        return out,modes
    def test_gap(self):
        out,modes=self.restore()
        self.assertEqual(dr.interval(out[0]),(11000,12000))
        self.assertEqual(len(modes),2)
    def test_unsupported(self):
        self.assertFalse(self.restore(bad='detail focus')[0])
        self.assertFalse(self.restore(text='ご視聴ありがとうございました')[0])
    def test_no_vad(self):
        self.assertFalse(self.restore(False,'detail verification')[0])
        out,modes=self.restore(False)
        self.assertEqual((len(out),len(modes)),(1,3))
    def test_overlap(self):
        existing=[dict(start=1,end=2,text='先に行くね',aligned=True)]
        x=dict(a=1650,b=2950,method='detail original',ns=.01,lp=-.2,cr=1.,
               aligned=True,boundary=False,text='ちょっと待って')
        pool=[x,dict(x,method='detail focus'),dict(x,method='Kotoba',aligned=False)]
        self.assertEqual(dr.add_turns(existing,pool[:2],[x],Mock())[1],0)
        out,n=dr.add_turns(existing,pool,[x],Mock())
        self.assertEqual(n,1)
        self.assertEqual(len(readings.segments(out[0]['text'])),2)
        self.assertEqual(existing[0]['end'],2)
        self.assertEqual(dr.interval(out[0]),(1000,2950))
    def test_silence_and_preview(self):
        raw=np.zeros(60000)
        self.assertEqual(dr.plan([],[],[],raw,0),[])
        self.assertIsNone(dr.credits([],raw,0,False))
    def test_credits(self):
        rows=[dict(start=n*2,end=n*2+1) for n in range(11)]+[dict(start=1130+n*4,end=1132+n*4) for n in range(10)]
        raw=np.zeros(1200*16000,dtype='float32')
        self.assertIsNone(dr.credits(rows,raw,0,True))
        raw[-70*16000:]=np.tile(np.repeat([.10,.02],4000),140)
        self.assertIsNone(dr.credits(rows,raw,0,False))
        self.assertEqual(dr.credits(rows,raw,0,True),1130000)
    def test_review(self):
        self.assertTrue(fc.fragment("You're worried, and you're."))
        self.assertFalse(fc.fragment("It's been a while."))
        self.assertFalse(fc.fragment("You know who I am."))
        self.assertEqual(editorial.priority(['incomplete sentence']),'review')
        self.assertTrue(fc.situation('店員さんお気に入り','ほんまありがとう 店員さんお気に入り',{}))
        self.assertFalse(fc.situation('お気に入りの本','本です',{}))
    def judge(self,fail):
        options=[]
        def api(path,payload=None):
            if path=='ps':return dict(models=[])
            if not payload['messages']:return {}
            options.append(payload['options']['num_predict'])
            if fail or len(options)==1:return dict(done_reason='length')
            return dict(message=dict(content=json.dumps(dict(prefer_B=False,reason='keep',category='style'))))
        state={'done':{'1':dict(en='See you soon.')},'dual':{'1':dict(original='See you soon.',candidate='See you later.',why=['speech'])}}
        stats={}
        opinion.run([(0,2000,'また会おう')],set(),{},{},state,api,Mock(),Mock(),stats,contextual=True)
        self.assertEqual(options,[180,512])
        self.assertEqual(stats['dual']['token_retries'],1)
        self.assertEqual(state['done']['1']['en'],'See you soon.')
        return state['dual']['1']['decision']
    def test_retry_success(self):self.assertEqual(self.judge(False),'kept')
    def test_retry_exhausted(self):self.assertEqual(self.judge(True),'error')
