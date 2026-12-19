"""R21 trusted snapshot serialization.

Closure records must originate from the trusted execution instrumentation,
not from counting the snapshot being sealed. This module is not itself
an independent witness or a transactional database collector.
"""
import hashlib
import hmac
from dataclasses import dataclass, asdict
from causal21 import Step
from causal_integrity21 import CHANNELS, SCHEMA, canonical, digest


@dataclass(frozen=True)
class Closure:
    caseid: str
    generation: int
    channel: str
    count: int
    sha256: str
    closed: bool


def seal_episode(*, caseid, generation, expected_steps, channels, closures, key):
    """Return canonical envelope bytes or raise on unverified closure.

    Caller is the trusted producer and must obtain closure records from
    an independent committed journal. Never derive them from input rows.
    """
    if not isinstance(key, bytes) or len(key) < 32:
        raise ValueError("invalid signing key")
    if not isinstance(caseid, str) or not caseid or type(generation) is not int or generation < 0:
        raise ValueError("invalid episode identity")
    steps = tuple(expected_steps)
    if not steps or any(type(i) is not int or i < 0 for i in steps) or len(set(steps)) != len(steps):
        raise ValueError("invalid expected steps")
    if set(channels) != set(CHANNELS) or set(closures) != set(CHANNELS):
        raise ValueError("missing or unexpected channel")
    payload, metadata = {}, {}
    for name in CHANNELS:
        records = tuple(channels[name])
        closure = closures[name]
        if (not isinstance(closure, Closure) or closure.closed is not True
                or closure.caseid != caseid or closure.channel != name
                or type(closure.generation) is not int or closure.generation != generation
                or type(closure.count) is not int or closure.count != len(records)):
            raise ValueError("closure mismatch: " + name)
        if any(not isinstance(r, Step) or r.caseid != caseid or r.step not in steps for r in records):
            raise ValueError("foreign evidence: " + name)
        if len({r.step for r in records}) != len(records):
            raise ValueError("duplicate step: " + name)
        payload[name] = [asdict(r) for r in records]
        checksum = digest(payload[name])
        if not isinstance(closure.sha256, str) or not hmac.compare_digest(checksum, closure.sha256):
            raise ValueError("closure digest mismatch: " + name)
        metadata[name] = {"complete": True, "count": len(records), "sha256": checksum}
    for name in ("lineage", "effects"):
        if {r["step"] for r in payload[name]} != set(steps):
            raise ValueError("incomplete mandatory steps: " + name)
    manifest = {"schema": SCHEMA, "caseid": caseid, "generation": generation,
                "complete": True, "expected_steps": list(steps), "channels": metadata}
    signature = hmac.new(key, canonical(manifest), hashlib.sha256).hexdigest()
    return canonical({"manifest": manifest, "signature": signature, "channels": payload})
