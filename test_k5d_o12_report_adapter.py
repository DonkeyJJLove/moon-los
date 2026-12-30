"""O12 frozen public report-adapter contract; synthetic records only."""
from itertools import permutations
import unittest

from research.r27.k5d_oracle2 import enumerate_components
from research.r27.k5d_reference import evaluate_components
from research.r27.k5d_report_adapter import build_report


def bridge(kind, record, time, suffix="a", session="session-a", **ids):
    row = dict(scenario_id="o12", session_id=session, kind="bridge",
               bridge=kind, record=record, time=time,
               provenance_id=f"bridge-{record}", provenance_verified=True,
               authority_id=f"authority-{suffix}",
               generation_id=f"generation-{suffix}")
    row.update(ids)
    return row


def chain(start=1, suffix="a", session="session-a"):
    return [
        bridge("job_transfer", start, start * 10, suffix, session,
               job_id=f"job-{suffix}", transfer_id=f"transfer-{suffix}"),
        bridge("transfer_object", start + 1, (start + 1) * 10, suffix, session,
               transfer_id=f"transfer-{suffix}", object_id=f"object-{suffix}"),
        bridge("object_consumer", start + 2, (start + 2) * 10, suffix, session,
               object_id=f"object-{suffix}", consumer_id=f"consumer-{suffix}"),
    ]


def effect(record=4, time=40, suffix="a", session="session-a"):
    return dict(scenario_id="o12", session_id=session, kind="effect",
                record=record, time=time, provenance_id=f"effect-{suffix}",
                provenance_verified=True, authority_id=f"authority-{suffix}",
                generation_id=f"generation-{suffix}", object_id=f"object-{suffix}",
                effect="completed")


class O12ReportAdapter(unittest.TestCase):
    def assert_oracles(self, rows):
        self.assertEqual(evaluate_components(rows), enumerate_components(rows))

    def test_p1_single_verified_session(self):
        rows = chain() + [effect()]
        self.assert_oracles(rows)
        report = build_report(rows)
        self.assertEqual(report["decision"], "VERIFIED_EFFECT")
        self.assertEqual(report["action"], "NONE")
        self.assertIsNone(report["actor"])
        self.assertEqual(report["case"]["session_id"], "session-a")

    def test_n1_legacy_no_session_holds(self):
        rows = chain() + [effect()]
        for row in rows:
            row.pop("session_id")
        self.assert_oracles(rows)
        self.assertEqual(build_report(rows)["reasons"], ("SESSION_UNBOUND",))

    def test_n2_mixed_missing_session_holds(self):
        rows = chain() + [effect()]
        rows[1].pop("session_id")
        self.assert_oracles(rows)
        report = build_report(rows)
        self.assertEqual(report["decision"], "HOLD")
        self.assertIn("EFFECT_UNVERIFIED", report["reasons"])

    def test_n3_changed_effect_session_holds(self):
        rows = chain() + [effect(session="session-b")]
        self.assert_oracles(rows)
        self.assertIn("EFFECT_UNVERIFIED", build_report(rows)["reasons"])

    def test_n4_stale_effect_holds(self):
        rows = chain() + [effect(time=5)]
        self.assert_oracles(rows)
        self.assertIn("EFFECT_UNVERIFIED", build_report(rows)["reasons"])

    def test_n5_multiple_chains_hold(self):
        rows = chain() + [effect()] + chain(5, "b", "session-b") + [
            effect(8, 80, "b", "session-b")]
        self.assert_oracles(rows)
        report = build_report(rows)
        self.assertEqual(report["decision"], "HOLD")
        self.assertIn("CHAIN_CARDINALITY", report["reasons"])

    def test_n6_local_hold_blocks_good_chain(self):
        rows = chain() + [effect()] + [
            bridge("job_transfer", 5, 50, "b", "session-b",
                   job_id="job-b", transfer_id="transfer-b"),
            bridge("transfer_object", 6, 60, "b", "session-b",
                   transfer_id="transfer-b", object_id="object-b"),
        ]
        self.assert_oracles(rows)
        report = build_report(rows)
        self.assertEqual(report["decision"], "HOLD")
        self.assertIn("LOCAL_HOLD_PRESENT", report["reasons"])

    def test_order_is_invariant(self):
        rows = chain() + [effect()]
        expected = build_report(rows)
        passing = sum(build_report(list(order)) == expected for order in permutations(rows))
        self.assertEqual(passing, 24)


if __name__ == "__main__":
    unittest.main()
