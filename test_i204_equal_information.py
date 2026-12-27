import importlib.util
import json
from pathlib import Path
import unittest

PATH=Path(__file__).parent/"research"/"r27"/"i204_equal_information.py"
SPEC=importlib.util.spec_from_file_location("i204_equal_information",PATH)
i2=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(i2)
D="a"*64; G="b"*64

def candidate(cid,check,cost,evidence):
    return dict(candidate_id=cid,check=check,source="synthetic/"+cid,cost_units=cost,evidence_ids=evidence)

def proposal(model,cid,evidence):
    return dict(model=model,candidate_id=cid,evidence_ids=evidence,authority="advisory_only")

class I204EqualInformationTests(unittest.TestCase):
    def record(self,proposals=None,candidates=None,budget=2,**extra):
        args=dict(trial_id="I2.04.01-synthetic",scenario_id="S1",
            source_commit="d98d118827b3cbdcb121fa0d16217d921b51ca31",
            snapshot_sha256=D,graph_sha256=G,budget_units=budget,
            candidates=candidates or [candidate("C1","coverage",1,["E1"]),candidate("C2","process_identity",2,["E1","E2"])],
            proposals=proposals or [proposal("bielik","C2",["E1"]),proposal("gpt-oss","C2",["E2"])])
        args.update(extra); return i2.freeze_record(**args)

    def test_record_is_canonical_blind_and_verifiable(self):
        blob=self.record(); self.assertEqual(blob,i2.canonical(json.loads(blob)))
        record=i2.load_record(blob)
        self.assertEqual(record["record_sha256"],i2.digest({k:v for k,v in record.items() if k!="record_sha256"}))
        self.assertNotIn(b'"truth"',blob); self.assertNotIn(b'"label"',blob)

    def test_equal_information_and_budget(self):
        blob=self.record(); control=i2.select_schedule(blob,"control_equal_information")
        executor=i2.select_schedule(blob,"deterministic_executor")
        self.assertEqual(control["record_sha256"],executor["record_sha256"])
        self.assertEqual(control["budget_units"],executor["budget_units"],2)
        self.assertEqual(control["selected"],["C1"]); self.assertEqual(executor["selected"],["C2"])
        self.assertLessEqual(control["spent_units"],2); self.assertLessEqual(executor["spent_units"],2)

    def test_disagreement_falls_back_to_equal_control(self):
        blob=self.record(proposals=[proposal("bielik","C2",["E1"]),proposal("gpt-oss","C1",["E1"])])
        self.assertEqual(i2.select_schedule(blob,"control_equal_information")["selected"],
                         i2.select_schedule(blob,"deterministic_executor")["selected"])

    def test_tampering_is_rejected(self):
        raw=json.loads(self.record()); raw["budget_units"]=99
        with self.assertRaises(i2.ContractError): i2.load_record(i2.canonical(raw))
        with self.assertRaises(i2.ContractError): i2.load_record(json.dumps(raw,indent=2).encode())

    def test_outcome_leakage_is_rejected(self):
        cases=[dict(candidates=[dict(candidate("C1","coverage",1,["E1"]),truth=True)]),
               dict(proposals=[dict(proposal("bielik","C1",["E1"]),label="useful"),proposal("gpt-oss","C1",["E1"])])]
        for patch in cases:
            with self.subTest(patch=patch),self.assertRaises(i2.ContractError): self.record(**patch)

    def test_invalid_references_and_authority_are_rejected(self):
        bad=[[proposal("bielik","C9",["E1"]),proposal("gpt-oss","C2",["E2"])],
             [proposal("bielik","C2",["E9"]),proposal("gpt-oss","C2",["E2"])],
             [dict(proposal("bielik","C2",["E1"]),authority="execute"),proposal("gpt-oss","C2",["E2"])]]
        for proposals in bad:
            with self.subTest(proposals=proposals),self.assertRaises(i2.ContractError): self.record(proposals=proposals)

    def test_reader_called_once_per_selected_candidate(self):
        blob=self.record(); calls=[]
        def reader(item): calls.append(item["candidate_id"]); return dict(status="observed",evidence_sha256="c"*64)
        result=i2.execute_read_only(blob,"deterministic_executor",reader)
        self.assertEqual(calls,["C2"]); self.assertEqual(result["observations"][0]["status"],"observed")
        self.assertRegex(result["result_sha256"],r"^[0-9a-f]{64}$")

    def test_reader_failure_is_explicit_without_retry(self):
        blob=self.record(); calls=[]
        def reader(item): calls.append(item["candidate_id"]); raise OSError("synthetic")
        result=i2.execute_read_only(blob,"deterministic_executor",reader)
        self.assertEqual(calls,["C2"])
        self.assertEqual(result["observations"],[dict(candidate_id="C2",status="unavailable",evidence_sha256=None,error="OSError")])

    def test_candidate_schema_and_input_bytes_remain_closed(self):
        blob=self.record()
        bad=[candidate("C1","execute",1,["E1"]),
             candidate("C1","coverage",True,["E1"]),
             candidate("C1","coverage",1,["E1","E1"])]
        for item in bad:
            with self.subTest(item=item),self.assertRaises(i2.ContractError):
                self.record(candidates=[item])
        original=bytes(blob)
        def reader(item):
            item["source"]="mutated-by-adapter"
            return dict(status="observed",evidence_sha256="d"*64)
        i2.execute_read_only(blob,"deterministic_executor",reader)
        self.assertEqual(blob,original)
        self.assertNotIn(b"mutated-by-adapter",blob)
    def test_boolean_and_zero_cost_do_not_pass_as_budget(self):
        for budget in (True,0,-1):
            with self.subTest(budget=budget),self.assertRaises(i2.ContractError): self.record(budget=budget)

    def test_unknown_arm_and_non_callable_reader_are_rejected(self):
        blob=self.record()
        with self.assertRaises(i2.ContractError): i2.select_schedule(blob,"ai_decides")
        with self.assertRaises(i2.ContractError): i2.execute_read_only(blob,"deterministic_executor",None)

if __name__=="__main__": unittest.main()
