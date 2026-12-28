import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

from research.r27 import i1_operator_probe as q
from evidence_graph_fix import reference_connections


def event(record, ident, utc):
    return {"log":"Microsoft-Windows-Bits-Client/Operational","record":record,"id":ident,
            "utc":utc,"provider":"Microsoft-Windows-Bits-Client","data":{"jobId":"synthetic"}}


class OperatorProbe(unittest.TestCase):
    def test_candidate_pin_rejects_modified_source(self):
        with self.assertRaises(ValueError):
            q.load_candidate(Path(__file__).parent, b"wrong bytes")

    def test_reference_edges_normalized_by_identity(self):
        a,b=event(7,3,"2026-12-26T00:00:01Z"),event(8,4,"2026-12-26T00:00:02Z")
        actual={60:[b],300:[a,b],900:[a,b]}
        raw={60:[b],300:[b,a],900:[b,a]}
        self.assertEqual(q.expected_edges(actual,raw,reference_connections),{(2,1)})

    def test_union_disagreement_is_rejected(self):
        a=event(7,3,"2026-12-26T00:00:01Z")
        with self.assertRaises(ValueError):
            q.expected_edges({60:[a],300:[a],900:[a]}, {60:[],300:[],900:[]}, reference_connections)

    def test_exact_operator_graph_and_consensus(self):
        report="POTWIERDZONE RELACJE | ...\nKRAWĘDZIE  E2 -> E1\nVerified consensus: [(2, 1)]\nRelacje strukturalne: [(2, 1)]"
        status,structure,consensus,graph=q.extract_report(report)
        self.assertEqual(status,"VERIFIED")
        self.assertEqual(structure,consensus)
        self.assertEqual(graph,{(2,1)})

    def test_no_model_gate_enforced_in_probe(self):
        rows={s:[] for s in q.HORIZONS}
        counts={"GET":0,"POST":0,"blocked":0}
        def analyze(core,fetch,max_seconds):
            for s in q.HORIZONS: fetch(core["utc"],s)
            counts["POST"]+=1
            return "BRAK ZDARZEŃ"
        r=q.run_case(SimpleNamespace(investigate=analyze),rows,"",set(),counts,expected_status="NO_EVENTS",require_silent=True)
        self.assertFalse(r["pass"])
        self.assertEqual(r["requests"]["POST"],1)

    def test_fetch_uses_copy_and_requires_all_horizons(self):
        records={s:[event(7,3,"2026-12-26T00:00:01Z")] for s in q.HORIZONS}
        original=deepcopy(records)
        counts={"GET":0,"POST":0,"blocked":0}
        def analyze(core,fetch,max_seconds):
            fetch(core["utc"],60)[0]["data"]["jobId"]="changed"
            return "HOLD"
        r=q.run_case(SimpleNamespace(investigate=analyze),records,"",set(),counts,expected_status="HOLD",require_silent=True)
        self.assertFalse(r["pass"])
        self.assertEqual(records,original)


if __name__=="__main__":
    unittest.main()
