import unittest
from causal22_report import observation_report
class ReportTests(unittest.TestCase):
 def test_counts(self):
  r=observation_report({'a':'BOUND','b':'RECOVERED','c':'HOLD'})
  self.assertEqual((r['bound'],r['recovered'],r['hold']),(1,1,1))
  self.assertEqual(r['origin'],'experimental_unverified')
 def test_empty(self):
  self.assertEqual(observation_report()['hold'],0)
 def test_invalid(self):
  for v in ([],{'x':'LIVE'},{'x':True},{str(i):'HOLD' for i in range(4097)}):
   with self.assertRaises(ValueError):observation_report(v)
