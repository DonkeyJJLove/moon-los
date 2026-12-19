import unittest,tempfile,pathlib
from causal22_candidate import bind
from causal22_marker import MarkerSession
class MarkerTests(unittest.TestCase):
 def test_real_file(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'marker';p.write_bytes(b'hello')
   s=MarkerSession('g');a=s.observe(p);b=s.observe(p)
   self.assertEqual(bind('g',a,b,verified=True),'BOUND')
   self.assertEqual(bind('g',a,MarkerSession('g').observe(p),verified=True),'HOLD')
   p.rename(p.with_suffix('.old'));p.write_bytes(b'hello')
   self.assertEqual(bind('g',b,s.observe(p),verified=True),'HOLD')
   p.write_bytes(b'changed')
   self.assertEqual(bind('g',b,s.observe(p),verified=True),'HOLD')
 def test_missing(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(FileNotFoundError):MarkerSession('g').observe(pathlib.Path(d)/'missing')
 def test_size(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'large';p.write_bytes(b'x'*(2*1024*1024+1))
   with self.assertRaises(ValueError):MarkerSession('g').observe(p)
