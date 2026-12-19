"""R21 falsification tests for the authenticated advisory classifier."""
import hashlib
import hmac
import unittest
from dataclasses import asdict, replace
from causal21 import Step, Verdict
from causal_integrity21 import canonical, digest, classify_snapshot, SCHEMA

KEY = b"synthetic-test-key-not-for-production" 


class Causal21Contract(unittest.TestCase):
    def setUp(self):
        self.lineage = [Step("case", i, f"context-{i}", 2, 4, f"receipt-{i}") for i in range(2)]
        self.channels = {
            "lineage": self.lineage[:],
            "effects": [replace(r, receipt="") for r in self.lineage],
            "consumed": [replace(r, timestamp=3) for r in self.lineage],
            "receipts": [replace(r, timestamp=2) for r in self.lineage],
        }

    def seal(self):
        m = {"schema": SCHEMA, "caseid": "case", "generation": 7,
             "complete": True, "expected_steps": [0, 1],
             "channels": {k: {"complete": True, "count": len(v),
                              "sha256": digest([asdict(r) for r in v])}
                          for k, v in self.channels.items()}}
        return m, hmac.new(KEY, canonical(m), hashlib.sha256).hexdigest()

    def check(self, expected, seal=None, generation=7, key=KEY):
        m, sig = self.seal() if seal is None else seal
        result = classify_snapshot(m, sig, self.channels, key=key,
                                   expected_caseid="case", expected_generation=generation)
        self.assertEqual(expected, result.verdict, result.reason)

    def test_live(self):
        self.check(Verdict.LIVE)

    def test_matched_decoy(self):
        self.channels["consumed"] = []
        self.check(Verdict.NONLIVE)

    def test_deleted_authority(self):
        seal = self.seal()
        self.channels["consumed"] = []
        self.check(Verdict.HOLD, seal)

    def test_partial_mediation(self):
        self.channels["consumed"].pop()
        self.check(Verdict.HOLD)

    def test_duplicate(self):
        self.channels["lineage"].append(self.lineage[0])
        self.check(Verdict.HOLD)

    def test_effect_mismatch(self):
        self.channels["effects"][0] = replace(self.lineage[0], action=3)
        self.check(Verdict.HOLD)

    def test_foreign_case(self):
        self.channels["receipts"][0] = replace(self.lineage[0], caseid="other")
        self.check(Verdict.HOLD)

    def test_time_inversion(self):
        self.channels["receipts"][0] = replace(self.lineage[0], timestamp=5)
        self.check(Verdict.HOLD)

    def test_replay_generation(self):
        self.check(Verdict.HOLD, generation=8)

    def test_wrong_key(self):
        self.check(Verdict.HOLD, key=b"x"*32)

    def test_missing_effect(self):
        self.channels["effects"].pop()
        self.check(Verdict.HOLD)

    def test_manifest_tamper(self):
        m, sig = self.seal()
        m["generation"] = 8
        self.check(Verdict.HOLD, (m, sig), generation=8)


if __name__ == "__main__":
    unittest.main()
