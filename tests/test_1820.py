import json,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import film_context as fc,local,profiles

class FilmTests(unittest.TestCase):
    def test_import(self):
        src=[(0,6000,'こんにちは'),(300,1000,'[音楽]'),(2000,5000,'はい'),(2000,4000,'どうぞ')]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'source.srt'
            body=local.srt(src)
            p.write_text(body,encoding='utf8')
            with self.assertRaises(ValueError):local.import_ja(p,profiles.STANDARD)
            self.assertEqual(local.import_ja(p,profiles.ULTIMATE),[(0,2000,'こんにちは'),(2000,5000,'はい どうぞ')])
            self.assertEqual(p.read_text(encoding='utf8'),body)
    def test_invalid(self):
        with self.assertRaises(ValueError):local.parse_text(local.srt([(0,0,'あ')]),True)
        with self.assertRaises(ValueError):fc.normalize([(0,1,'[拍手]')],print)
    def test_recurrence(self):
        text='家族を犠牲になんてできない'
        rows=[(0,1000,text),(600000,601000,text.replace('犠牲','寄生'))]
        meta={}
        self.assertEqual(fc.prepare(rows,meta,{},print)[1][2],text)
        self.assertEqual(meta[600000]['original_ja'],rows[1][2])
        self.assertEqual(fc.prepare(rows,{},dict(寄生='name'),print),rows)
        self.assertEqual(fc.prepare(rows[1:],{}, {},print),rows[1:])
    def test_literal(self):
        rows=[(0,2000,'鏡の前で原稿用紙を書き上げた')]
        self.assertEqual(fc.prepare(rows,{}, {},print),rows)
    def test_hearing(self):
        rows=[(0,2000,'補聴器を使っています'),(3000,4000,'県庁舎にはわからない')]
        meta={}
        self.assertEqual(fc.prepare(rows,meta,{},print),rows)
        # Without strong evidence no spelling is imposed.
        self.assertNotIn('translation_ja',meta.get(3000,{}))
    def test_roles(self):
        self.assertTrue(fc.veto('私のこと話せないと思った','He thought I could not speak.',"I thought you couldn't talk about me."))
        self.assertTrue(fc.veto('がっかりされる',"I might disappoint you.","I might be disappointed."))
        self.assertFalse(fc.veto('静かに','Please speak up.','Please lower your voice.'))
    def test_hints(self):
        rows=[(0,2000,'そんなんあかんやろ'),(500000,503000,'そんなんあかんやろ')]
        meta={}
        fc.prepare(rows,meta,{},print)
        prior={'1':dict(en="That won't do.",unsure=False)}
        self.assertIn('idiom',meta[0]['film'])
        self.assertIn('earlier_english',fc.evidence(meta[500000],prior))
        prior['1']['unsure']=True
        self.assertNotIn('earlier_english',fc.evidence(meta[500000],prior))
    def test_prompt(self):
        rows=[(0,2000,'明日もここに来てください'),(90000,92450,'明日もここに来てください')]
        meta={}
        fc.prepare(rows,meta,{},print)
        def fake(endpoint,payload):
            data=json.loads(payload['messages'][1]['content'])
            self.assertIn('parallel',data['context'][-1]['film'])
            return dict(message=dict(content=json.dumps({'1':dict(en='Come back tomorrow.',unsure=False)})))
        with patch.object(local,'api',fake):
            self.assertIn('2',local.request(rows,[2],{}, {},False,meta,profile=profiles.ULTIMATE))
