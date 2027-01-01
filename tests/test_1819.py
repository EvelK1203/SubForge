import json,unittest
from unittest.mock import Mock,patch
import speech_worker as sw
import speech_consensus as sc

class MixedIntervals(unittest.TestCase):
    def test_roundtrip(self):
        voice=json.loads(json.dumps([(800,900),(100,200)]))
        self.assertEqual(sc.merge(voice+[(200,400),(750,850)]),[(100,400),(750,900)])
        self.assertEqual(sc.merge(iter([])),[])
    def test_worker(self):
        record=Mock()
        with patch.object(sc,'gap_voice',return_value=[(200,400)]),patch.object(sc,'retry_targets',return_value=[]) as plan:
            self.assertEqual(sc.recover([],[],[[100,300]],range(16000),0,None,record,Mock()),[])
            self.assertEqual(plan.call_args.args[2],[(100,400)])
            self.assertEqual(record.call_args.args[0],'consensus summary')
    def test_keep_results(self):
        rows=[dict(text='例',start=1,end=2)]
        record,log=Mock(),Mock()
        with patch.object(sc,'recover',side_effect=ValueError('failure')):
            self.assertIs(sw.optional_recovery(rows,[],[],range(16000),1000,None,record,log),rows)
        self.assertEqual(record.call_args.args[:3],('consensus fallback',1000,2000))
        self.assertIn('WARNING',log.call_args.args[0])
