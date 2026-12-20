import importlib.util,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p24",HERE/"R27.003-P24-runner.py")
P=importlib.util.module_from_spec(S);S.loader.exec_module(P)
class P24RunnerTests(unittest.TestCase):
 def test_fixture_balance_and_kernel(self):
  fs=P.validate();self.assertEqual(len(fs),50);self.assertEqual(sum(P.P.oracle(f)==P.HOLD for _,f in fs),25);self.assertEqual(fs[0][0],"Q569");self.assertEqual(fs[-1][0],"Q618")
 def test_three_relations_only_and_no_truth(self):
  for _,f in P.fixtures():
   for g in P.GROUPS:
    for enabled in (False,True):
     obj=P.json.loads(P.packet(f,g,enabled));self.assertEqual(P.flatten_packet(obj),f)
     if enabled:
      self.assertEqual(obj["relations"],P.EDGES)
      self.assertFalse(any("satisfied" in e or "value" in e for e in obj["relations"]))
 def test_matrix_has_400_cells(self):
  self.assertEqual(len(P.fixtures())*len(P.GROUPS)*2*len(P.L.PORTS),400)
if __name__=="__main__":unittest.main()
