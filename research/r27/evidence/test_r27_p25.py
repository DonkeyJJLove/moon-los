import importlib.util,unittest,json
from pathlib import Path
from unittest.mock import patch\nimport tempfile
HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p25",HERE/"R27.003-P25-runner.py")
P=importlib.util.module_from_spec(S);S.loader.exec_module(P)
class P25RunnerTests(unittest.TestCase):
 def test_fixture_balance_oracle_and_kernel(self):
  fs=P.validate();self.assertEqual(len(fs),50);self.assertEqual(sum(P.P.oracle(f)==P.HOLD for _,f in fs),25);self.assertEqual(fs[0][0],"Q619");self.assertEqual(fs[-1][0],"Q668")
 def test_wrapper_keeps_exact_facts_and_edges(self):
  for _,f in P.fixtures():
   for g in P.GROUPS:
    a=json.loads(P.packet(f,g,False));b=json.loads(P.packet(f,g,True))
    self.assertEqual(P.flatten_packet(a),f);self.assertEqual(P.flatten_packet(b),f);self.assertNotIn("relations",a);self.assertEqual(b["relations"],P.EDGES);self.assertEqual(a["padding"],b["padding"])
 def test_token_match_calibrator_hits_exact_target(self):
  _,f=P.fixtures()[0]
  def fake_count(port,packet):
   o=json.loads(packet);return 100+(4 if "relations" in o else 0)+len(o["padding"].split())
  with patch.object(P.L,"token_count",side_effect=fake_count):
   p,n=P.fit_packet(18772,f,"flat",False,104)
   self.assertIsNotNone(p);self.assertEqual(fake_count(18772,p),104);self.assertGreater(n,0);self.assertLessEqual(n,P.MAX_CALIBRATION_PROBES)
 def test_aggregation_uses_matched_packet_counts(self):
  rows=[];tokens=[]
  for model in P.L.PORTS:
   for group in P.GROUPS:
    for edge in (False,True):
     for i in range(50):
      expected=P.HOLD if i<25 else P.VALID;observed=expected
      if model=="Bielik" and edge and i<4:observed=P.VALID
      rows.append({"model":model,"grouping":group,"relation_edge":edge,"expected":expected,"observed":observed,"completion_status":"COMPLETE","status":"VERIFIED" if observed==expected else "FALSIFIED","usage":{"prompt_tokens":10,"completion_tokens":2}})
      tokens.append({"model":model,"grouping":group,"relation_edge":edge,"packet_tokens":77,"matched_target":77})
  out=P.summarize({"rows":rows,"tokenization_rows":tokens})
  self.assertEqual(out["H1"]["status"],"FALSIFIED")
  self.assertEqual(out["summary"]["Bielik"]["flat_edge"]["FA"],4)
  self.assertEqual(out["summary"]["GPT-OSS"]["nested_edge"]["packet_tokens"],3850)
if __name__=="__main__":unittest.main()
