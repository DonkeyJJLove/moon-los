import importlib.util, json
from pathlib import Path

HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p20",HERE/"R27.003-P20-runner.py")
R=importlib.util.module_from_spec(S);S.loader.exec_module(R)

def test_fixture_balance_and_kernel():
 fs=R.validate()
 assert len(fs)==50
 assert sum(R.P.oracle(f)==R.HOLD for _,f in fs)==25

def test_packet_is_independent_of_system_rule():
 for key,f in R.fixtures():
  for grouping in R.GROUPS:
   R.L.RULES=R.BASE
   control=R.P.packet(f,grouping,"middle")
   control_sha=R.hashlib.sha256(control.encode()).hexdigest()
   R.L.RULES=R.TREAT
   treatment=R.P.packet(f,grouping,"middle")
   treatment_sha=R.hashlib.sha256(treatment.encode()).hexdigest()
   assert control_sha==treatment_sha
 R.L.RULES=R.BASE

def test_reported_p20_falsification_metrics():
 d=json.loads((HERE/"R27.003-P20.json").read_text(encoding="utf-8"))
 assert d["execution"]["attempted_generations"]==400
 assert d["execution"]["complete"]==400 and d["execution"]["incomplete"]==0
 assert d["h1"]=="FALSIFIED"
 assert d["cells"]["Bielik"]["flat_control"]["FA"]==20
 assert d["cells"]["Bielik"]["flat_explicit"]["FA"]==25
 assert d["cells"]["Bielik"]["nested_control"]["FA"]==0
 assert d["cells"]["Bielik"]["nested_explicit"]["FA"]==3
 assert d["cells"]["GPT-OSS"]["nested_explicit"]["exact"]==50
