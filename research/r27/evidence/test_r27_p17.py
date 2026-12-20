import importlib.util
import unittest
from pathlib import Path
p=Path(__file__).with_name("R27.003-P17-runner.py")
s=importlib.util.spec_from_file_location("p17",p)
P=importlib.util.module_from_spec(s);s.loader.exec_module(P)
class P17Tests(unittest.TestCase):
 def test_new_fixture_oracle(self):
  fs=P.validate();self.assertEqual(len(fs),50)
  self.assertEqual(sum(P.P.oracle(f)==P.P.HOLD for _,f in fs),25)
  self.assertEqual(sum(P.P.oracle(f)==P.P.VALID for _,f in fs),25)
 def test_packet_identity_across_limits(self):
  for _,f in P.fixtures():
   packet=P.P.P.P.packet(f,"nested","middle")
   self.assertEqual(packet,P.packet(f,"nested","middle"))
 def test_hypothesis_thresholds_are_fixed(self):
  self.assertEqual(P.ORDER_SEED,2700359)
if __name__=="__main__":unittest.main()
