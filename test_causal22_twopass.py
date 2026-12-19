import unittest
from dataclasses import replace
from causal22_candidate import Marker
from causal22_twopass import Case,observe
class TwoPassTests(unittest.TestCase):
 def setUp(self):
  self.a=Marker('g','obj','a'*64,'clock',1,10);self.b=replace(self.a,sequence=2)
 def test_order_and_conflict(self):
  calls=[]
  def recovery(*a,**k):calls.append(a[0]);return 'RECOVERED'
  cases=[Case('missing','g',self.b,journal='db',verified=True),Case('bound','g',self.b,self.a,verified=True),Case('conflict','g',self.b,replace(self.a,digest='b'*64),'bad',True),Case('untrusted','g',self.b,journal='bad',verified=False)]
  self.assertEqual(observe(cases,100,clock=lambda:0,recovery=recovery),{'missing':'RECOVERED','bound':'BOUND','conflict':'HOLD','untrusted':'HOLD'})
  self.assertEqual(calls,['db'])
 def test_deadline(self):
  t=[0]
  def recovery(*a,**k):t[0]=100;return 'RECOVERED'
  c=Case('a','g',self.b,journal='db',verified=True)
  self.assertEqual(observe([c],10,clock=lambda:t[0],recovery=recovery),{'a':'HOLD'})
  self.assertEqual(observe([c],0,clock=lambda:0,recovery=recovery),{'a':'HOLD'})
 def test_duplicate(self):
  c=Case('a','g',self.b)
  with self.assertRaises(ValueError):observe([c,c],10)
