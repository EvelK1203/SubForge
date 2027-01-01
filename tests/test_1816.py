import unittest
from collections import Counter
import local
import profiles
import sentence_layout as layout


class LayoutTests(unittest.TestCase):
    def render(self,words,ja=('そういうことを想像しながら','すると興奮するんだよ'),joined=False):
        rows=[(0,2200,ja[0]),(2500,4500,ja[1])]
        done={str(i):dict(en=t,joined=joined,unsure=False) for i,t in enumerate(words,1)}
        protected=[]
        out,_,stats=local.assemble(rows,done,set(),lambda _:None,{}, {},True,4500,profiles.ULTIMATE,protected)
        layout.verify(local.parse_text(local.srt(out)),out,protected)
        return [t for a,b,t in out],stats

    def test_lowercase_verb(self):
        words=['Thinking about the trip','makes me smile.']
        out,stats=self.render(words)
        self.assertEqual(out,words)
        self.assertEqual(stats['sentence punctuation fixes'],1)

    def test_question(self):
        words=["You don't have the courage",'to try it now, do you?']
        self.assertEqual(self.render(words,('あなたには今ここで','試す勇気もないんでしょ'))[0],words)

    def test_separate_reply(self):
        words=['I know','yes.']
        self.assertEqual(self.render(words,('分かるけど','はい'))[0],['I know.','Yes.'])

    def test_do_not_balance_unapproved(self):
        words=['I thought it would last','forever.']
        self.assertEqual(self.render(words)[0],words)

    def test_balance(self):
        parts=layout.balance('I believed it would go on','forever.',(2420,1520))
        self.assertEqual(parts,('I believed it','would go on forever.'))
        out,stats=self.render(['I thought it would last','forever.'],joined=True)
        self.assertEqual(' '.join(out),'I thought it would last forever.')
        self.assertEqual(stats['balanced sentence pairs'],1)

    def test_budget(self):
        self.assertEqual(layout.balance('This could take','hours.',(2000,500)),('This could take','hours.'))
        self.assertEqual(layout.balance("I'm sorry for making such a strange","request.",(1860,900)),
                         ("I'm sorry for making such","a strange request."))

    def test_verify(self):
        expected=[(0,1800,'Where are you'),(1800,2900,'going?')]
        layout.verify([(0,1800,'Where\nare you'),expected[1]],expected,expected)
        for bad in [expected[:1],[(0,1799,'Where are you'),expected[1]],
                    [expected[0],(1800,2900,'Going?')]]:
            with self.assertRaises(ValueError):
                layout.verify(bad,expected,expected)
            with self.assertRaises(ValueError):
                layout.verify(bad,bad,expected)

    def test_skip_unclear_and_long_gaps(self):
        for t,c in [('[unclear]',1700),('finishes here.',3200)]:
            rows=[(0,1500,'それなら'),(c,c+1000,'終わりだ')]
            done={'1':dict(en='It'),'2':dict(en=t)}
            self.assertFalse(layout.plan(rows,done,{},print,Counter()))
