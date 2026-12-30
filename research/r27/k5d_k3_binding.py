"""O14 deterministic, fail-closed binding for the synthetic O13 envelope."""
import hashlib
import json
import math

from research.r27.k5d_k3_projection import append_to_k3


SCHEMA = "moon-r27-k5d-k3-binding/1"
DOMAIN = b"moon-r27-k5d-k3-binding/1\x00"


def _normalized(value):
    if value is None or type(value) in (bool, int, str):
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("non-finite number")
        return value
    if type(value) in (list, tuple):
        return [_normalized(item) for item in value]
    if type(value) is dict:
        if any(type(key) is not str for key in value):
            raise ValueError("non-string key")
        return {key: _normalized(value[key]) for key in sorted(value)}
    raise ValueError("unsupported value")


def _json_bytes(value):
    return json.dumps(
        _normalized(value), ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode("utf-8")


def _record_bytes(records):
    if type(records) not in (list, tuple):
        raise ValueError("record list required")
    rows = []
    for record in records:
        if type(record) is not dict:
            raise ValueError("record object required")
        rows.append(_json_bytes(record))
    rows.sort()
    return b"[" + b",".join(rows) + b"]"


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _hold(reason):
    return {
        "schema": SCHEMA,
        "status": "HOLD",
        "decision": "HOLD",
        "action": "NONE",
        "actor": None,
        "valid": False,
        "reasons": (reason,),
    }


def _projection_payload(result):
    return {
        "decision": result["decision"],
        "action": result["action"],
        "actor": result["actor"],
        "partial_finding": result["partial_finding"],
        "projection": result["projection"],
    }


def bind_to_k3(report, records):
    """Build O13 and bind it to exact base bytes and canonical record content."""
    try:
        if type(report) is not str:
            raise ValueError("report required")
        record_content = _record_bytes(records)
        result = append_to_k3(report, records)
        base_sha = _sha256(report.encode("utf-8"))
        records_sha = _sha256(record_content)
        projection_sha = _sha256(_json_bytes(_projection_payload(result)))
        binding_sha = _sha256(
            DOMAIN + base_sha.encode("ascii") + b"\x00" +
            records_sha.encode("ascii") + b"\x00" +
            projection_sha.encode("ascii"))
    except (KeyError, TypeError, ValueError):
        return _hold("BINDING_INPUT_INVALID")

    line = (
        "Wiązanie O14: base=%s | records=%s | projection=%s | binding=%s" %
        (base_sha, records_sha, projection_sha, binding_sha))
    return {
        "schema": SCHEMA,
        "decision": "HOLD",
        "action": "NONE",
        "actor": None,
        "valid": True,
        "reasons": (),
        "partial_finding": result["partial_finding"],
        "projection": result["projection"],
        "base_sha256": base_sha,
        "records_sha256": records_sha,
        "projection_sha256": projection_sha,
        "binding_sha256": binding_sha,
        "text": result["text"] + "\n" + line,
    }


def verify_binding(envelope, report, records):
    """Rebuild the whole envelope; any mismatch remains HOLD."""
    try:
        if type(envelope) is not dict:
            raise ValueError("envelope required")
        expected = bind_to_k3(report, records)
        if expected.get("valid") is not True:
            return _hold("BINDING_INPUT_INVALID")
        if set(envelope) != set(expected):
            return _hold("BINDING_MISMATCH")
        if any(envelope[key] != expected[key] for key in expected):
            return _hold("BINDING_MISMATCH")
    except (KeyError, TypeError, ValueError):
        return _hold("BINDING_MISMATCH")
    return {
        "schema": SCHEMA,
        "status": "VALID",
        "decision": "HOLD",
        "action": "NONE",
        "actor": None,
        "reasons": (),
        "binding_sha256": expected["binding_sha256"],
    }
