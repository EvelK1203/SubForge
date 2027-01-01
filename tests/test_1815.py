import json
import unittest

import continuity
import local
import profiles


class PairTests(unittest.TestCase):
    def setUp(self):
        self.rows=[(0,1860,'変なお願いをしてしまい'),(1860,2760,'すいません')]
        self.state={'done':{'1':dict(en="I'm sorry for making such a strange request.",unsure=False),
                            '2':dict(en="I'm sorry.",unsure=False)}}
        self.proposal=dict(repair=True,left="I'm sorry for making such",right="a strange request.")
        self.vote=dict(approve=True,reason='One apology')
        self.calls=[]
        self.metrics={}

    def api(self,path,payload=None):
        if path=='ps':return {'models':[]}
        if path=='generate':return {}
        name=payload['model']
        self.calls.append(name)
        reply=self.proposal if name=='primary' else self.vote
        if isinstance(reply,Exception):raise reply
        return {'message':{'content':json.dumps(reply)}}

    def review(self):
        return continuity.run(self.rows,self.state,{}, {},self.api,'primary','reviewer',
                              lambda:None,lambda _:None,self.metrics)

    def test_approve_and_resume(self):
        out=self.review()
        self.assertEqual(self.calls,['primary','reviewer'])
        self.assertEqual(self.review(),out)
        self.assertEqual(len(self.calls),2)
        self.assertNotIn('joined',self.state['done']['1'])
        exported,_,_=local.assemble(self.rows,out,set(),print,{}, {},True,2760,profiles.ULTIMATE)
        self.assertEqual(exported,[(0,1860,self.proposal['left']),(1860,2760,self.proposal['right'])])

    def test_reject_both(self):
        self.vote['approve']=False
        self.assertEqual(self.review(),self.state['done'])
        self.assertEqual(self.metrics['sentence_review']['decisions'],{'rejected':1})

    def test_technical_failure(self):
        for vote in [OSError('offline'),{},dict(approve='yes',reason='')]:
            self.setUp()
            self.vote=vote
            self.assertEqual(self.review(),self.state['done'])
            self.assertEqual(self.metrics['sentence_review']['decisions'],{'review unavailable':1})

    def test_unsafe_draft(self):
        for t in ['a strange request. Extra.', 'a strange request without you.', '4 requests.',
                  'a very long and very strange request.', '[unclear]', 'a | request.', 'sorry.']:
            self.setUp()
            self.proposal['right']=t
            self.assertEqual(self.review(),self.state['done'],t)
            self.assertEqual(self.calls,['primary'],t)

    def test_skip_turns_gaps_repetition(self):
        for y in ['はい','「お願い」','変なお願いをしてしまい','変なお願いをしてしまいました']:
            self.rows[1]=(1860,2760,y)
            self.assertFalse(continuity.candidate(self.rows,1,self.state['done'],{}))
        self.rows[1]=(5000,6500,'すいません')
        self.assertFalse(continuity.candidate(self.rows,1,self.state['done'],{}))

    def test_unclear(self):
        self.state['done']['1']['en']='[unclear]'
        self.review()
        self.assertEqual(self.calls,[])

    def test_joined_question(self):
        self.rows=[(0,2740,'だってあなたには今ここで'),(3460,6600,'奪い取ろうとする勇気もないんでしょ')]
        self.state['done']['1']['en']="Because you don't even have the courage."
        self.state['done']['2']['en']="To take it right here and now, do you?"
        self.proposal.update(left="You don't even have the courage",right="to take it right here and now, do you?")
        self.assertTrue(self.review()['2']['joined'])
        self.state.pop('continuity')
        self.proposal.update(right="to take it right here and now.")
        self.assertEqual(self.review(),self.state['done'])

    def test_repeated_clause_beyond_old_gap(self):
        self.rows=[(0,2420,'それはこれからもずっと続いていく'),(3640,5160,'そう信じていた')]
        self.state['done']['1']['en']='I believed it would go on forever.'
        self.state['done']['2']['en']='I believed it.'
        self.assertTrue(continuity.candidate(self.rows,1,self.state['done'],{}))
