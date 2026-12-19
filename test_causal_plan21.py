import unittest
from causal_plan21 import Probe, next_probe

class PlannerContract(unittest.TestCase):
    def setUp(self):
        self.h = ("ai", "rule", "timer")
        self.p = (
            Probe("authority", 2, (("ai",1),("rule",0),("timer",0))),
            Probe("clock", 3, (("ai",0),("rule",0),("timer",1))),
        )
    def plan(self, obs=None, **kw):
        return next_probe(self.h,self.p,obs or {},**kw)
    def test_cost(self):
        self.assertEqual(self.plan(budget=5).probe,"authority")
    def test_mandatory(self):
        self.assertEqual(self.plan(budget=5,mandatory=("clock",)).probe,"clock")
    def test_budget(self):
        self.assertEqual(self.plan(budget=1).status,"HOLD")
    def test_mandatory_total(self):
        self.assertEqual(self.plan(budget=4,mandatory=("clock","authority")).status,"HOLD")
    def test_candidate(self):
        self.assertEqual(self.plan({"authority":1},budget=0).status,"CANDIDATE")
    def test_contradiction(self):
        self.assertEqual(self.plan({"authority":1,"clock":1},budget=5).status,"HOLD")
    def test_indistinguishable(self):
        self.assertEqual(next_probe(self.h,(),{},budget=5).status,"HOLD")
    def test_unknown_probe(self):
        self.assertEqual(self.plan({"unknown":1},budget=5).status,"HOLD")
    def test_incomplete_predictions(self):
        self.assertEqual(next_probe(self.h,(Probe("bad",1,(("ai",1),)),),{},budget=5).status,"HOLD")
    def test_remaining(self):
        self.assertEqual(self.plan({"authority":0},budget=3).probe,"clock")

if __name__ == "__main__":
    unittest.main()
