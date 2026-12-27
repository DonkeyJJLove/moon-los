"""I2.04.14.09: controlled, exclusive creation by a lab mediator.

Only a fixed synthetic producer and target are supported. The mediator is
the writer; the producer supplies bytes via its own child pipe. No relation
to historical BITS or actor identity is inferred. Same OS principal, no
independent authority, no durable anti-replay, no atomic filesystem witness.
"""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import time

PAYLOAD = b"0123456789" * 4
SOURCE = "fixture-producer/v1"
TARGET = "artifact.bin"
DIGEST = hashlib.sha256(PAYLOAD).hexdigest()


def _id(s):
    return s.st_dev, s.st_ino


def _safe(s, kind):
    return kind(s.st_mode) and not (stat.S_ISLNK(s.st_mode) or
        getattr(s, "st_file_attributes", 0) & 0x400)


@dataclass(frozen=True)
class Plan:
    authority: str
    generation: str
    source: str
    receiver: tuple
    sha256: str
    size: int


def prepare(root, authority, generation):
    """Trusted harness prepares scope before the trial, never from a model."""
    s = Path(root).lstat()
    if not _safe(s, stat.S_ISDIR) or not s.st_ino:
        raise ValueError("lab receiver")
    if any(type(x) is not str or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", x)
           for x in (authority, generation)):
        raise ValueError("lab scope")
    return Plan(authority, generation, SOURCE, _id(s), DIGEST, len(PAYLOAD))


def _produce(nonce):
    p = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                        "--fixture", nonce], capture_output=True, check=True, timeout=5)
    if len(p.stdout) > 1024:
        raise ValueError("producer size")
    row = json.loads(p.stdout)
    if (type(row) is not dict or set(row) != {"nonce", "source", "hex"}
            or row["nonce"] != nonce or row["source"] != SOURCE
            or type(row["hex"]) is not str or len(row["hex"]) != 80):
        raise ValueError("producer binding")
    return bytes.fromhex(row["hex"])


class Session:
    def __init__(self, root, trusted_plan):
        self.root = Path(root).absolute()
        if type(trusted_plan) is not Plan or trusted_plan != prepare(
                self.root, trusted_plan.authority, trusted_plan.generation):
            raise ValueError("trusted plan")
        self.plan = trusted_plan
        self.used = False

    def execute(self, request):
        """One valid attempt per session, including failures. Do not retry."""
        result = dict(status="HOLD", reason=None, mediated_create=False,
                      source_trust_independent=False, historical_transfer_causality=False,
                      actor_attribution=False, evidence=None)
        if self.used:
            return dict(result, reason="SESSION_USED")
        if type(request) is not Plan or request != self.plan:
            return dict(result, reason="PLAN_MISMATCH")
        self.used = True
        started = time.monotonic_ns()
        try:
            if prepare(self.root, self.plan.authority, self.plan.generation) != self.plan:
                return dict(result, reason="RECEIVER_CHANGED")
            path = self.root / TARGET
            # Initial presence is a distinct negative control. O_EXCL below
            # enforces the decision even when another writer arrives later.
            try:
                path.lstat()
                return dict(result, reason="PREEXISTING")
            except FileNotFoundError:
                pass
            nonce = secrets.token_hex(16)
            data = _produce(nonce)
            received = time.monotonic_ns()
            if len(data) != self.plan.size or hashlib.sha256(data).hexdigest() != self.plan.sha256:
                return dict(result, reason="SOURCE_CONTENT_MISMATCH")
            if prepare(self.root, self.plan.authority, self.plan.generation) != self.plan:
                return dict(result, reason="RECEIVER_CHANGED")
            # Exclusive create, never truncate or overwrite another artifact.
            try:
                file = path.open("x+b")
            except FileExistsError:
                return dict(result, reason="COMPETING_CREATE")
            with file:
                created = time.monotonic_ns()
                before = os.fstat(file.fileno())
                if not _safe(before, stat.S_ISREG) or not before.st_ino:
                    return dict(result, reason="HANDLE_INVALID")
                if file.write(data) != len(data):
                    return dict(result, reason="SHORT_WRITE")
                file.flush()
                os.fsync(file.fileno())
                written = time.monotonic_ns()
                file.seek(0)
                observed = file.read(len(data)+1)
                after = os.fstat(file.fileno())
                checked = time.monotonic_ns()
                named = path.lstat()
                if (not _safe(named, stat.S_ISREG) or _id(before) != _id(after)
                        or _id(after) != _id(named) or after.st_size != len(data)
                        or named.st_size != len(data) or observed != data
                        or not started <= received <= created <= written <= checked):
                    return dict(result, reason="READBACK_MISMATCH")
            return dict(result, status="MEDIATED_CREATE_OBSERVED", reason=None,
                        mediated_create=True,
                        evidence=dict(authority=self.plan.authority, generation=self.plan.generation,
                                      source=self.plan.source, size=len(data),
                                      sha256=hashlib.sha256(observed).hexdigest(),
                                      ordered=True, elapsed_ns=checked-started))
        except (OSError, ValueError, UnicodeError, subprocess.SubprocessError):
            return dict(result, reason="UNAVAILABLE")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--fixture" or not re.fullmatch(
            "[0-9a-f]{32}", sys.argv[2]):
        raise SystemExit(2)
    print(json.dumps(dict(nonce=sys.argv[2], source=SOURCE, hex=PAYLOAD.hex())))
