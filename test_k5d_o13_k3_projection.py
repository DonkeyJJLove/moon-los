"""O13 frozen integration of the O12 projection with synthetic K5C/K3 text."""
import unittest
from unittest.mock import patch

import hypotheses_v2 as h
from test_i1_candidate_only import covered
from test_i2_trigger import core
from test_k5c_synthesis import example
from test_k5d_o12_report_adapter import bridge, chain, effect
from research.r27.k5d_k3_projection import append_to_k3


class O13K3Projection(unittest.TestCase):
    def setUp(self):
        with patch.object(h, "plan_l3", return_value={"status": "ADVISORY", "proposals": []}), \
                patch.object(h, "request") as transport:
            self.base = h.investigate(
                core(), lambda *args: covered(example()),
                operator_case=True, basis="novel")
        transport.assert_not_called()
        self.assertTrue(self.base.startswith("HOLD"))
        self.assertIn("K5C | SYNTEZA DOWODOWA", self.base)
        self.assertIn("K3 | RAPORT OPERATORSKI", self.base)
        self.assertIn("Decyzja K3: HOLD", self.base)

    def test_p1_verified_effect_is_only_a_partial_finding(self):
        result = append_to_k3(self.base, chain() + [effect()])
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(result["action"], "NONE")
        self.assertIsNone(result["actor"])
        self.assertTrue(result["partial_finding"])
        self.assertEqual(result["projection"]["decision"], "VERIFIED_EFFECT")
        self.assertTrue(result["text"].startswith(self.base + "\n\n"))
        self.assertIn("USTALENIE CZĄSTKOWE", result["text"])
        self.assertIn("session-a", result["text"])
        self.assertIn("Decyzja globalna K3: HOLD", result["text"])
        self.assertIn("bez automatycznej reakcji", result["text"])

    def test_n1_legacy_without_session_stays_hold(self):
        rows = chain() + [effect()]
        for row in rows:
            row.pop("session_id")
        result = append_to_k3(self.base, rows)
        self.assertFalse(result["partial_finding"])
        self.assertEqual(result["projection"]["decision"], "HOLD")
        self.assertIn("SESSION_UNBOUND", result["text"])

    def test_n2_changed_or_missing_session_stays_hold(self):
        changed = append_to_k3(
            self.base, chain() + [effect(session="session-b")])
        missing_rows = chain() + [effect()]
        missing_rows[1].pop("session_id")
        missing = append_to_k3(self.base, missing_rows)
        for result in (changed, missing):
            self.assertEqual(result["decision"], "HOLD")
            self.assertFalse(result["partial_finding"])
            self.assertIn("EFFECT_UNVERIFIED", result["projection"]["reasons"])

    def test_n3_stale_effect_stays_hold(self):
        result = append_to_k3(self.base, chain() + [effect(time=5)])
        self.assertFalse(result["partial_finding"])
        self.assertIn("EFFECT_UNVERIFIED", result["projection"]["reasons"])

    def test_n4_multiple_chain_and_local_hold_stay_hold(self):
        multiple = chain() + [effect()] + chain(5, "b", "session-b") + [
            effect(8, 80, "b", "session-b")]
        incomplete = chain() + [effect()] + [
            bridge("job_transfer", 5, 50, "b", "session-b",
                   job_id="job-b", transfer_id="transfer-b"),
            bridge("transfer_object", 6, 60, "b", "session-b",
                   transfer_id="transfer-b", object_id="object-b")]
        for rows in (multiple, incomplete):
            result = append_to_k3(self.base, rows)
            self.assertEqual(result["decision"], "HOLD")
            self.assertFalse(result["partial_finding"])
            self.assertEqual(result["action"], "NONE")

    def test_form_without_k3_or_global_hold_is_rejected(self):
        with self.assertRaises(ValueError):
            append_to_k3("plain text", chain() + [effect()])
        with self.assertRaises(ValueError):
            append_to_k3(
                "K3 | RAPORT OPERATORSKI\nDecyzja K3: ALLOW",
                chain() + [effect()])

    def test_input_report_is_an_exact_prefix(self):
        result = append_to_k3(self.base, chain() + [effect()])
        prefix, separator, _ = result["text"].partition("\n\nK5D | SYNTEZA SESYJNA")
        self.assertEqual((prefix, separator),
                         (self.base, "\n\nK5D | SYNTEZA SESYJNA"))


if __name__ == "__main__":
    unittest.main()
