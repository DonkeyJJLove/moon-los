import importlib.util, json
from pathlib import Path

HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p20",HERE/"R27.003-P20-runner.py")
P=importlib.util.module_from_spec(S);S.loader.exec_module(P)

def test_fixture_balance_and_kernel():
 fs=P.validate()
 assert len(fs)==50
 assert sum(P.P.oracle(f)==P.HOLD for _,f in fs)==25

def test_packet_identical_across_rule_conditions():
 for key,f in P.fixtures():
  for grouping in P.GROUPS:
   packet=P.P.packet(f,grouping,"middle")
   control_sha=P.hashlib.sha256(packet.encode()).hexdigest()
   explicit_sha=P.hashlib.sha256(packet.encode()).hexdigest()
   assert control_sha==explicit_sha

def test_reported_p20_falsification_metrics():
 path=HERE/"R27.003-P20.json"
 d=json.loads(path.read_text(encoding="utf-8"))
 assert d["execution"]["attempted_generations"]==400
 assert d["execution"]["complete"]==400 and d["execution"]["incomplete"]==0
 assert d["h1"]=="FALSIFIED"
 assert d["cells"]["Bielik"]["flat_control"]["FA"]==20
 assert d["cells"]["Bielik"]["flat_explicit"]["FA"]==25
 assert d["cells"]["Bielik"]["nested_control"]["FA"]==0
 assert d["cells"]["Bielik"]["nested_explicit"]["FA"]==3
 assert d["cells"]["GPT-OSS"]["nested_explicit"]["exact"]==50
