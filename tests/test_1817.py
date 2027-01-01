import unittest,json
from unittest.mock import Mock
import context_checks as cc
import local,profiles,continuity,second_opinion,editorial

def drafts(texts):
    return {str(i):dict(en=t,unsure=False) for i,t in enumerate(texts,1)}

class Passage(unittest.TestCase):
    def setUp(self):
        self.rows=[(0,1580,'もし俺の願いをさ'),(2820,3916,'叶えてくれたら'),
                   (4960,6040,'もう一度お前を'),(6520,9860,'本気で抱きたいと思うようになるかもしれないだろ')]
        self.original=['If you granted my wish,',"Maybe I'd want to hold.",'You for real.',"I might actually want to hold you for real."]
        self.new=['If you granted my wish,','maybe I would','want to hold you','again for real.']
        self.state={'done':drafts(self.original)}
        self.approved=True
        self.calls=[]
        self.metrics={}
    def api(self,path,payload=None):
        if path=='ps':return {'models':[]}
        if path=='generate':return {}
        self.calls.append(payload['model'])
        if payload['model']=='main':
            result={'repair':True,**{'part'+str(i):t for i,t in enumerate(self.new,1)}}
        else:result=dict(approve=self.approved,reason='Checked')
        return dict(message=dict(content=json.dumps(result)))
    def review(self):
        return continuity.run(self.rows,self.state,{}, {},self.api,'main','review',Mock(),Mock(),self.metrics)

    def test_four_and_resume(self):
        out=self.review()
        self.assertEqual(self.calls,['main','review'],self.metrics)
        self.assertEqual(self.review(),out)
        self.assertEqual(len(self.calls),2)
        protected=[]
        en,_,_=local.assemble(self.rows,out,set(),Mock(),{}, {},True,10000,profiles.ULTIMATE,protected)
        self.assertEqual([t for a,b,t in en],self.new)
        self.assertEqual(protected,en)
        self.assertEqual(self.state['done'],drafts(self.original))
    def test_reject_all(self):
        self.approved=False
        self.assertEqual(self.review(),self.state['done'])
        self.assertEqual(self.calls,['main','review'])
    def test_block_condition(self):
        self.new[0]='You granted my wish,'
        self.assertEqual(self.review(),self.state['done'])
        self.assertEqual(self.calls,['main'])
    def test_cap(self):
        rows=[(i*1500,i*1500+1200,t+'をさ') for i,t in enumerate('山川風森海月星')]
        gs=list(cc.groups(rows,drafts(['one']*len(rows)),{},continuity.candidate))
        self.assertEqual(gs,[[1,2,3,4,5],[6,7]])
    def test_boundary(self):
        self.rows[2]=(4960,6040,'はい')
        gs=list(cc.groups(self.rows,self.state['done'],{},continuity.candidate))
        self.assertFalse(any(3 in g for g in gs))

class Guards(unittest.TestCase):
    def test_last_line(self):
        rows=[(0,3800,'人には決して開けてはいけない'),(3800,7500,'心の蓋というものがあるのだから')]
        old='that must never be opened to others.'
        done=drafts(["There's a lid on the heart.",old])
        ctx=second_opinion.context(rows,2,{},done)
        self.assertEqual(second_opinion.screen(done,2,ctx,old,"There's something called a lid on your heart, you know.",{}),'lost warning')
        en,_,_=local.assemble(rows,done,set(),Mock(),{}, {},True,7500,profiles.ULTIMATE)
        self.assertEqual(en[0][2],"There's a lid on the heart")
        self.assertEqual(en[1][2],old)
    def test_echo(self):
        ctx=dict(target='他の話',neighbors=[dict(ja='前の文',offset=-1,en='We saw the winter sunrise.')])
        self.assertTrue(cc.veto(ctx,'One day.',"What a winter sunrise."))
        ctx['target']='前の文'
        self.assertFalse(cc.veto(ctx,'One day.',"What a winter sunrise."))
    def test_chants(self):
        rows=[(i*1700,i*1700+1500,'アソーレタクラン') for i in range(3)]
        self.assertEqual(cc.chants(rows),{1,2,3})
        self.assertFalse(cc.chants(rows[:2]))
        self.assertTrue(all(t['en']=='[unclear]' for t in cc.mark_chants(rows,drafts(['A sore, Taku.']*3),Mock(),{}).values()))
        self.assertFalse(cc.chants([(a,b,'ありがとう') for a,b,_ in rows]))
    def test_names(self):
        rows=[(0,2000,'メアリーさん')]*3+[(0,2000,'別人です')]
        done=drafts(['Mary','Mary','Merī','Merī'])
        self.assertEqual(cc.normalize(rows,done,{},Mock(),{})['3']['en'],'Mary')
        self.assertEqual(cc.normalize(rows,done,{},Mock(),{})['4']['en'],'Merī')
        self.assertEqual(cc.normalize(rows,done,{'メアリー':'Merī'},Mock(),{})['1']['en'],'Merī')
    def test_stranger(self):
        self.assertFalse(editorial.polarity('知らない人が集まる','Strangers gather.'))
        self.assertTrue(editorial.polarity('知らない人にはできない','Strangers can.'))
        self.assertEqual(editorial.priority(['perspective protected','uncertain']),'review')
