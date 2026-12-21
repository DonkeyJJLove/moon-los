import unittest
import hypotheses_v2 as h
from test_investigation12 import sample,core,stub
class Iteration(unittest.TestCase):
    def test_expansion(self):
        calls=[]
        def fetch(t,s):
            calls.append(s)
            return sample() if s==900 else []
        report=h.investigate(core,fetch,stub)
        self.assertEqual(calls,[60,300,900])
        self.assertIn('(1, 2)',report)
    def test_empty(self):
        r=h.investigate(core,lambda *a:[dict(gap=c,why='empty') for c in ('System','Application','Microsoft-Windows-Windows Defender/Operational','Security','Microsoft-Windows-Bits-Client/Operational')],stub)
        self.assertTrue(r.startswith('BRAK ZDARZE\u0143'))
    def test_denied(self):
        r=h.investigate(core,lambda *a:[dict(gap='Security',why='inaccessible')],stub)
        self.assertTrue(r.startswith('HOLD'))
    def test_disagreement(self):
        def ask(n,p,prev,t):
            r=stub(n,p,prev,t)
            if n==list(h.MODELS)[0]:r.update(start_E=2,skutek_E=1)
            return r
        self.assertTrue(h.investigate(core,lambda *a:sample(),ask).startswith('HOLD'))
