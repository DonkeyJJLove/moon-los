import unittest
import hypotheses_v2 as h
from test_investigation12 import sample,core,stub
class Consensus(unittest.TestCase):
    def test_wrong_then_correct(self):
        def ask(n,p,prev,t):
            r=stub(n,p,prev,t)
            pair=(1,2)
            return dict(r,start_E=pair[0],skutek_E=pair[1])
        r=h.investigate(core,lambda *a:sample(True),ask)
        self.assertTrue(r.startswith('HOLD'))
        self.assertIn('sprzeczne twierdzenie modelu',r)
    def test_correct_cached(self):
        calls=[]
        def ask(*a):
            calls.append(1)
            return stub(*a)
        r=h.investigate(core,lambda *a:sample(),ask)
        self.assertFalse(r.startswith('HOLD'))
        self.assertEqual(len(calls),2)
    def test_lifecycle_context(self):
        seen=[]
        def ask(n,p,prev,t):
            seen.append(set(p['E']))
            return dict(stub(n,p,prev,t),start_E=4,skutek_E=2)
        r=h.investigate(core,lambda *a:sample(True),ask)
        self.assertTrue(all({1,2,3,4}<=x for x in seen))
        self.assertFalse(r.startswith('HOLD'))
