"""Read-only R21 evidence envelope adapter.

The trusted caller supplies the key and expected episode/generation from
independent state. This adapter does not create completeness attestations.
"""
import json
from causal21 import Step
from causal_integrity21 import CHANNELS
from causal_report21 import causal_report

MAX_BYTES = 2 * 1024 * 1024
MAX_RECORDS = 4096


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def from_envelope(raw, *, key, caseid, generation):
    """Parse bounded evidence bytes; malformed input yields advisory HOLD."""
    try:
        if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
            raise ValueError("invalid envelope size")
        obj = json.loads(raw, object_pairs_hook=_unique)
        if set(obj) != {"manifest", "signature", "channels"}:
            raise ValueError("invalid envelope fields")
        channels = obj["channels"]
        if set(channels) != set(CHANNELS):
            raise ValueError("invalid channels")
        normalized = {}
        for name in CHANNELS:
            records = channels[name]
            if not isinstance(records, list) or len(records) > MAX_RECORDS:
                raise ValueError("invalid record count")
            normalized[name] = tuple(Step(**r) for r in records)
        return causal_report(caseid=caseid, generation=generation,
                             evidence={"manifest": obj["manifest"],
                                       "signature": obj["signature"],
                                       "channels": normalized, "key": key})
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        report = causal_report()
        report["reason"] = "invalid causal evidence envelope"
        return report
