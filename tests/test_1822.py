import unittest
from unittest.mock import Mock
import weighted_dialogue as w
import film_context as film
import second_opinion as dual
import local
from pathlib import Path
from tempfile import TemporaryDirectory
import json,replay_speech

def vote(method,text='今日は気持ちいいね',a=1000,b=3900,**kwargs):
    return dict(dict(a=a,b=b,method=method,lp=-.25,ns=.1,cr=1.0,aligned=True,boundary=False,reason='',text=text),**kwargs)

class DialogueTests(unittest.TestCase):
    def setUp(self):
        self.x=vote('detail original')
        self.y=vote('detail focus',a=1440,ns=.36)
        self.z=vote('gap retry',a=1200)
        self.v=[[900,4100]]
    def apply(self,pool,verify=None,rows=None):
        return w.extend(rows or [],pool,self.v,0,6000,Mock(),Mock(),verify)
    def test_adaptive(self):
        self.assertEqual(len(self.apply([self.x,self.y,self.z])),1)
        self.assertFalse(self.apply([self.x,dict(self.y,a=2000)]))
    def test_repeat(self):
        self.assertFalse(self.apply([self.x]+[self.y]*4))
        for t in ['ありがとうございました','あああああ','ご視聴ありがとうございました']:
            self.assertFalse(self.apply([dict(x,text=t) for x in (self.x,self.y,self.z)]))
    def test_guard(self):
        self.assertFalse(w.match('帰ります','帰りません'))
        self.assertFalse(w.match('君には行けない','僕には行けない'))
        self.assertFalse(w.match('今日は10人来ます','今日は11人来ます'))
        self.assertEqual(w.match('可愛く描けた','かわいく描けた'),'sound')
        self.assertEqual(w.match('送ってもた','送っても'),'ending')
    def test_soft_alone(self):
        self.assertFalse(self.apply([dict(x,text='可愛く描けた' if n else 'かわいく描けた') for n,x in enumerate([self.x,self.y,self.z])]))
    def test_weak_anchor(self):
        x=dict(self.x,reason='low confidence')
        self.assertFalse(self.apply([x,self.y,self.z]))
        self.assertEqual(len(self.apply([x,self.y,self.z],lambda a,b:[vote('detail confirm')])),1)
    def test_occupied(self):
        orig=[dict(start=2,end=3,text='またね')]
        self.assertEqual(self.apply([self.x,self.y,self.z],rows=orig),orig)
    def test_replay(self):
        def event(t,a,b,d):
            return json.dumps(dict(event=t,start=local.stamp(a),end=local.stamp(b),detail=d))
        events=[event('source',0,6000,{}),event('cached evidence',0,6000,dict(readings=[self.x,self.y,self.z],voice=self.v)),
                event('recovery candidate',4500,5300,dict(start=4.5,end=5.3,text='はい',evidence='speech consensus'))]
        with TemporaryDirectory() as d:
            p=Path(d)/'test.jsonl';p.write_text('\n'.join(events),encoding='utf8')
            folder=replay_speech.replay(p,Mock())
            self.assertEqual(len(local.parse(folder/'combined.ja.srt')),2)
            self.assertEqual(len(local.parse(folder/'proposed.ja.srt')),1)
    def test_roles(self):
        ja='私はあなたを守るよ'
        old='You protect me.'
        better='I protect you.'
        ctx=dict(target=ja,film={},possible_two_speakers=False)
        self.assertFalse(dual.screen({},1,ctx,old,better,{}))
        self.assertTrue(dual.screen({},1,ctx,better,old,{}))
        self.assertTrue(film.veto('嫌われないか心配','I might let you down.',"I'm worried you won't dislike me."))
        self.assertTrue(film.repair_direction('俺は君を突っぱねてもいい','You shut me out.','I can totally brush you off.'))
    def test_ambiguity(self):
        self.assertEqual(film.supported_variant('治療場です','病院のエレベーターを降りる',{}),'治療場です')
        self.assertEqual(film.supported_variant('治療場です','エレベーターに乗って降りる',{}),'重量オーバーです')
        self.assertEqual(film.supported_variant('店員さんお気に入り','好きな店員さんありがとう',{}),'店員さんお気に入り')
