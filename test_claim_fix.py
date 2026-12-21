import unittest
from hypotheses_v2 import validate_claim
from test_investigation12 import sample
class ClaimTests(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(validate_claim('connection_allowed',(1,2),sample()))
    def test_wrong_action(self):
        self.assertFalse(validate_claim('connection_blocked',(1,2),sample()))
    def test_no_relation(self):
        self.assertTrue(validate_claim('no_relation',(0,0),sample()))
        self.assertFalse(validate_claim('job_completion',(0,0),sample()))

    def test_missing_claim_fail_closed(self):
        from hypotheses_v2 import investigate
        from test_investigation12 import core,stub
        def ask(*a):
            r=stub(*a);r.pop('claim');return r
        r=investigate(core,lambda *a:sample(),ask)
        self.assertTrue(r.startswith('HOLD'))
        self.assertIn('Verified consensus: []',r)
    def test_wrong_claim_fail_closed(self):
        from hypotheses_v2 import investigate
        from test_investigation12 import core,stub
        r=investigate(core,lambda *a:sample(),lambda *a:dict(stub(*a),claim='connection_blocked'))
        self.assertTrue(r.startswith('HOLD'))
        self.assertIn('Verified consensus: []',r)
    def test_retry_exhausted(self):
        from hypotheses_v2 import investigate
        from test_investigation12 import core
        calls=[]
        def ask(n,p,prev,t):
            calls.append((n,t,tuple(p["braki"])));return None
        r=investigate(core,lambda *a:sample(),ask)
        self.assertTrue(r.startswith('HOLD'))
        self.assertIn('model page missing',r)
        from collections import Counter
        counts=Counter((n,g,t) for n,t,g in calls)
        self.assertTrue(all(v==1 for v in counts.values()))
        self.assertEqual({t for n,t,g in calls},{8,20})
        self.assertLessEqual(len(calls),12)
    def test_narrative_isolation(self):
        from hypotheses_v2 import investigate
        from test_investigation12 import core,stub
        r=investigate(core,lambda *a:sample(),lambda *a:dict(stub(*a),wniosek='FALSE TERMINATION CLAIM'))
        facts,_,hyp=r.partition('--- UNVERIFIED MODEL HYPOTHESES / NOT OPERATIONAL FINDINGS ---')
        self.assertNotIn('FALSE TERMINATION CLAIM',facts)
        self.assertIn('FALSE TERMINATION CLAIM',hyp)
