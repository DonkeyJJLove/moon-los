"""Research candidate: two-pass bounded advisory acquisition."""
from dataclasses import dataclass
import time
from causal22_candidate import bind,Marker
from causal22_recovery import recover

@dataclass(frozen=True)
class Case:
    key: str
    generation: str
    current: Marker
    previous: Marker | None = None
    journal: str | None = None
    verified: bool = False

def observe(cases, budget_ns, *, clock=time.perf_counter_ns, recovery=recover):
    """Soft deadline: late results discarded; callbacks cannot be preempted."""
    if type(budget_ns) is not int or budget_ns<0 or not isinstance(cases,(list,tuple)) or len(cases)>4096:
        raise ValueError("invalid budget or batch")
    if any(not isinstance(c,Case) or not isinstance(c.key,str) or not c.key for c in cases):
        raise ValueError("invalid case")
    if len({c.key for c in cases})!=len(cases):
        raise ValueError("duplicate key")
    deadline=clock()+budget_ns
    results={c.key:"HOLD" for c in cases};pending=[]
    for c in cases:
        if clock()>=deadline:break
        if c.verified is not True:continue
        if c.previous is not None:
            v=bind(c.generation,c.previous,c.current,verified=True)
            if clock()<deadline and v=="BOUND":results[c.key]=v
            # Contradictory evidence is not replaced by recovery.
        elif c.journal is not None:
            pending.append(c)
    for c in pending:
        if clock()>=deadline:break
        try:v=recovery(c.journal,c.generation,c.current,verified=True)
        except (OSError,ValueError,TypeError):v="HOLD"
        if clock()<deadline and v=="RECOVERED":results[c.key]=v
    return results
