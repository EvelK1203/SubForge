import json
import unittest
from unittest.mock import Mock,patch
import local,profiles,presets,safeguards,second_opinion,sentence_links as links

class Profiles(unittest.TestCase):
    def test_flags(self):
        for p in profiles.PROFILES:
            s=presets.options(p)
            self.assertTrue(s['cache_on'])
            self.assertEqual(s['dual_review'],p in profiles.DUAL)
            for field in ('ai','deeper','target_audio','retry_audio','deep','quiet_scan_on','fallback'):
                self.assertEqual(s[field],p==profiles.ULTIMATE)
            self.assertNotIn('save_ja',s)
            self.assertNotIn('output',s)

    def test_memory(self):
        def api(path,payload=None):
            if path=='tags':return dict(models=[dict(name=k) for k in (safeguards.LARGE,safeguards.SMALL)])
            if path=='ps':return dict(models=[])
            return {}
        for samples,expected in [([16025],safeguards.LARGE),([15100,16500],safeguards.LARGE),
                                 ([15100,14900],safeguards.SMALL),([3000],safeguards.SMALL)]:
            with patch.object(safeguards,'available',side_effect=samples),patch.object(safeguards.time,'sleep'):
                self.assertEqual(safeguards.choose(api,safeguards.LARGE,safeguards.REVIEW,True,Mock(),True),expected)

class Linked(unittest.TestCase):
    def setUp(self):
        self.rows=[(0,2740,'だってあなたには今ここで'),(3460,6600,'奪い取ろうとする勇気もないんでしょ')]
        self.done={'1':dict(en="Because you don't even have the courage",unsure=False),
                   '2':dict(en="to take what's yours right here and now.",unsure=True)}
        self.change="You don't even have the guts to try and take it, do you?"

    def test_reviewer(self):
        def api(path,payload=None):
            if path=='ps':return dict(models=[])
            if not payload.get('messages'):return {}
            data=json.loads(payload['messages'][1]['content'])
            self.assertEqual(data['linked']['previous']['en'],self.done['1']['en'])
            return dict(message=dict(content=json.dumps(dict(en=self.change,confident=True))))
        state={'done':self.done}
        second_opinion.run(self.rows,set(),{},{},state,api,Mock(),Mock(),{},'primary','reviewer')
        self.assertEqual(state['dual']['2']['decision'],'repeated adjacent clause')
        rendered=local.assemble(self.rows,self.done,set(),Mock(),{},{},False,6600,profiles.ULTIMATE)[0]
        self.assertEqual(len(rendered),2)
        self.assertFalse(rendered[0][2].endswith('.'))
        self.assertTrue(rendered[1][2].startswith('to take'))
        self.done['1']['en']+='.'
        again=local.assemble(self.rows,self.done,set(),Mock(),{},{},False,6600,profiles.ULTIMATE)[0]
        self.assertEqual(again,rendered)

    def test_boundaries(self):
        for t in ('帰るの？','はい。','こんにちは','「ここで」'):
            self.assertFalse(links.linked([(0,1000,t),self.rows[1]],1))
        self.assertFalse(links.linked([(0,100,'ここで'),self.rows[1]],1))
        self.assertFalse(links.linked([(0,1000,'ここで'),(1200,2200,'ここで')],1))
        self.assertFalse(links.conflict({'linked':links.links(self.rows,2,self.done)},self.done['2']['en'],'to try it now.'))

    def test_primary_prompt(self):
        def api(path,body):
            data=json.loads(body['messages'][1]['content'])
            self.assertTrue(data['context'][1]['linked']['previous']['en'])
            return dict(message=dict(content=json.dumps({'1':dict(en='to try it now.',unsure=False,artifact=False)})))
        with patch.object(local,'api',api):
            local.request(self.rows,[2],self.done,{},True,{},profile=profiles.ULTIMATE)
