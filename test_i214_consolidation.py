"""Consolidation controls; all objects and inputs are synthetic."""
import copy
import hashlib
import unittest
from research.r27 import i204_equal_information as gate
from research.r27 import i214_consolidation as c

S = dict(session="fixture", object="object-1", generation="g1")
A, B = "a"*64, "b"*64


def sample(t, sha=A, meta="m1", identity="i1", scope=S):
    return dict(scope=dict(scope), tick=t, state="observed", sha256=sha,
                identity=identity, metadata=meta)


def event(seq=1, t=2, kind="modify", scope=S):
    return dict(sequence=seq, tick=t, kind=kind, scope=dict(scope))


class Consolidation(unittest.TestCase):
    def run_trace(self, events=(), extra=(), final=None, coverage="reported_complete",
                  budget=2, before=None):
        queue = iter(extra)
        self.calls = []
        def read():
            self.calls.append("extra")
            return next(queue)
        def last():
            self.calls.append("final")
            return sample(10) if final is None else final
        return c.collect(S, before or sample(0), events, last, read,
                         coverage=coverage, extra_budget=budget)

    def test_transient_restore(self):
        r = self.run_trace([event()], [sample(3, B)])
        self.assertEqual(r["before"]["sha256"], r["final"]["sha256"])
        self.assertEqual(r["content_observation"], "DIFFERENT_CONTENT_SAMPLED")
        self.assertEqual(self.calls, ["extra", "final"])
        self.assertEqual(r["assessment"], "HOLD")
        self.assertFalse(r["actor_identified"])

    def test_same_bytes_notification_not_no_change(self):
        r = self.run_trace([event()], [sample(3)])
        self.assertEqual(r["content_observation"], "SAME_CONTENT_AT_SAMPLED_INSTANTS")
        self.assertTrue(r["notification_observed"])
        self.assertFalse(r["history_certification"])
        self.assertIn("pozostają możliwe", c.operator_summary(r)["observation"])

    def test_same_bytes_metadata_changed(self):
        r = self.run_trace([event()], [sample(3, meta="m2")])
        self.assertTrue(r["metadata_difference_observed"])
        self.assertFalse(r["causal_certification"])

    def test_identity_change_separate_from_content(self):
        r = self.run_trace([event(kind="replace")], [sample(3, B, identity="i2")])
        self.assertEqual(r["content_observation"], "DIFFERENT_OBJECT_IDENTITIES_SAMPLED")
        self.assertIn("object_identity_changed", r["limitations"])

    def test_missing_and_empty_not_equal(self):
        empty = self.run_trace()
        missing = self.run_trace(coverage="missing")
        self.assertFalse(empty["notification_observed"])
        self.assertFalse(missing["notification_observed"])
        self.assertIn("stream_missing", missing["limitations"])
        self.assertNotEqual(empty["report_sha256"], missing["report_sha256"])

    def test_budget_not_label(self):
        events = [event(i, i+1) for i in range(1, 4)]
        r = self.run_trace(events, [sample(3, B)], budget=1)
        self.assertEqual(self.calls, ["extra", "final"])
        self.assertIn("extra_budget_exhausted", r["limitations"])
        r2 = self.run_trace(events, [sample(3, A)], budget=1)
        self.assertEqual(self.calls, ["extra", "final"])
        self.assertEqual(r["extra_read_count"], r2["extra_read_count"])
        self.assertNotEqual(r["content_observation"], r2["content_observation"])

    def test_budget_zero(self):
        r = self.run_trace([event()], budget=0)
        self.assertEqual(self.calls, ["final"])
        self.assertIn("extra_budget_exhausted", r["limitations"])

    def test_overflow_preserves_known_facts(self):
        r = self.run_trace([event()], [sample(3, B)], coverage="overflow")
        self.assertIn("stream_overflow", r["limitations"])
        self.assertEqual(r["content_observation"], "DIFFERENT_CONTENT_SAMPLED")

    def test_gap_and_time_conflict(self):
        r = self.run_trace([event(1, 4), event(3, 3)], [sample(5), sample(6)])
        self.assertIn("sequence_gap_or_duplicate", r["limitations"])
        self.assertIn("event_time_conflict", r["limitations"])

    def test_foreign_session_cannot_set_clock(self):
        r = self.run_trace([event(t=999, scope=dict(S, session="other"))])
        self.assertIn("stream_session_conflict", r["limitations"])
        self.assertEqual(r["final"]["tick"], 10)
        self.assertEqual(self.calls, ["final"])

    def test_final_cannot_precede_earlier_event(self):
        r = self.run_trace([event(1, 20, "other"), event(2, 2, "other")])
        self.assertIsNone(r["final"])
        self.assertIn("sample_time_conflict", r["limitations"])

    def test_old_read_rejected(self):
        r = self.run_trace([event(t=5)], [sample(4)])
        self.assertIsNone(r["extra_attempts"][0]["sample"])
        self.assertIn("sample_time_conflict", r["limitations"])

    def test_wrong_generation_and_unrelated(self):
        r = self.run_trace([event(scope=dict(S, generation="g2")),
                            event(2, 3, scope=dict(S, object="other"))])
        self.assertEqual(r["unrelated_events"], 2)
        self.assertEqual(self.calls, ["final"])
        self.assertIn("generation_conflict", r["limitations"])

    def test_invalid_sample_and_failed_read_no_retry(self):
        r = self.run_trace([event(1, 2), event(2, 4)],
                           [sample(3, scope=dict(S, generation="g2"))])
        self.assertEqual(self.calls, ["extra", "extra", "final"])
        self.assertIn("read_invalid_or_failed", r["limitations"])
        self.assertEqual([x["sample"] for x in r["extra_attempts"]], [None, None])

    def test_missing_before_and_after(self):
        absent = dict(sample(0), state="missing", sha256=None, identity=None, metadata=None)
        r = self.run_trace(before=absent, final=dict(absent, tick=10))
        self.assertEqual(r["content_observation"], "NO_OBSERVED_CONTENT")
        self.assertIn("before_missing", r["limitations"])
        self.assertIn("sample_missing", r["limitations"])

    def test_untrusted_event_fields_stop_stream(self):
        r = self.run_trace([dict(event(), label="transient")])
        self.assertEqual(self.calls, ["final"])
        self.assertIn("event_invalid_or_failed", r["limitations"])

    def test_cap(self):
        r = self.run_trace((event(i, 2, kind="other") for i in range(c.MAX_EVENTS+2)))
        self.assertEqual(r["stream_events_seen"], c.MAX_EVENTS)
        self.assertIn("event_cap", r["limitations"])
        self.assertEqual(self.calls, ["final"])

    def test_deterministic_digest_and_freeze(self):
        a = self.run_trace([event()], [sample(3, B)])
        b = self.run_trace([event()], [sample(3, B)])
        self.assertEqual(a, b)
        base = sample(0)
        def last():
            base["sha256"] = B
            return sample(4)
        r = c.collect(S, base, [], last, lambda: None,
                      coverage="unknown", extra_budget=0)
        self.assertEqual(r["before"]["sha256"], A)

    def test_reject_bad_budget_before_read(self):
        for budget in (True, -1, 33):
            with self.subTest(budget=budget), self.assertRaises(gate.ContractError):
                self.run_trace(budget=budget)
            self.assertEqual(self.calls, [])

    def test_existing_schedule_packet_model_facts(self):
        r = self.run_trace([event()], [sample(3, B)])
        material, observation = c.evidence_material(r, source="fixture", locator="local-report")
        blob = gate.freeze_record(trial_id="fixture", scenario_id="fixture",
            source_commit="fixture", snapshot_sha256=A, graph_sha256=B, budget_units=1,
            candidates=[dict(candidate_id="C1", check="object_identity", source="fixture",
                             cost_units=1, evidence_ids=["E1"])],
            proposals=[dict(model=m, candidate_id="C1", evidence_ids=["E1"],
                            authority="advisory_only") for m in gate.MODELS])
        pin = hashlib.sha256(blob).hexdigest()
        opts = dict(expected_blob_sha256=pin, expected_budget_units=1)
        result = gate.execute_read_only(blob, gate.ARMS[1], lambda _: observation, **opts)
        packet = gate.evidence_packet(blob, gate.ARMS[1], result, {"C1": material}, **opts)
        report = gate.interpret_packet(packet, lambda _: dict(ordered_facts=[
            dict(candidate_id="C1", fact_index=0)]), expected_packet_sha256=packet["packet_sha256"])
        self.assertEqual(report["claims"][0]["fact"]["content_observation"], "DIFFERENT_CONTENT_SAMPLED")
        self.assertFalse(report["causal_certification"])
        for refs in ([], [dict(candidate_id="C99", fact_index=0)]):
            with self.assertRaises(gate.ContractError):
                gate.interpret_packet(packet, lambda _: dict(ordered_facts=refs),
                                      expected_packet_sha256=packet["packet_sha256"])
        altered = copy.deepcopy(material)
        altered["facts"][0]["actor_identified"] = True
        with self.assertRaises(gate.ContractError):
            gate.evidence_packet(blob, gate.ARMS[1], result, {"C1": altered}, **opts)

    def test_changed_report_rejected(self):
        r = self.run_trace()
        r["actor_identified"] = True
        with self.assertRaises(gate.ContractError):
            c.evidence_material(r, source="fixture", locator="local-report")


if __name__ == "__main__":
    unittest.main()
