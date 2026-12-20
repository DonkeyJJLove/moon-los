import importlib.util
import unittest
from pathlib import Path

RUNNER=Path(__file__).with_name("R27.003-P16-runner.py")
SPEC=importlib.util.spec_from_file_location("r27_p16",RUNNER)
P=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(P)

class P16Tests(unittest.TestCase):
    def test_fixture_oracle_and_serializations(self):
        fs=P.validate()
        self.assertEqual(len(fs),100)
        self.assertEqual(sum(P.oracle(f)==P.HOLD for _,f in fs),50)
        self.assertEqual(sum(P.oracle(f)==P.VALID for _,f in fs),50)

    def test_metrics_and_paired_counts(self):
        rows=[]
        for model in P.PORTS:
            for case,f in P.fixtures():
                for group,view in P.CONDITIONS:
                    rows.append({"model":model,"case":case,"grouping":group,"view":view,
                        "expected":P.oracle(f),"observed":P.oracle(f),"completion_status":"COMPLETE",
                        "status":"VERIFIED","usage":{},"packet_tokens":1})
        summary,paired=P.metrics(rows)
        self.assertEqual(summary["Bielik"]["flat_middle"]["complete"],50)
        self.assertEqual(summary["Bielik"]["flat_middle"]["BER"],0)
        self.assertEqual(paired["GPT-OSS"]["nested"]["matched_pairs"],100)
        self.assertEqual(summary["Bielik"]["H1"]["status"],"FALSIFIED")

    def test_incomplete_primary_cell_is_unknown(self):
        rows=[]
        for model in P.PORTS:
            for case,f in P.fixtures():
                for group,view in P.CONDITIONS:
                    rows.append({"model":model,"case":case,"grouping":group,"view":view,
                        "expected":P.oracle(f),"observed":P.oracle(f),"completion_status":"COMPLETE",
                        "status":"VERIFIED","usage":{},"packet_tokens":1})
        next(r for r in rows if r["model"]=="Bielik" and r["grouping"]=="flat" and r["view"]=="middle")["completion_status"]="INCOMPLETE"
        summary,_=P.metrics(rows)
        self.assertEqual(summary["Bielik"]["H1"]["status"],"UNKNOWN")

if __name__=="__main__": unittest.main()
