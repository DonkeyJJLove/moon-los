import unittest
from dataclasses import replace
from causal22_candidate import Marker,bind
class BindingTests(unittest.TestCase):
 def test_controls(self):
  a=Marker('g','obj','a'*64,'clock',1,10)
  b=replace(a,sequence=2)
  self.assertEqual(bind('g',a,b,verified=True),'BOUND')
  self.assertEqual(bind('g',a,b),'HOLD')
  for patch in [dict(generation='old'),dict(object_id='other'),dict(digest='b'*64),dict(clock_domain='other'),dict(sequence=1),dict(tick=9),dict(sequence=True),dict(digest='bad')]:
   with self.subTest(patch=patch):self.assertEqual(bind('g',a,replace(b,**patch),verified=True),'HOLD')
  self.assertEqual(bind('g',a,None,verified=True),'HOLD')
if __name__=='__main__':unittest.main()
