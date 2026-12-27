from dataclasses import replace
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from research.r27 import i208_artifact_witness as old
from research.r27 import i209_mediated_effect as new


class MediatedTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.target = self.root / new.TARGET
        self.plan = new.prepare(self.root, "lab-authority", "g1")
        self.session = new.Session(self.root, self.plan)

    def verify_flags(self, out):
        self.assertFalse(out["source_trust_independent"])
        self.assertFalse(out["historical_transfer_causality"])
        self.assertFalse(out["actor_attribution"])

    def same_bytes(self):
        row = old._observe(self.root, "test")
        self.assertEqual(row["sha256"], new.DIGEST)
        self.assertEqual(row["size"], 40)

    def other_process_creates(self):
        subprocess.run([sys.executable, "-I", "-B", "-c",
                        "import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(b'0123456789'*4)",
                        str(self.target)], check=True, timeout=5)

    def test_mediated_creation(self):
        out = self.session.execute(self.plan)
        self.assertEqual(out["status"], "MEDIATED_CREATE_OBSERVED")
        self.assertTrue(out["mediated_create"])
        self.assertTrue(out["evidence"]["ordered"])
        self.same_bytes()
        self.verify_flags(out)

    def test_identical_preexisting_other_process(self):
        self.other_process_creates()
        self.same_bytes()
        out = self.session.execute(self.plan)
        self.assertEqual(out["reason"], "PREEXISTING")
        self.assertFalse(out["mediated_create"])
        self.same_bytes()
        self.verify_flags(out)

    def test_competing_writer_between_checks(self):
        real = new._produce
        def competing(nonce):
            data = real(nonce)
            self.other_process_creates()
            return data
        with patch.object(new, "_produce", side_effect=competing):
            out = self.session.execute(self.plan)
        self.assertEqual(out["reason"], "COMPETING_CREATE")
        self.assertFalse(out["mediated_create"])
        self.same_bytes()
        self.verify_flags(out)

    def test_wrong_scope_rejected_before_producer(self):
        with patch.object(new, "_produce", side_effect=AssertionError("premature producer")):
            for request in (replace(self.plan, authority="other"),
                            replace(self.plan, generation="g2"),
                            replace(self.plan, source="other"),
                            replace(self.plan, receiver=(0, 0)),
                            replace(self.plan, sha256="0"*64)):
                self.assertEqual(self.session.execute(request)["reason"], "PLAN_MISMATCH")
        self.assertFalse(self.target.exists())

    def test_receiver_directory_binding(self):
        with tempfile.TemporaryDirectory() as other:
            with self.assertRaises(ValueError):
                new.Session(other, self.plan)

    def test_replay_even_after_delete(self):
        self.assertTrue(self.session.execute(self.plan)["mediated_create"])
        self.target.unlink()
        self.assertEqual(self.session.execute(self.plan)["reason"], "SESSION_USED")
        self.assertFalse(self.target.exists())

    def test_wrong_source_bytes_abstains(self):
        with patch.object(new, "_produce", return_value=b"x"*40):
            out = self.session.execute(self.plan)
        self.assertEqual(out["reason"], "SOURCE_CONTENT_MISMATCH")
        self.assertFalse(self.target.exists())
        self.verify_flags(out)

    def test_producer_failure_and_no_retry(self):
        with patch.object(new, "_produce", side_effect=OSError("test")):
            out = self.session.execute(self.plan)
        self.assertEqual(out["reason"], "UNAVAILABLE")
        self.assertEqual(self.session.execute(self.plan)["reason"], "SESSION_USED")
        self.assertFalse(self.target.exists())

    def test_same_principal_negative_control(self):
        # Even a successful lab operation cannot establish independent trust.
        # An alternative locally supplied producer function has identical bytes.
        with patch.object(new, "_produce", return_value=new.PAYLOAD):
            out = self.session.execute(self.plan)
        self.assertTrue(out["mediated_create"])
        self.verify_flags(out)
        self.same_bytes()


if __name__ == "__main__":
    unittest.main()
