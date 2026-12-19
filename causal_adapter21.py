"""R21 advisory adapter. No host I/O, no execution authority.

Planning observations are hints only. A verdict is issued exclusively by
the authenticated snapshot gate, never by a unique modeled hypothesis.
"""
from dataclasses import dataclass
from causal21 import Verdict
from causal_integrity21 import classify_snapshot
from causal_plan21 import next_probe


@dataclass(frozen=True)
class Advisory:
    verdict: str
    reason: str
    next_observation: str | None = None
    candidates: tuple = ()
    schema: str = "moon-causal-advisory/1"


def assess(*, manifest=None, signature=None, channels=None, key=None,
           caseid, generation, hypotheses=(), probes=(), observations=None,
           mandatory=(), budget=0):
    """Return a read-only advisory; HOLD is never execution permission."""
    result = classify_snapshot(manifest, signature, channels, key=key,
                               expected_caseid=caseid,
                               expected_generation=generation)
    if result.verdict != Verdict.HOLD:
        return Advisory(result.verdict.value, result.reason)
    plan = next_probe(hypotheses, probes,
                      {} if observations is None else observations,
                      mandatory=mandatory, budget=budget)
    return Advisory("HOLD", result.reason,
                    plan.probe if plan.status == "OBSERVE" else None,
                    plan.candidates)
