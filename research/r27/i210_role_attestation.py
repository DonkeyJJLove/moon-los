"""I2.04.14.10: two pinned role keys, signed lab chain (not historical BITS).

Only the fixed synthetic payload is allowed. Separate roles protect against
a single wrong signing key under the trusted-orchestrator assumption.
They do not establish independently administered domains or truthful actors.
"""
import base64
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

PAYLOAD = b"0123456789" * 4
SHA = hashlib.sha256(PAYLOAD).hexdigest()


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _run(openssl, args, data=None):
    return subprocess.run([openssl, *args], input=data, capture_output=True, check=True, timeout=10).stdout


def enroll(openssl, root):
    key = Path(root) / "key.pem"
    pub = Path(root) / "pub.pem"
    if key.exists() or pub.exists():
        raise ValueError("enrollment exists")
    _run(openssl, ["genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out", str(key)])
    pem = _run(openssl, ["pkey", "-in", str(key), "-pubout"])
    pub.write_bytes(pem)
    return pem


def plan_valid(p):
    return (type(p) is dict and set(p) == {"session", "generation", "source_pin", "receiver_pin", "challenge", "sha256", "size"}
            and all(type(p[k]) is str and re.fullmatch("[0-9a-f]{64}", p[k])
                    for k in ("source_pin", "receiver_pin", "challenge"))
            and p["source_pin"] != p["receiver_pin"]
            and all(type(p[k]) is str and re.fullmatch("[A-Za-z0-9._:-]{1,128}", p[k])
                    for k in ("session", "generation"))
            and p["sha256"] == SHA and type(p["size"]) is int and p["size"] == len(PAYLOAD))


def distinct_keys(openssl, first, second):
    """Compare canonical RSA public parameters, not the PEM spelling."""
    try:
        if any(type(x) is not bytes or not 1 <= len(x) <= 2048 for x in (first, second)):
            return False
        args = ["rsa", "-pubin", "-RSAPublicKey_out", "-outform", "DER"]
        return _run(openssl, args, first) != _run(openssl, args, second)
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def source_body(plan):
    return dict(role="source", plan_sha256=digest(canon(plan)), sha256=SHA, size=len(PAYLOAD))


def receiver_body(plan, source):
    return dict(role="receiver", plan_sha256=digest(canon(plan)), source_receipt_sha256=digest(canon(source)),
                sha256=SHA, size=len(PAYLOAD), exclusive_create=True, readback=True)


def sign(openssl, root, body):
    sig = _run(openssl, ["dgst", "-sha256", "-sign", str(Path(root) / "key.pem")], canon(body))
    return dict(body=body, sig=base64.b64encode(sig).decode("ascii"))


def verify(openssl, pem, envelope, expected):
    try:
        if (type(pem) is not bytes or not 1 <= len(pem) <= 2048 or
                type(envelope) is not dict or set(envelope) != {"body", "sig"} or
                type(envelope["body"]) is not dict or canon(envelope["body"]) != canon(expected) or
                type(envelope["sig"]) is not str or len(envelope["sig"]) > 512):
            return False
        sig = base64.b64decode(envelope["sig"], validate=True)
        if len(sig) != 256:
            return False
        with tempfile.TemporaryDirectory() as d:
            k = Path(d) / "pub.pem"
            s = Path(d) / "sig.bin"
            k.write_bytes(pem)
            s.write_bytes(sig)
            _run(openssl, ["dgst", "-sha256", "-verify", str(k), "-signature", str(s)], canon(expected))
        return True
    except (ValueError, TypeError, OSError, subprocess.SubprocessError):
        return False


def source_receipt(openssl, root, plan):
    if not plan_valid(plan) or digest((Path(root) / "pub.pem").read_bytes()) != plan["source_pin"]:
        raise ValueError("source binding")
    return sign(openssl, root, source_body(plan))


def receive(openssl, root, plan, source_pem, source, payload):
    if (not plan_valid(plan) or digest(source_pem) != plan["source_pin"] or
            digest((Path(root) / "pub.pem").read_bytes()) != plan["receiver_pin"] or
            not distinct_keys(openssl, source_pem, (Path(root) / "pub.pem").read_bytes()) or
            not verify(openssl, source_pem, source, source_body(plan)) or
            type(payload) is not bytes or payload != PAYLOAD):
        raise ValueError("source verification")
    # Only for the fixed fixture, never a path or bytes supplied by a model.
    with (Path(root) / "artifact.bin").open("x+b") as f:
        if f.write(payload) != len(payload):
            raise OSError("short write")
        f.flush()
        import os
        os.fsync(f.fileno())
        f.seek(0)
        if f.read(len(payload)+1) != payload:
            raise OSError("readback")
    return sign(openssl, root, receiver_body(plan, source))


def adjudicate(openssl, plan, source_key, receiver_key, source, receiver, seen):
    """Pinned plan and public keys come from enrollment, not candidate data.
    seen is a caller-owned serial in-memory replay set, not durable.
    """
    base = dict(status="HOLD", source_trust_independent=False,
                historical_transfer_causality=False, actor_attribution=False)
    if not plan_valid(plan):
        return dict(base, reason="PLAN")
    if (type(source_key) is not bytes or type(receiver_key) is not bytes or
            digest(source_key) != plan["source_pin"] or digest(receiver_key) != plan["receiver_pin"]):
        return dict(base, reason="PIN")
    if not distinct_keys(openssl, source_key, receiver_key):
        return dict(base, reason="KEY_IDENTITY")
    session = (plan["session"], plan["generation"], plan["challenge"])
    if session in seen:
        return dict(base, reason="REPLAY")
    if not verify(openssl, source_key, source, source_body(plan)):
        return dict(base, reason="SOURCE")
    if not verify(openssl, receiver_key, receiver, receiver_body(plan, source)):
        return dict(base, reason="RECEIVER")
    seen.add(session)
    return dict(base, status="SIGNED_CHAIN_SCOPED", reason=None)
