import copy
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from research.r27 import i210_role_attestation as a


class RoleAttestationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ssl = shutil.which("openssl") or (
            r"C:\Program Files\Git\usr\bin\openssl.exe" if os.name == "nt" else None)
        if not cls.ssl or not Path(cls.ssl).is_file():
            raise unittest.SkipTest("OpenSSL unavailable")
        cls.s = tempfile.TemporaryDirectory()
        cls.r = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.s.cleanup)
        cls.addClassCleanup(cls.r.cleanup)
        cls.sp = a.enroll(cls.ssl, cls.s.name)
        cls.rp = a.enroll(cls.ssl, cls.r.name)
        cls.plan = dict(session="fixture", generation="g1", source_pin=a.digest(cls.sp),
                        receiver_pin=a.digest(cls.rp), challenge="a"*64, sha256=a.SHA, size=40)
        cls.src = a.source_receipt(cls.ssl, cls.s.name, cls.plan)
        cls.rec = a.receive(cls.ssl, cls.r.name, cls.plan, cls.sp, cls.src, a.PAYLOAD)

    def verify(self, plan=None, source=None, receiver=None, sp=None, rp=None, seen=None):
        return a.adjudicate(self.ssl, self.plan if plan is None else plan,
                            self.sp if sp is None else sp, self.rp if rp is None else rp,
                            self.src if source is None else source,
                            self.rec if receiver is None else receiver,
                            set() if seen is None else seen)

    def test_signed_chain_and_non_claims(self):
        out = self.verify()
        self.assertEqual(out["status"], "SIGNED_CHAIN_SCOPED")
        self.assertFalse(out["source_trust_independent"])
        self.assertFalse(out["historical_transfer_causality"])
        self.assertFalse(out["actor_attribution"])

    def test_source_key_cannot_sign_receiver(self):
        rec = a.sign(self.ssl, self.s.name, a.receiver_body(self.plan, self.src))
        self.assertEqual(self.verify(receiver=rec)["reason"], "RECEIVER")

    def test_receiver_key_cannot_sign_source(self):
        src = a.sign(self.ssl, self.r.name, a.source_body(self.plan))
        self.assertEqual(self.verify(source=src)["reason"], "SOURCE")

    def test_pin_substitution_and_single_key(self):
        self.assertEqual(self.verify(sp=self.rp)["reason"], "PIN")
        p = dict(self.plan, receiver_pin=self.plan["source_pin"])
        self.assertEqual(self.verify(plan=p, rp=self.sp)["reason"], "PLAN")

    def test_generation_and_challenge_substitution(self):
        for p in (dict(self.plan, generation="g2"), dict(self.plan, challenge="b"*64)):
            self.assertEqual(self.verify(plan=p)["reason"], "SOURCE")

    def test_tampered_receipt_and_source_link(self):
        rec = copy.deepcopy(self.rec)
        rec["body"]["source_receipt_sha256"] = "0"*64
        self.assertEqual(self.verify(receiver=rec)["reason"], "RECEIVER")
        # Even a valid receiver signature over a different source link fails.
        rec = a.sign(self.ssl, self.r.name, rec["body"])
        self.assertEqual(self.verify(receiver=rec)["reason"], "RECEIVER")

    def test_replay_and_new_generation_fail_closed(self):
        seen = set()
        self.assertEqual(self.verify(seen=seen)["status"], "SIGNED_CHAIN_SCOPED")
        self.assertEqual(self.verify(seen=seen)["reason"], "REPLAY")

    def test_receiver_does_not_overwrite(self):
        with self.assertRaises(FileExistsError):
            a.receive(self.ssl, self.r.name, self.plan, self.sp, self.src, a.PAYLOAD)
        self.assertEqual((Path(self.r.name)/"artifact.bin").read_bytes(), a.PAYLOAD)

    def test_malformed_signature_and_payload(self):
        rec = dict(self.rec, sig="not-base64")
        self.assertEqual(self.verify(receiver=rec)["reason"], "RECEIVER")
        with self.assertRaises(ValueError):
            a.receive(self.ssl, self.r.name, self.plan, self.sp, self.src, b"x"*40)

    def test_both_controlled_keys_negative_control(self):
        # Signatures authenticate keys, not independent truthful observations.
        p = dict(self.plan, generation="unobserved")
        src = a.sign(self.ssl, self.s.name, a.source_body(p))
        rec = a.sign(self.ssl, self.r.name, a.receiver_body(p, src))
        out = self.verify(plan=p, source=src, receiver=rec)
        self.assertEqual(out["status"], "SIGNED_CHAIN_SCOPED")
        self.assertFalse(out["source_trust_independent"])
        self.assertFalse(out["historical_transfer_causality"])

    def test_same_rsa_key_different_pem_alias(self):
        alias = self.sp + b"\n"
        p = dict(self.plan, receiver_pin=a.digest(alias))
        src = a.sign(self.ssl, self.s.name, a.source_body(p))
        rec = a.sign(self.ssl, self.s.name, a.receiver_body(p, src))
        self.assertEqual(self.verify(plan=p, source=src, receiver=rec, rp=alias)["reason"], "KEY_IDENTITY")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/"pub.pem").write_bytes(alias)
            with self.assertRaises(ValueError):
                a.receive(self.ssl, root, p, self.sp, src, a.PAYLOAD)
            self.assertFalse((root/"artifact.bin").exists())
