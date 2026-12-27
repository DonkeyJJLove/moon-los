"""I2.04.14.08: bounded artifact observation in a separate lab process.

The caller supplies the trusted lab directory and an independently prepared
expectation. No file path or receipt from a graph/model is accepted.
A separate process is NOT a separate OS security principal. Matching bytes
now do NOT establish that a transfer produced them, or when they arrived.
"""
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

MAX_BYTES = 4 * 1024 * 1024
ARTIFACT = "artifact.bin"


def _identity(s):
    # Windows lstat and fstat may expose different ctime semantics.
    # Compare ctime within each API only, and the common identity across APIs.
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns


def _link(s):
    return stat.S_ISLNK(s.st_mode) or bool(
        getattr(s, "st_file_attributes", 0) & 0x400)


def _observe(root, nonce):
    """Fixed-lab-target observer; return no file content."""
    out = dict(nonce=nonce, state="UNAVAILABLE", size=None, sha256=None)
    try:
        root = Path(root)
        rs = root.lstat()
        if not stat.S_ISDIR(rs.st_mode) or _link(rs):
            return out
        path = root / ARTIFACT
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or _link(before) or before.st_size > MAX_BYTES:
            return dict(out, state="REJECTED")
        with path.open("rb") as stream:
            first = os.fstat(stream.fileno())
            if _identity(first) != _identity(before):
                return dict(out, state="UNSTABLE")
            data = stream.read(MAX_BYTES + 1)
            final = os.fstat(stream.fileno())
        after = path.lstat()
        if (len(data) > MAX_BYTES or len(data) != first.st_size or
                _identity(first) != _identity(final) or _identity(first) != _identity(after) or
                first.st_ctime_ns != final.st_ctime_ns or before.st_ctime_ns != after.st_ctime_ns):
            return dict(out, state="UNSTABLE")
        return dict(out, state="OBSERVED", size=len(data),
                    sha256=hashlib.sha256(data).hexdigest())
    except FileNotFoundError:
        return dict(out, state="MISSING")
    except OSError:
        return out


def _read_fresh(root):
    nonce = secrets.token_hex(16)
    try:
        p = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                            "--observe-lab", str(Path(root).absolute()), nonce],
                           capture_output=True, timeout=5, check=True)
        if len(p.stdout) > 1024:
            raise ValueError("observer output bound")
        row = json.loads(p.stdout)
        if (type(row) is not dict or set(row) != {"nonce", "state", "size", "sha256"}
                or row["nonce"] != nonce):
            raise ValueError("observer protocol")
        if row["state"] == "OBSERVED":
            if (type(row["size"]) is not int or not 0 <= row["size"] <= MAX_BYTES or
                    type(row["sha256"]) is not str or not re.fullmatch("[0-9a-f]{64}", row["sha256"])):
                raise ValueError("observer data")
        elif (row["state"] not in ("MISSING", "UNAVAILABLE", "REJECTED", "UNSTABLE")
              or row["size"] is not None or row["sha256"] is not None):
            raise ValueError("observer status")
        return row
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError):
        return dict(state="UNAVAILABLE", size=None, sha256=None)


def adjudicate(blob, candidate, *, expected_sha256, authority, generation,
               expectation, lab_root):
    """Check separately supplied scope/expected object, then freshly observe it.

    expectation is trusted upstream, not a model response or graph property.
    No observation is made before graph and expectation validation.
    """
    from research.r27 import i207_anchored_graph as a
    expected_fields = {"authority", "generation", "snapshot_sha256", "evidence_nodes",
                       "artifact_sha256", "artifact_size"}
    result = a.verify_graph(blob, candidate, expected_sha256=expected_sha256,
                            authority=authority, generation=generation)
    if (type(expectation) is not dict or set(expectation) != expected_fields
            or (expectation["authority"], expectation["generation"], expectation["snapshot_sha256"])
            != (authority, generation, expected_sha256)
            or type(expectation["artifact_sha256"]) is not str
            or not re.fullmatch("[0-9a-f]{64}", expectation["artifact_sha256"])
            or type(expectation["artifact_size"]) is not int
            or not 1 <= expectation["artifact_size"] <= MAX_BYTES
            or type(expectation["evidence_nodes"]) is not list
            or len(expectation["evidence_nodes"]) != 2
            or any(type(x) is not str for x in expectation["evidence_nodes"])):
        raise a.Error("artifact expectation scope")
    choices = [x for x in result["options"].values()
               if x["relation"] == "reported_transfer_complete"
               and x["evidence_nodes"] == expectation["evidence_nodes"]]
    if len(choices) != 1:
        raise a.Error("artifact expectation relation")
    completion = next((x for x in result["graph"]["nodes"]
                       if x["node_id"] == choices[0]["evidence_nodes"][1]), None)
    if completion is None or completion["bytes_transferred"] != expectation["artifact_size"]:
        raise a.Error("artifact expectation size vs reported transfer")
    started = time.perf_counter_ns()
    observed = _read_fresh(lab_root)
    elapsed = time.perf_counter_ns() - started
    status = observed["state"]
    if status == "OBSERVED":
        status = ("CONTENT_MATCH_AT_READ" if
                  (observed["size"], observed["sha256"]) ==
                  (expectation["artifact_size"], expectation["artifact_sha256"])
                  else "CONTENT_MISMATCH_AT_READ")
    return dict(graph_verification=result["status"], snapshot_sha256=expected_sha256,
                evidence_nodes=choices[0]["evidence_nodes"], reported_completion=True,
                artifact_status=status, observed_size=observed["size"],
                observed_sha256=observed["sha256"], observer_wall_ns=elapsed,
                transfer_causality=False, actor_attribution=False,
                source_trust_independent=False)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "--observe-lab":
        raise SystemExit(2)
    print(json.dumps(_observe(sys.argv[2], sys.argv[3]), ensure_ascii=True))
