import unittest
import hypotheses_v2 as h
from test_investigation12 import core,stub
class InvestigationDeadline(unittest.TestCase):
    def test_zero_budget_fails_closed_without_fetch(self):
        calls=[]
        result=h.investigate(core,lambda *a:calls.append(a),stub,max_seconds=0)
        self.assertTrue(result.startswith('HOLD'))
        self.assertIn('investigation time budget exhausted',result)
        self.assertEqual(calls,[])
    def test_budget_is_bounded(self):
        with self.assertRaises(ValueError):h.investigate(core,max_seconds=111)
