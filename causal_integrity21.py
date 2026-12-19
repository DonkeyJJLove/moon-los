"""R21 authenticated episode snapshot gate (advisory, no host I/O).

A trusted producer must attest completeness, not merely sign arbitrary data.
The caller supplies the expected generation from an independent trusted state.
HMAC does not protect against a compromised producer or stolen key.
"""
import hashlib
import hmac
import json
from dataclasses import asdict
from causal21 import Step, Result, Verdict, classify

CHANNELS = ("lineage", "effects", "consumed", "receipts")
SCHEMA = "moon-causal-snapshot/1"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def classify_snapshot(manifest, signature, channels, *, key,
                      expected_caseid, expected_generation):
    """Authenticate and classify the same immutable in-memory evidence copy.

    No negative verdict is allowed on incomplete or unauthenticated input.
    Freshness depends on independently maintained expected_generation.
    """
    def hold(reason):
        return Result(Verdict.HOLD, reason)

    try:
        if not isinstance(key, bytes) or len(key) < 32:
            return hold("missing or insufficient authentication key")
        if type(expected_generation) is not int or expected_generation < 0:
            return hold("invalid expected generation")
        if not isinstance(expected_caseid, str) or not expected_caseid:
            return hold("invalid expected case")
        # Freeze the exact bytes that are authenticated and subsequently used.
        raw_manifest = canonical(manifest)
        m = json.loads(raw_manifest)
        mac = hmac.new(key, raw_manifest, hashlib.sha256).hexdigest()
        if not isinstance(signature, str) or not hmac.compare_digest(mac, signature):
            return hold("manifest authentication failed")
        if (m.get("schema") != SCHEMA or m.get("caseid") != expected_caseid
                or type(m.get("generation")) is not int
                or m["generation"] != expected_generation
                or m.get("complete") is not True):
            return hold("manifest identity, generation or completeness mismatch")
        if set(channels) != set(CHANNELS) or set(m["channels"]) != set(CHANNELS):
            return hold("missing or unexpected evidence channel")
        frozen = {}
        for name in CHANNELS:
            records = tuple(channels[name])
            if any(not isinstance(r, Step) for r in records):
                return hold("invalid evidence record")
            payload = canonical([asdict(r) for r in records])
            meta = m["channels"][name]
            if (meta.get("complete") is not True
                    or type(meta.get("count")) is not int
                    or meta["count"] != len(records)
                    or not hmac.compare_digest(meta["sha256"],
                                               hashlib.sha256(payload).hexdigest())):
                return hold("channel integrity or completeness mismatch: " + name)
            frozen[name] = tuple(Step(**r) for r in json.loads(payload))
        steps = m["expected_steps"]
        if (not isinstance(steps, list) or not steps
                or any(type(s) is not int or s < 0 for s in steps)
                or len(set(steps)) != len(steps)):
            return hold("invalid step contract")
        return classify(expected_caseid, **frozen, integrity_verified=True,
                        expected_steps=tuple(steps))
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return hold("malformed evidence or manifest")
