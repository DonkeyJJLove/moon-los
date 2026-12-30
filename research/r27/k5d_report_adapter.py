"""O12 public synthetic projection; no host, model, network or product I/O."""
from research.r27.k5d_reference import evaluate_components


SCHEMA = "moon-r27-k5d-report/1"


def build_report(records):
    """Re-evaluate raw records and fail closed at the one-case report boundary."""
    evaluated = evaluate_components(records)
    chains = evaluated.get("chains", ())
    holds = evaluated.get("holds", ())
    reasons = set()
    if evaluated.get("status") != "COMPONENTS":
        reasons.add("EVALUATION_HOLD")
    if holds:
        reasons.add("LOCAL_HOLD_PRESENT")
    if len(chains) != 1:
        reasons.add("CHAIN_CARDINALITY")

    chain = chains[0] if len(chains) == 1 else None
    if chain is not None:
        if not chain.get("session_id"):
            reasons.add("SESSION_UNBOUND")
        if chain.get("effect_verified") is not True:
            reasons.add("EFFECT_UNVERIFIED")

    verified = not reasons
    case = None
    if chain is not None:
        case = {key: chain.get(key) for key in (
            "session_id", "authority_id", "generation_id", "object_id")}
        case["records"] = tuple(chain.get("records", ()))
    return {
        "schema": SCHEMA,
        "decision": "VERIFIED_EFFECT" if verified else "HOLD",
        "action": "NONE",
        "actor": None,
        "case": case,
        "chains": len(chains),
        "holds": len(holds),
        "reasons": tuple(sorted(reasons)),
    }
