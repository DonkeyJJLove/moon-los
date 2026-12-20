import importlib.util, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p23",HERE/"R27.003-P23-runner.py")
P=importlib.util.module_from_spec(S);S.loader.exec_module(P)
class P23RunnerTests(unittest.TestCase):
 def test_new_fixture_balance_and_kernel(self):
  fs=P.validate();self.assertEqual(len(fs),50);self.assertEqual(sum(P.P.oracle(f)==P.HOLD for _,f in fs),25)
  self.assertEqual(fs[0][0],"Q519");self.assertEqual(fs[-1][0],"Q568")
 def test_edge_adds_relation_without_computing_truth(self):
  for _,f in P.fixtures():
   for g in P.GROUPS:
    base=P.packet(f,g,False);edge=P.packet(f,g,True)
    self.assertEqual(P.flatten_packet(P.json.loads(base)),f)
    obj=P.json.loads(edge);self.assertEqual(P.flatten_packet(obj),f);self.assertEqual(obj["relations"],[P.EDGE])
    self.assertNotIn("satisfied",obj["relations"][0])
 def test_tokenized_cells_match_generation_cells(self):
  fs=P.fixtures()
  self.assertEqual(len(fs)*len(P.GROUPS)*2*len(P.L.PORTS),400)
if __name__=="__main__":unittest.main()
