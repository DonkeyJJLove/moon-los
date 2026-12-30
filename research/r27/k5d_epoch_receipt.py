"""O15 synthetic monotonic witness receipt over an exact O14 envelope."""
import hashlib
import hmac
import json

from research.r27.k5d_k3_binding import verify_binding


SCHEMA = "moon-r27-k5d-epoch-receipt/1"
DOMAIN = b"moon-r27-k5d-epoch-receipt/1\x00"
GENESIS = "0" * 64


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


def _digest(value):
    return (
        type(value) is str and len(value) == 64 and
        all(char in "0123456789abcdef" for char in value))


def _key(value):
    return type(value) is bytes and len(value) >= 32


def _payload(witness_id, epoch, previous, nonce, binding):
    value = {
        "binding_sha256": binding,
        "epoch": epoch,
        "nonce": nonce,
        "previous_receipt_sha256": previous,
        "witness_id": witness_id,
    }
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode("utf-8")


def issue_receipt(envelope, report, records, witness_id, epoch, previous,
                  nonce, witness_key):
    """Issue a deterministic synthetic receipt after rebuilding O14."""
    try:
        checked = verify_binding(envelope, report, records)
        if checked.get("status") != "VALID":
            return _hold("O14_INVALID")
        if type(witness_id) is not str or not witness_id:
            raise ValueError("witness")
        if type(epoch) is not int or epoch <= 0:
            raise ValueError("epoch")
        if not _digest(previous):
            raise ValueError("previous")
        if type(nonce) is not str or not nonce:
            raise ValueError("nonce")
        if not _key(witness_key):
            raise ValueError("key")
        binding = envelope["binding_sha256"]
        if not _digest(binding):
            raise ValueError("binding")
        payload = _payload(witness_id, epoch, previous, nonce, binding)
        mac = hmac.new(witness_key, DOMAIN + payload, hashlib.sha256).hexdigest()
        core = {
            "schema": SCHEMA,
            "witness_id": witness_id,
            "epoch": epoch,
            "previous_receipt_sha256": previous,
            "nonce": nonce,
            "binding_sha256": binding,
            "mac_sha256": mac,
        }
        receipt_hash = hashlib.sha256(json.dumps(
            core, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()
    except (KeyError, TypeError, ValueError):
        return _hold("RECEIPT_INPUT_INVALID")
    core["receipt_sha256"] = receipt_hash
    return core


def verify_receipt(receipt, envelope, report, records, trusted_witness_id,
                   minimum_epoch, expected_previous, witness_key):
    """Verify exact receipt content plus externally supplied monotonic state."""
    try:
        if type(receipt) is not dict:
            raise ValueError("receipt")
        if type(trusted_witness_id) is not str or not trusted_witness_id:
            raise ValueError("trusted witness")
        if type(minimum_epoch) is not int or minimum_epoch <= 0:
            raise ValueError("minimum epoch")
        if not _digest(expected_previous) or not _key(witness_key):
            raise ValueError("trusted state")
        required = {
            "schema", "witness_id", "epoch", "previous_receipt_sha256",
            "nonce", "binding_sha256", "mac_sha256", "receipt_sha256"}
        if set(receipt) != required:
            return _hold("RECEIPT_MISMATCH")
        expected = issue_receipt(
            envelope, report, records, receipt["witness_id"],
            receipt["epoch"], receipt["previous_receipt_sha256"],
            receipt["nonce"], witness_key)
        if set(expected) != required:
            return _hold("RECEIPT_MISMATCH")
        if any(not hmac.compare_digest(str(receipt[key]), str(expected[key]))
               for key in required):
            return _hold("RECEIPT_MISMATCH")
        if receipt["witness_id"] != trusted_witness_id:
            return _hold("WITNESS_MISMATCH")
        if receipt["epoch"] < minimum_epoch:
            return _hold("EPOCH_STALE")
        if receipt["previous_receipt_sha256"] != expected_previous:
            return _hold("CHAIN_MISMATCH")
    except (KeyError, TypeError, ValueError):
        return _hold("RECEIPT_INPUT_INVALID")
    return {
        "schema": SCHEMA,
        "status": "VALID",
        "decision": "HOLD",
        "action": "NONE",
        "actor": None,
        "valid": True,
        "reasons": (),
        "epoch": receipt["epoch"],
        "receipt_sha256": receipt["receipt_sha256"],
    }
