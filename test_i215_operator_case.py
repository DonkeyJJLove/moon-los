"""R27.010-K2 synthetic integration; no production data or model calls."""
import copy
import hashlib
import unittest

from research.r27 import i204_equal_information as gate
from research.r27 import i214_consolidation as obs
from research.r27 import i215_operator_case as case

A, B = "a" * 64, "b" * 64
SCOPE = dict(session="fixture", object="artifact", generation="g1")


def sample(tick, sha=A):
    return dict(scope=dict(SCOPE), tick=tick, state="observed", sha256=sha,
                identity="identity-1", metadata="metadata-1")


def event_graph(with_relation=False):
    events = [dict(event_id=7040, channel="System", record_id=1,
                   utc="2026-01-01T00:00:00Z", provider="Service Control Manager",
                   xml_sha256=A),
              dict(event_id=3, channel="Microsoft-Windows-Bits-Client/Operational",
                   record_id=2, utc="2026-01-01T00:00:01Z",
                   provider="Microsoft-Windows-Bits-Client", xml_sha256=B)]
    if with_relation:
        events[1]["job_id"] = "job-1"
        events.append(dict(event_id=59,
            channel="Microsoft-Windows-Bits-Client/Operational", record_id=3,
            utc="2026-01-01T00:00:02Z", provider="Microsoft-Windows-Bits-Client",
            xml_sha256="c" * 64, job_id="job-1"))
    return gate.build_multisource_graph(events)


class OperatorCase(unittest.TestCase):
    def setUp(self):
        self.prepare(event_graph())

    def prepare(self, graph):
        self.observation = obs.collect(
            SCOPE, sample(0),
            [dict(sequence=1, scope=dict(SCOPE), tick=2, kind="modify")],
            lambda: sample(5), lambda: sample(3, B),
            coverage="reported_complete", extra_budget=1)
        self.material, self.read = obs.evidence_material(
            self.observation, source="fixture-observer", locator="fixture-report")
        self.blob = gate.freeze_record(
            trial_id="fixture", scenario_id="case-1", source_commit="fixture",
            snapshot_sha256=A, graph_sha256=graph["graph_sha256"], budget_units=1,
            candidates=[dict(candidate_id="C1", check="object_identity",
                             source="fixture-observer", cost_units=1,
                             evidence_ids=["E1"])],
            proposals=[dict(model=model, candidate_id="C1", evidence_ids=["E1"],
                            authority="advisory_only") for model in gate.MODELS])
        self.pin = hashlib.sha256(self.blob).hexdigest()
        self.result = gate.execute_read_only(
            self.blob, gate.ARMS[1], lambda _candidate: self.read,
            expected_blob_sha256=self.pin, expected_budget_units=1)
        self.kw = dict(expected_blob_sha256=self.pin, expected_budget_units=1)
        self.replies = {model: dict(ordered_facts=[dict(candidate_id="C1", fact_index=0)])
                        for model in case.MODELS}

    def build(self, graph=None, coverage=None, replies="default"):
        return case.build_case(
            graph or event_graph(), coverage or {
                "System": "complete", "BITS": "complete", "Security": "missing"},
            self.blob, gate.ARMS[1], self.result, {"C1": self.material},
            model_replies=self.replies if replies == "default" else replies, **self.kw)

    def test_zero_edge_case_is_concrete_hold(self):
        report = self.build()
        self.assertEqual(report["structural_edges"], 0)
        self.assertEqual(report["decision"], "HOLD")
        self.assertFalse(report["actor_identified"])
        self.assertFalse(report["automatic_reaction"])
        rendered = case.operator_report(report)
        self.assertTrue(any("nie ma wspolnego" in line.lower()
                            for line in rendered["established"]))
        self.assertIn("Security: missing", rendered["gaps"])
        self.assertIn("różną treść", " ".join(rendered["established"]))

    def test_gap_does_not_remove_available_facts(self):
        report = self.build(coverage={"BITS": "complete", "Security": "overflow"})
        self.assertEqual(len(report["artifact_claims"]), 1)
        self.assertEqual(report["gaps"], [dict(source="Security", state="overflow")])
        self.assertIn("ciągłość", report["next_check"])

    def test_models_not_run_is_explicit(self):
        report = self.build(replies=None)
        self.assertEqual(report["model_status"], "NOT_RUN")
        self.assertEqual(report["model_reports"], {})
        self.assertEqual(case.operator_report(report)["model_role"], "Modele nie zostały wywołane.")

    def test_false_or_missing_model_fact_rejected(self):
        for reply in (
            dict(ordered_facts=[]),
            dict(ordered_facts=[dict(candidate_id="C99", fact_index=0)]),
            dict(ordered_facts=[dict(candidate_id="C1", fact_index=0),
                                dict(candidate_id="C1", fact_index=0)])):
            replies = {model: copy.deepcopy(reply) for model in case.MODELS}
            with self.subTest(reply=reply), self.assertRaises(gate.ContractError):
                self.build(replies=replies)

    def test_one_model_missing_rejected(self):
        with self.assertRaises(gate.ContractError):
            self.build(replies={"bielik": self.replies["bielik"]})

    def test_valid_but_different_graph_rejected(self):
        with self.assertRaises(gate.ContractError):
            self.build(graph=event_graph(True))

    def test_graph_tamper_rejected(self):
        graph = event_graph()
        graph["nodes"][0]["event_id"] = 1
        with self.assertRaises(gate.ContractError):
            self.build(graph=graph)

    def test_packet_tamper_rejected(self):
        bad = copy.deepcopy(self.material)
        bad["facts"][0]["actor_identified"] = True
        with self.assertRaises(gate.ContractError):
            case.build_case(event_graph(), {"System": "complete"}, self.blob,
                gate.ARMS[1], self.result, {"C1": bad},
                model_replies=self.replies, **self.kw)

    def test_case_tamper_rejected_by_renderer(self):
        report = self.build()
        report["automatic_reaction"] = True
        with self.assertRaises(gate.ContractError):
            case.operator_report(report)

    def test_relation_remains_noncausal(self):
        graph = event_graph(True)
        self.prepare(graph)
        report = self.build(graph=graph,
                            coverage={"BITS": "complete", "System": "complete"})
        self.assertGreater(report["structural_edges"], 0)
        self.assertFalse(report["causal_certification"])
        self.assertEqual(report["decision"], "HOLD")
        self.assertIn("nie dowodzi przyczyny", report["next_check"])

    def test_deterministic_case_and_report(self):
        first = self.build()
        second = self.build()
        self.assertEqual(first, second)
        self.assertEqual(case.operator_report(first), case.operator_report(second))

    def test_coverage_empty_is_not_missing(self):
        empty = self.build(coverage={"Security": "empty"})
        missing = self.build(coverage={"Security": "missing"})
        self.assertEqual(empty["gaps"], [])
        self.assertNotEqual(empty["case_sha256"], missing["case_sha256"])


if __name__ == "__main__":
    unittest.main()
