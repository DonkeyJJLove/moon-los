"""I2.04.14.11: bracket a signed fixture with fresh observations.

Only the trusted laboratory caller selects the root and plan. Sampling in a
separate process is not administrative isolation or proof of the writer.
"""
from pathlib import Path
import stat

from research.r27 import i208_artifact_witness as observer
from research.r27 import i210_role_attestation as signatures


def _root_id(root):
    try:
        s = root.lstat()
        if stat.S_ISDIR(s.st_mode) and not observer._link(s):
            return s.st_dev, s.st_ino
    except OSError:
        pass
    return None


def _sample(root, identity):
    if identity is None or _root_id(root) != identity:
        return {"state": "UNAVAILABLE", "size": None, "sha256": None}
    row = observer._read_fresh(root)
    if _root_id(root) != identity:
        return {"state": "UNAVAILABLE", "size": None, "sha256": None}
    return {k: row[k] for k in ("state", "size", "sha256")}


class WitnessSession:
    """Serial, one-shot, in-memory lab session. No authority or durable replay."""

    def __init__(self, openssl, plan, source_key, receiver_key, lab_root):
        if (not signatures.plan_valid(plan) or type(source_key) is not bytes
                or type(receiver_key) is not bytes
                or signatures.digest(source_key) != plan["source_pin"]
                or signatures.digest(receiver_key) != plan["receiver_pin"]
                or not signatures.distinct_keys(openssl, source_key, receiver_key)):
            raise ValueError("untrusted enrollment")
        self._openssl = openssl
        self._plan = dict(plan)
        self._keys = source_key, receiver_key
        self._root = Path(lab_root).absolute()
        self._identity = _root_id(self._root)
        self._before = _sample(self._root, self._identity)
        self._used = False

    def finish(self, source, receiver):
        base = dict(status="HOLD", reason=None, signed_chain=False,
                    plan_sha256=signatures.digest(signatures.canon(self._plan)),
                    witness_trust_independent=False, receiver_causality=False,
                    historical_transfer_causality=False, actor_attribution=False)
        if self._used:
            return dict(base, reason="REPLAY")
        self._used = True
        signed = signatures.adjudicate(self._openssl, self._plan, *self._keys,
                                       source, receiver, set())
        if signed["status"] != "SIGNED_CHAIN_SCOPED":
            return dict(base, reason=signed["reason"])
        before = dict(self._before)
        after = _sample(self._root, self._identity)
        base.update(signed_chain=True, before=before, after=after)
        if (before["state"] not in ("MISSING", "OBSERVED")
                or after["state"] not in ("MISSING", "OBSERVED")):
            return dict(base, reason="OBSERVATION_UNAVAILABLE")
        if after["state"] == "MISSING":
            return dict(base, status="EFFECT_NOT_OBSERVED")
        expected = self._plan["size"], self._plan["sha256"]
        if (after["size"], after["sha256"]) != expected:
            return dict(base, status="CONTENT_MISMATCH")
        if before["state"] == "MISSING":
            return dict(base, status="TRANSITION_OBSERVED")
        if (before["size"], before["sha256"]) == expected:
            return dict(base, status="PREEXISTING_OR_UNCHANGED")
        return dict(base, status="CONTENT_CHANGED_TO_MATCH")
