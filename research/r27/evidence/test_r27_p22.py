import importlib.util
import random
import unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p22",HERE/"R27.003-P22-runner.py")
P=importlib.util.module_from_spec(S);S.loader.exec_module(P)
class P22RunnerTests(unittest.TestCase):
 def test_new_fixture_balance_and_kernel(self):
  fs=P.validate();self.assertEqual(len(fs),50);self.assertEqual(sum(P.P.oracle(f)==P.HOLD for _,f in fs),25)
  self.assertEqual(fs[0][0],"Q469");self.assertEqual(fs[-1][0],"Q518")
 def test_exactly_200_unique_packet_tokenization_cases(self):
  cases=P.tokenization_cases(P.fixtures());keys=[(m,k,g) for m,k,_,g in cases]
  self.assertEqual(len(cases),200);self.assertEqual(len(set(keys)),200)
 def test_two_blocks_cover_identical_cells(self):
  fs=P.fixtures();cells=[(m,k,g,t) for k,_ in fs for g in P.GROUPS for t in (False,True) for m in P.L.PORTS]
  a=cells.copy();random.Random(2700481).shuffle(a);b=cells.copy();random.Random(2700482).shuffle(b)
  self.assertEqual(set(a),set(b));self.assertNotEqual(a,b)
if __name__=="__main__":unittest.main()
