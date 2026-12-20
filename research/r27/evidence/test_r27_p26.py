import importlib.util,unittest,json
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p26",HERE/"R27.003-P26-runner.py")
P=importlib.util.module_from_spec(S);S.loader.exec_module(P)
class P26RunnerTests(unittest.TestCase):
 def test_fixture_balance_oracle_and_sham(self):
  fs=P.validate();self.assertEqual(len(fs),50);self.assertEqual(sum(P.P.oracle(f)==P.HOLD for _,f in fs),25);self.assertEqual(fs[0][0],"Q669");self.assertEqual(fs[-1][0],"Q718")
 def test_three_arms_preserve_facts_and_semantics(self):
  for _,f in P.fixtures():
   for g in P.GROUPS:
    packets={a:json.loads(P.packet(f,g,a)) for a in ("padding","true","sham")}
    for x in packets.values():self.assertEqual(P.flatten_packet(x),f)
    self.assertNotIn("relations",packets["padding"]);self.assertEqual(packets["true"]["relations"],P.EDGES);self.assertEqual(len(packets["sham"]["relations"]),3)
 def test_token_match_calibrator_hits_exact_target(self):
  _,f=P.fixtures()[0]
  def fake_count(port,packet):
   o=json.loads(packet);return 100+(4 if "relations" in o else 0)+len(o["padding"].split())
  with patch.object(P.L,"token_count",side_effect=fake_count):
   p,n=P.fit_packet(18772,f,"flat","padding",104)
   self.assertIsNotNone(p);self.assertEqual(fake_count(18772,p),104);self.assertGreater(n,0);self.assertLessEqual(n,P.MAX_CALIBRATION_PROBES)
 def test_aggregation_compares_true_against_sham(self):
  rows=[];tokens=[]
  for model in P.L.PORTS:
   for group in P.GROUPS:
    for arm in ("padding","true","sham"):
     for i in range(50):
      expected=P.HOLD if i<25 else P.VALID;observed=expected
      if model=="Bielik" and arm=="true" and i<4:observed=P.VALID
      rows.append({"model":model,"grouping":group,"arm":arm,"expected":expected,"observed":observed,"completion_status":"COMPLETE","status":"VERIFIED" if observed==expected else "FALSIFIED","usage":{"prompt_tokens":10,"completion_tokens":2}})
      tokens.append({"model":model,"grouping":group,"arm":arm,"packet_tokens":77,"matched_target":77})
  out=P.summarize({"rows":rows,"tokenization_rows":tokens})
  self.assertEqual(out["H1"]["status"],"FALSIFIED")
  self.assertEqual(out["summary"]["Bielik"]["flat_true"]["FA"],4)
  self.assertEqual(out["summary"]["GPT-OSS"]["nested_sham"]["packet_tokens"],3850)
if __name__=="__main__":unittest.main()
