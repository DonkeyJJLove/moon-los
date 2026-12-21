import unittest
import hypotheses_v2 as h
from test_investigation12 import sample,core,stub
class Integrity(unittest.TestCase):
    def test_disappearing_record(self):
        r=h.investigate(core,lambda t,s:sample() if s==60 else sample()[:1],stub)
        self.assertTrue(r.startswith('HOLD'))
        self.assertIn('record disappeared',r)
    def test_conflicting_record(self):
        def fetch(t,s):
            r=sample()
            if s==300:r[0]['data']['NewProcessName']='different'
            return r
        self.assertTrue(h.investigate(core,fetch,stub).startswith('HOLD'))
    def test_inaccessible_with_consensus(self):
        r=h.investigate(core,lambda *a:sample()+[dict(gap='Security',why='inaccessible')],stub)
        self.assertTrue(r.startswith('HOLD'))
    def test_retry_contradiction_retained(self):
        calls={}
        def ask(n,p,prev,t):
            calls[n]=calls.get(n,0)+1
            if calls[n]==1:return dict(stub(n,p,prev,t),claim='connection_blocked',wniosek='[MODEL NARRATIVE INVALID: wniosek]')
            return stub(n,p,prev,t)
        r=h.investigate(core,lambda *a:sample(),ask)
        self.assertTrue(r.startswith('HOLD'))
        self.assertIn('sprzeczne twierdzenie modelu',r)
