"""I2.04.14.12: Linux scoped request attribution, not historical causality.

The kernel reports connection and per-message credentials separately.
The mediator (not the requester) creates a fixed synthetic artifact.
Only a trusted lab harness supplies the socket, expected credentials and root.
No administrative independence, general authorization or durable replay claim.
"""
import os
from pathlib import Path
import socket
import struct
import sys

PAYLOAD = b"0123456789" * 4
CRED = struct.Struct("=iii")
SUPPORTED = sys.platform.startswith("linux") and all(
    hasattr(socket, k) for k in ("SO_PEERCRED", "SO_PASSCRED", "SCM_CREDENTIALS", "SOCK_SEQPACKET")
)


def check_request(conn, expected, lab_root):
    """One bounded frame in a private, already connected lab socket."""
    result = dict(status="HOLD", reason=None, connection_matches=None,
                  sender_matches=None, effect_observed=None,
                  mediator_writes=True, source_trust_independent=False,
                  historical_transfer_causality=False, actor_attribution=False)
    if not SUPPORTED:
        return dict(result, reason="UNSUPPORTED")
    if (type(expected) is not tuple or len(expected) != 3
            or any(type(x) is not int or x < 0 for x in expected) or expected[0] == 0):
        return dict(result, reason="EXPECTED_IDENTITY")
    try:
        # The harness ensures the client waits for this ready byte.
        conn.settimeout(3)
        conn.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)
        peer = CRED.unpack(conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, CRED.size))
        result["connection_matches"] = peer == expected
        conn.sendall(b"R")
        data, ancillary, flags, _ = conn.recvmsg(len(PAYLOAD), socket.CMSG_SPACE(CRED.size))
    except (OSError, ValueError, struct.error):
        return dict(result, reason="OBSERVATION_UNAVAILABLE")
    # Never accept ancillary descriptors or truncated metadata; close any
    # delivered descriptor before rejecting this non-fixture frame.
    for level, kind, value in ancillary:
        if level == socket.SOL_SOCKET and kind == socket.SCM_RIGHTS:
            for fd, in struct.iter_unpack("=i", value[:len(value)//4*4]):
                os.close(fd)
    if not data:
        return dict(result, reason="NO_REQUEST")
    if flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC):
        return dict(result, reason="TRUNCATED")
    if (len(ancillary) != 1 or ancillary[0][:2] != (socket.SOL_SOCKET, socket.SCM_CREDENTIALS)
            or len(ancillary[0][2]) != CRED.size):
        return dict(result, reason="CREDENTIALS_UNAVAILABLE")
    sender = CRED.unpack(ancillary[0][2])
    result["sender_matches"] = sender == expected
    if not result["connection_matches"] or not result["sender_matches"]:
        return dict(result, reason="IDENTITY_MISMATCH")
    if data != PAYLOAD:
        return dict(result, reason="PAYLOAD_MISMATCH")
    try:
        # Only a caller-owned temporary laboratory directory; fixed basename.
        target = Path(lab_root) / "artifact.bin"
        with target.open("x+b") as stream:
            if stream.write(PAYLOAD) != len(PAYLOAD):
                raise OSError("short write")
            stream.flush()
            os.fsync(stream.fileno())
            stream.seek(0)
            if stream.read(len(PAYLOAD)+1) != PAYLOAD:
                raise OSError("readback")
    except FileExistsError:
        return dict(result, reason="PREEXISTING")
    except OSError:
        return dict(result, reason="EFFECT_UNCERTAIN")
    return dict(result, status="MEDIATED_EFFECT_OBSERVED", effect_observed=True)
