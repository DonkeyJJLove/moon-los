"""O15 frozen monotonic witness receipt over the synthetic O14 envelope."""
import copy
import unittest
from unittest.mock import patch

import hypotheses_v2 as h
from test_i1_candidate_only import covered
from test_i2_trigger import core
from test_k5c_synthesis import example
from test_k5d_o12_report_adapter import chain, effect
from research.r27.k5d_k3_binding import bind_to_k3
from research.r27.k5d_epoch_receipt import (
    GENESIS, issue_receipt, verify_receipt)


KEY = b"synthetic-o15-witness-key-32bytes!"


class O15EpochReceipt(unittest.TestCase):
    def setUp(self):
        with patch.object(
                h, "plan_l3",
                return_value={"status": "ADVISORY", "proposals": []}), \
                patch.object(h, "request") as transport:
            self.base = h.investigate(
                core(), lambda *args: covered(example()),
                operator_case=True, basis="novel")
        transport.assert_not_called()
        self.records = chain() + [effect()]
        self.bound = bind_to_k3(self.base, self.records)

    def receipt(self, epoch=1, previous=GENESIS, nonce="nonce-1"):
        return issue_receipt(
            self.bound, self.base, self.records, "witness-a",
            epoch, previous, nonce, KEY)

    def verify(self, receipt, minimum=1, previous=GENESIS, **kwargs):
        return verify_receipt(
            receipt, kwargs.get("envelope", self.bound),
            kwargs.get("report", self.base),
            kwargs.get("records", self.records),
            kwargs.get("witness", "witness-a"),
            minimum, previous, kwargs.get("key", KEY))

    def test_p1_current_receipt_is_valid_and_global_hold(self):
        receipt = self.receipt()
        checked = self.verify(receipt)
        self.assertEqual(checked["status"], "VALID")
        self.assertEqual(checked["decision"], "HOLD")
        self.assertEqual(checked["action"], "NONE")
        self.assertIsNone(checked["actor"])

    def test_p2_repeated_verification_is_deterministic(self):
        receipt = self.receipt()
        self.assertEqual(self.verify(receipt), self.verify(receipt))

    def test_p3_next_epoch_chains_to_previous_receipt(self):
        first = self.receipt()
        second = self.receipt(
            epoch=2, previous=first["receipt_sha256"], nonce="nonce-2")
        self.assertEqual(
            self.verify(second, minimum=2, previous=first["receipt_sha256"])[
                "status"], "VALID")

    def test_n1_complete_old_package_is_rejected_by_new_floor(self):
        old_base = self.base + "\\nIdentyfikator formularza: OLD"
        old_bound = bind_to_k3(old_base, self.records)
        old = issue_receipt(
            old_bound, old_base, self.records, "witness-a",
            1, GENESIS, "old-nonce", KEY)
        checked = verify_receipt(
            old, old_bound, old_base, self.records, "witness-a",
            2, GENESIS, KEY)
        self.assertEqual(checked["status"], "HOLD")
        self.assertIn("EPOCH_STALE", checked["reasons"])

    def test_n2_old_receipt_cannot_move_to_new_o14(self):
        old_base = self.base + "\\nIdentyfikator formularza: OLD"
        old_bound = bind_to_k3(old_base, self.records)
        old = issue_receipt(
            old_bound, old_base, self.records, "witness-a",
            1, GENESIS, "old-nonce", KEY)
        self.assertEqual(self.verify(old)["status"], "HOLD")

    def test_n3_tampered_receipt_fields_are_hold(self):
        receipt = self.receipt()
        variants = []
        for key, value in (
                ("witness_id", "witness-b"), ("epoch", 2),
                ("previous_receipt_sha256", "1" * 64),
                ("nonce", "changed"),
                ("binding_sha256", "2" * 64),
                ("mac_sha256", "3" * 64)):
            changed = copy.deepcopy(receipt)
            changed[key] = value
            variants.append(changed)
        for changed in variants:
            self.assertEqual(self.verify(changed)["status"], "HOLD")

    def test_n4_invalid_shape_key_and_epoch_are_hold(self):
        receipt = self.receipt()
        variants = []
        missing = copy.deepcopy(receipt)
        missing.pop("nonce")
        variants.append(missing)
        extra = copy.deepcopy(receipt)
        extra["extra"] = True
        variants.append(extra)
        for changed in variants:
            self.assertEqual(self.verify(changed)["status"], "HOLD")
        for epoch in (0, -1, True, "1"):
            self.assertEqual(
                issue_receipt(
                    self.bound, self.base, self.records, "witness-a",
                    epoch, GENESIS, "nonce", KEY)["status"], "HOLD")
        for bad_key in (b"", b"short", None, "not-bytes"):
            self.assertEqual(
                self.verify(receipt, key=bad_key)["status"], "HOLD")

    def test_n5_forked_previous_receipt_is_hold(self):
        receipt = self.receipt(epoch=2, previous="4" * 64)
        self.assertEqual(
            self.verify(receipt, minimum=2, previous="5" * 64)["status"],
            "HOLD")

    def test_n6_receipt_never_escalates_operationally(self):
        checked = self.verify(self.receipt())
        self.assertEqual(
            (checked["decision"], checked["action"], checked["actor"]),
            ("HOLD", "NONE", None))


if __name__ == "__main__":
    unittest.main()
