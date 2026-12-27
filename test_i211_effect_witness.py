"""Actual temporary-file operations; synthetic data, not R21 units."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from research.r27 import i210_role_attestation as a
from research.r27 import i211_effect_witness as w


OPENSSL = shutil.which("openssl")


@unittest.skipUnless(OPENSSL, "OpenSSL required")
class EffectWitnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.keys.cleanup)
        cls.source = Path(cls.keys.name) / "source"
        cls.receiver = Path(cls.keys.name) / "receiver"
        cls.source.mkdir()
        cls.receiver.mkdir()
        cls.sp = a.enroll(OPENSSL, cls.source)
        cls.rp = a.enroll(OPENSSL, cls.receiver)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copyfile(self.receiver / "key.pem", self.root / "key.pem")
        shutil.copyfile(self.receiver / "pub.pem", self.root / "pub.pem")
        self.plan = dict(session="fixture", generation=self._testMethodName,
                         source_pin=a.digest(self.sp), receiver_pin=a.digest(self.rp),
                         challenge="a"*64, sha256=a.SHA, size=len(a.PAYLOAD))
        self.src = a.source_receipt(OPENSSL, self.source, self.plan)
        self.fake = a.sign(OPENSSL, self.root, a.receiver_body(self.plan, self.src))
        self.artifact = self.root / "artifact.bin"

    def start(self):
        return w.WitnessSession(OPENSSL, self.plan, self.sp, self.rp, self.root)

    def check_result(self, result, status, signed=True):
        self.assertEqual(result["status"], status)
        self.assertEqual(result["signed_chain"], signed)
        for key in ("witness_trust_independent", "receiver_causality",
                    "historical_transfer_causality", "actor_attribution"):
            self.assertIs(result[key], False)

    def test_signed_false_missing(self):
        self.check_result(self.start().finish(self.src, self.fake), "EFFECT_NOT_OBSERVED")

    def test_signed_false_wrong_bytes(self):
        session = self.start()
        self.artifact.write_bytes(b"wrong")
        self.check_result(session.finish(self.src, self.fake), "CONTENT_MISMATCH")

    def test_signed_false_preexisting(self):
        self.artifact.write_bytes(a.PAYLOAD)
        self.check_result(self.start().finish(self.src, self.fake), "PREEXISTING_OR_UNCHANGED")

    def test_actual_receiver(self):
        session = self.start()
        real = a.receive(OPENSSL, self.root, self.plan, self.sp, self.src, a.PAYLOAD)
        self.check_result(session.finish(self.src, real), "TRANSITION_OBSERVED")

    def test_alternate_writer_indistinguishable(self):
        session = self.start()
        subprocess.run([sys.executable, "-I", "-B", "-c",
                        "from pathlib import Path; import sys; Path(sys.argv[1]).write_bytes(b'0123456789'*4)",
                        str(self.artifact)], check=True, timeout=5)
        self.check_result(session.finish(self.src, self.fake), "TRANSITION_OBSERVED")

    def test_content_changed(self):
        self.artifact.write_bytes(b"old")
        session = self.start()
        self.artifact.write_bytes(a.PAYLOAD)
        self.check_result(session.finish(self.src, self.fake), "CONTENT_CHANGED_TO_MATCH")

    def test_replay_and_wrong_scope(self):
        session = self.start()
        wrong = dict(self.plan, generation="other")
        other = a.source_receipt(OPENSSL, self.source, wrong)
        with patch.object(w.observer, "_read_fresh", side_effect=AssertionError("unexpected read")):
            result = session.finish(other, self.fake)
            self.check_result(result, "HOLD", False)
            self.assertEqual(result["reason"], "SOURCE")
            self.assertEqual(session.finish(self.src, self.fake)["reason"], "REPLAY")

    def test_unavailable_root(self):
        missing = self.root / "missing"
        session = w.WitnessSession(OPENSSL, self.plan, self.sp, self.rp, missing)
        missing.mkdir()
        (missing / "artifact.bin").write_bytes(a.PAYLOAD)
        result = session.finish(self.src, self.fake)
        self.check_result(result, "HOLD")
        self.assertEqual(result["reason"], "OBSERVATION_UNAVAILABLE")

    def test_rejected_non_file(self):
        session = self.start()
        self.artifact.mkdir()
        result = session.finish(self.src, self.fake)
        self.check_result(result, "HOLD")
        self.assertEqual(result["reason"], "OBSERVATION_UNAVAILABLE")

    def test_plan_copy(self):
        session = self.start()
        self.plan["generation"] = "mutated"
        self.check_result(session.finish(self.src, self.fake), "EFFECT_NOT_OBSERVED")
