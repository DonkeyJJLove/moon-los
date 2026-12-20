import importlib.util
import unittest
from pathlib import Path
p=Path(__file__).with_name("R27.003-P18-runner.py")
s=importlib.util.spec_from_file_location("p18",p)
P=importlib.util.module_from_spec(s);s.loader.exec_module(P)
class P18Tests(unittest.TestCase):
 def test_new_fixture_oracle_and_formats(self):
  fs=P.validate();self.assertEqual(len(fs),50)
  self.assertEqual(sum(P.P.oracle(f)==P.P.HOLD for _,f in fs),25)
  self.assertEqual(sum(P.P.oracle(f)==P.P.VALID for _,f in fs),25)
 def test_two_formats_declared(self):
  self.assertEqual(P.FORMATS,(("flat","middle"),("nested","boundary")))
  self.assertEqual(P.LIMITS,(512,1024))
if __name__=="__main__":unittest.main()
