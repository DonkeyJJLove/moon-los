# R22 — Windows causal witness, stage A

Status: proposed protocol, no results. Baseline 16.0.7 DEV. Scope: isolated benign file effects under Windows, no changes to active monitor, permissions, audit policy or production logs.

Separate actor, witness and adjudicator. Actor writes a benign marker in a private temporary directory; independent witness reads actual file identity/content and records observation time; adjudicator receives blinded episode evidence. A genuine model response alone is not evidence of consumption. Initially use deterministic synthetic responses to qualify instrumentation; real Bielik/GPT-OSS is a separate stage.

Controls: consumed response, independent rule with identical effect and genuine unused response, missing consumption evidence, partial mediation, replay, object substitution, crash before/after effect. Expected HOLD when completeness or identity cannot be established. A file read alone cannot establish causal consumption; independent observation of the decision boundary is required before LIVE can be certified.

Stage A: verify Windows host, model endpoint availability and read-only event sources. Stage B: isolated witness and blinded controls. Stage C: real model and independently instrumented consumption. Stage D: matched-cost evaluation with full-read baseline and independent labels. Record CPU, wall time, I/O, coverage, false attribution and abstention. Do not equate repeated records with independent episodes. Freeze code and labels before evaluation. Preserve negative results. No general Windows attribution claim.

Gate: zero false definitive verdicts in the frozen counterexample suite, report coverage and confidence intervals; no claim of general zero risk. Any unavailable witness yields HOLD. No production activation without separate approval and qualification.
