"""R22 research candidate: fail-closed effect binding, not AI attribution."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Marker:
    generation: str
    object_id: str
    digest: str
    clock_domain: str
    sequence: int
    tick: int

def bind(expected_generation, before, after, *, verified=False):
    """Caller must authenticate provenance, completeness and clock scope.
    BOUND means matching observations only, never LIVE or NONLIVE.
    """
    if verified is not True:
        return "HOLD"
    try:
        if not isinstance(expected_generation,str) or not expected_generation:
            return "HOLD"
        for m in (before,after):
            if not isinstance(m,Marker):
                return "HOLD"
            if m.generation != expected_generation:
                return "HOLD"
            if not all(isinstance(v,str) and v for v in (m.object_id,m.clock_domain)):
                return "HOLD"
            if not isinstance(m.digest,str) or not re.fullmatch(r"[0-9a-f]{64}",m.digest):
                return "HOLD"
            if type(m.sequence) is not int or type(m.tick) is not int or min(m.sequence,m.tick)<0:
                return "HOLD"
        if (before.object_id,before.digest,before.clock_domain)!=(after.object_id,after.digest,after.clock_domain):
            return "HOLD"
        if after.sequence<=before.sequence or after.tick<before.tick:
            return "HOLD"
        return "BOUND"
    except (TypeError,ValueError,AttributeError):
        return "HOLD"
