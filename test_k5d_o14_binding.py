"""O14 frozen binding of the synthetic O13 section to its exact inputs."""
import copy
import math
import unittest
from unittest.mock import patch

import hypotheses_v2 as h
from test_i1_candidate_only import covered
from test_i2_trigger import core
from test_k5c_synthesis import example
from test_k5d_o12_report_adapter import chain, effect
from research.r27.k5d_k3_binding import bind_to_k3, verify_binding


class O14Binding(unittest.TestCase):
    def setUp(self):
        with patch.object(h, "plan_l3", return_value={"status": "ADVISORY", "proposals": []}), \
                patch.object(h, "request") as transport:
            self.base = h.investigate(
                core(), lambda *args: covered(example()),
                operator_case=True, basis="novel")
        transport.assert_not_called()
        self.records = chain() + [effect()]

    def test_p1_valid_binding_keeps_global_hold(self):
        bound = bind_to_k3(self.base, self.records)
        checked = verify_binding(bound, self.base, self.records)
        self.assertEqual(checked["status"], "VALID")
        self.assertEqual(bound["decision"], "HOLD")
        self.assertEqual(bound["action"], "NONE")
        self.assertIsNone(bound["actor"])
        self.assertIn("Wiązanie O14: base=", bound["text"])

    def test_p2_permutation_of_same_multiset_is_valid(self):
        bound = bind_to_k3(self.base, self.records)
        permuted = list(reversed(self.records))
        rebound = bind_to_k3(self.base, permuted)
        self.assertEqual(bound["records_sha256"], rebound["records_sha256"])
        self.assertEqual(bound["binding_sha256"], rebound["binding_sha256"])
        self.assertEqual(verify_binding(bound, self.base, permuted)["status"], "VALID")

    def test_n1_changed_base_is_hold(self):
        changed = self.base.replace("HOLD", "HOLD ", 1)
        bound = bind_to_k3(self.base, self.records)
        checked = verify_binding(bound, changed, self.records)
        self.assertEqual(checked["status"], "HOLD")
        self.assertIn("BINDING_MISMATCH", checked["reasons"])

    def test_n2_changed_added_or_removed_record_is_hold(self):
        bound = bind_to_k3(self.base, self.records)
        variants = [
            self.records[:-1],
            self.records + [copy.deepcopy(self.records[-1])],
            copy.deepcopy(self.records),
        ]
        variants[-1][0]["authority_id"] = "authority-z"
        for rows in variants:
            with self.subTest(count=len(rows)):
                self.assertEqual(
                    verify_binding(bound, self.base, rows)["status"], "HOLD")

    def test_n3_tampered_envelope_is_hold(self):
        bound = bind_to_k3(self.base, self.records)
        variants = []
        for key, value in (
                ("decision", "ALLOW"),
                ("binding_sha256", "0" * 64),
                ("text", bound["text"] + "x")):
            changed = copy.deepcopy(bound)
            changed[key] = value
            variants.append(changed)
        missing = copy.deepcopy(bound)
        missing.pop("records_sha256")
        variants.append(missing)
        extra = copy.deepcopy(bound)
        extra["unbound"] = True
        variants.append(extra)
        for envelope in variants:
            self.assertEqual(
                verify_binding(envelope, self.base, self.records)["status"], "HOLD")

    def test_n4_complete_section_replay_on_other_k3_is_hold(self):
        bound = bind_to_k3(self.base, self.records)
        other = self.base + "\nOdrębny identyfikator formularza: B"
        self.assertEqual(
            verify_binding(bound, other, self.records)["status"], "HOLD")

    def test_n5_invalid_records_fail_closed(self):
        bad_nan = copy.deepcopy(self.records)
        bad_nan[0]["observed_at"] = math.nan
        for rows in (bad_nan, {"not": "a record list"}, [object()]):
            bound = bind_to_k3(self.base, rows)
            self.assertEqual(bound["decision"], "HOLD")
            self.assertFalse(bound["valid"])
            self.assertIn("BINDING_INPUT_INVALID", bound["reasons"])


if __name__ == "__main__":
    unittest.main()
