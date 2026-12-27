"""Actual local kernel credentials and temporary file effects."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest

from research.r27 import i212_kernel_request as witness

CLIENT = """
import socket, subprocess, sys
with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as s:
    s.settimeout(4)
    s.connect(sys.argv[1])
    assert s.recv(1) == b'R'
    mode = sys.argv[2]
    if mode == 'direct':
        s.sendall(b'0123456789'*4)
    elif mode == 'delegated':
        subprocess.run([sys.executable, '-I', '-B', '-c',
            "import socket,sys; s=socket.socket(fileno=int(sys.argv[1])); s.sendall(b'0123456789'*4); s.close()",
            str(s.fileno())], pass_fds=(s.fileno(),), check=True, timeout=3)
    elif mode == 'wrong':
        s.sendall(b'X'*40)
    elif mode == 'oversized':
        s.sendall(b'0123456789'*5)
"""


@unittest.skipUnless(witness.SUPPORTED, "Linux per-message kernel credentials required")
class KernelRequestTests(unittest.TestCase):
    def run_case(self, mode, *, preexisting=False, wrong_expected=False):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            artifact = root / "artifact.bin"
            if preexisting:
                artifact.write_bytes(b"old")
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as server:
                server.settimeout(4)
                server.bind(str(root / "s"))
                server.listen(1)
                child = subprocess.Popen([sys.executable, "-I", "-B", "-c",
                                          CLIENT, str(root / "s"), mode])
                try:
                    with server.accept()[0] as conn:
                        expected = (os.getpid() if wrong_expected else child.pid,
                                    os.getuid(), os.getgid())
                        result = witness.check_request(conn, expected, root)
                    self.assertEqual(child.wait(timeout=5), 0)
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait(timeout=5)
            data = artifact.read_bytes() if artifact.exists() else None
            self.assertIs(result["source_trust_independent"], False)
            self.assertIs(result["historical_transfer_causality"], False)
            self.assertIs(result["actor_attribution"], False)
            self.assertIs(result["mediator_writes"], True)
            return result, data

    def test_direct(self):
        r, data = self.run_case("direct")
        self.assertEqual(r["status"], "MEDIATED_EFFECT_OBSERVED")
        self.assertIs(r["connection_matches"], True)
        self.assertIs(r["sender_matches"], True)
        self.assertIs(r["effect_observed"], True)
        self.assertEqual(data, witness.PAYLOAD)

    def test_other_sender_same_connection(self):
        r, data = self.run_case("delegated")
        self.assertEqual(r["reason"], "IDENTITY_MISMATCH")
        self.assertIs(r["connection_matches"], True)
        self.assertIs(r["sender_matches"], False)
        self.assertIsNone(data)

    def test_absence(self):
        r, data = self.run_case("none")
        self.assertEqual(r["reason"], "NO_REQUEST")
        self.assertIsNone(data)

    def test_wrong_bytes(self):
        r, data = self.run_case("wrong")
        self.assertEqual(r["reason"], "PAYLOAD_MISMATCH")
        self.assertIs(r["sender_matches"], True)
        self.assertIsNone(data)

    def test_oversized(self):
        r, data = self.run_case("oversized")
        self.assertEqual(r["reason"], "TRUNCATED")
        self.assertIsNone(data)

    def test_wrong_expected(self):
        r, data = self.run_case("direct", wrong_expected=True)
        self.assertEqual(r["reason"], "IDENTITY_MISMATCH")
        self.assertIs(r["connection_matches"], False)
        self.assertIs(r["sender_matches"], False)
        self.assertIsNone(data)

    def test_preexisting(self):
        r, data = self.run_case("direct", preexisting=True)
        self.assertEqual(r["reason"], "PREEXISTING")
        self.assertEqual(data, b"old")
