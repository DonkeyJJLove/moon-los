"""R21 adaptive evidence planning; finite deterministic hypothesis model.

Planning is advisory. It never certifies evidence or authorizes execution.
Costs are supplied by the caller and must be empirically calibrated.
"""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Probe:
    name: str
    cost: int
    outcomes: tuple  # (hypothesis, predicted outcome) pairs


@dataclass(frozen=True)
class Plan:
    status: str
    probe: str | None
    candidates: tuple
    reason: str


def next_probe(hypotheses, probes, observations, *, mandatory=(), budget=0):
    """Choose one affordable probe by expected pair separation per cost.

    Uniform prior over remaining hypotheses. Missing predictions are not
    negative evidence. Mandatory probes precede optional discrimination.
    Caller must authenticate observations and account for actual costs.
    """
    try:
        hs = tuple(hypotheses)
        ps = tuple(probes)
        required = tuple(mandatory)
        if (not hs or len(set(hs)) != len(hs)
                or type(budget) is not int or budget < 0):
            raise ValueError("invalid hypotheses or budget")
        catalog = {}
        for p in ps:
            if (not isinstance(p, Probe) or not p.name or p.name in catalog
                    or type(p.cost) is not int or p.cost <= 0):
                raise ValueError("invalid probe")
            predictions = dict(p.outcomes)
            if len(predictions) != len(p.outcomes) or set(predictions) != set(hs):
                raise ValueError("incomplete or duplicate predictions")
            if any(v is None for v in predictions.values()):
                raise ValueError("unknown prediction")
            catalog[p.name] = (p, predictions)
        if not set(required).issubset(catalog) or not set(observations).issubset(catalog):
            raise ValueError("unknown probe")
        remaining = tuple(h for h in hs if all(
            catalog[name][1][h] == value for name, value in observations.items()))
        if not remaining:
            return Plan("HOLD", None, (), "observations contradict hypothesis model")
        pending = [catalog[n][0] for n in set(required) - set(observations)]
        if pending:
            if sum(p.cost for p in pending) > budget:
                return Plan("HOLD", None, remaining, "mandatory evidence exceeds budget")
            p = min(pending, key=lambda x: (x.cost, x.name))
            return Plan("OBSERVE", p.name, remaining, "mandatory evidence")
        if len(remaining) == 1:
            return Plan("CANDIDATE", None, remaining, "unique modeled hypothesis; certification still required")
        ranked = []
        for name, (p, predictions) in catalog.items():
            if name in observations or p.cost > budget:
                continue
            separated = sum(predictions[a] != predictions[b]
                            for i, a in enumerate(remaining) for b in remaining[i+1:])
            if separated:
                ranked.append((Fraction(separated, p.cost), p.cost, name))
        if not ranked:
            return Plan("HOLD", None, remaining, "no affordable discriminating observation")
        _, _, name = min(ranked, key=lambda x: (-x[0], x[1], x[2]))
        return Plan("OBSERVE", name, remaining, "maximum pair separation per estimated cost")
    except (ValueError, TypeError, KeyError, AttributeError):
        return Plan("HOLD", None, (), "invalid planning input")
