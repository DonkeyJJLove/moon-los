"""R21 report projection; separate from Windows anomaly classification."""
from dataclasses import asdict
from causal_adapter21 import assess


def causal_report(*, caseid=None, generation=None, evidence=None):
    """No instrumented evidence means HOLD, never NONLIVE.

    Evidence must be provided by a trusted integration, not inferred from
    Windows event counts. No secrets or raw records enter the report.
    """
    if evidence is None or caseid is None or generation is None:
        return {"schema": "moon-causal-advisory/1", "verdict": "HOLD",
                "reason": "instrumented causal evidence unavailable",
                "next_observation": None, "candidates": [],
                "authority": "advisory_only"}
    result = assess(caseid=caseid, generation=generation, **evidence)
    return {**asdict(result), "authority": "advisory_only"}
