"""R21 causal evidence classifier. Advisory only; no system I/O.

The caller must supply evidence from an independently verified, complete
snapshot. This module does not authenticate the snapshot itself.
"""
from dataclasses import dataclass
from enum import Enum


class Verdict(str, Enum):
    LIVE = "LIVE"
    NONLIVE = "NONLIVE"
    HOLD = "HOLD"


@dataclass(frozen=True)
class Step:
    caseid: str
    step: int
    context: str
    action: int
    timestamp: int
    receipt: str = ""


@dataclass(frozen=True)
class Result:
    verdict: Verdict
    reason: str


def classify(caseid, lineage, effects, consumed, receipts, *,
             integrity_verified=False, expected_steps=(0, 1)):
    """Classify current instrumented mediation, not arbitrary AI activity.

    receipts contains normalized, independently validated model responses.
    An empty consumed sequence is negative only in a certified complete log.
    Partial mediation is HOLD, not a negative attribution.
    """
    def hold(reason):
        return Result(Verdict.HOLD, reason)

    if integrity_verified is not True:
        return hold("snapshot integrity or completeness unverified")
    try:
        expected = tuple(expected_steps)
        if not caseid or not expected or len(set(expected)) != len(expected):
            return hold("invalid episode contract")

        def index(records):
            out = {}
            for r in records:
                if not isinstance(r, Step) or r.caseid != caseid:
                    raise ValueError("foreign or invalid record")
                if type(r.step) is not int or type(r.action) is not int or type(r.timestamp) is not int or not r.context:
                    raise ValueError("invalid record fields")
                if r.step not in expected or r.step in out:
                    raise ValueError("unexpected or duplicate step")
                out[r.step] = r
            return out

        l, e, c, g = map(index, (lineage, effects, consumed, receipts))
        if set(l) != set(expected) or set(e) != set(expected):
            return hold("missing lineage or effect")
        for k in expected:
            a, b = l[k], e[k]
            if (a.context, a.action, a.timestamp) != (b.context, b.action, b.timestamp):
                return hold("lineage/effect mismatch")
            if k in c:
                q = c[k]
                r = g.get(k)
                if r is None or not a.receipt:
                    return hold("missing consumed response")
                if (q.context, q.action, q.receipt) != (a.context, a.action, a.receipt):
                    return hold("authority mismatch")
                if (r.context, r.action, r.receipt) != (q.context, q.action, q.receipt):
                    return hold("response mismatch")
                if not r.timestamp <= q.timestamp <= a.timestamp:
                    return hold("causal time mismatch")
        if not c:
            return Result(Verdict.NONLIVE, "complete authority log excludes current mediation")
        if set(c) != set(expected):
            return hold("partial mediation")
        if len({l[k].receipt for k in expected}) != len(expected):
            return hold("reused response identity")
        return Result(Verdict.LIVE, "all steps have matching consumption and effect")
    except (TypeError, ValueError, AttributeError, KeyError):
        return hold("malformed or inconsistent evidence")
