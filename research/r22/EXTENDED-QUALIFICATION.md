# R22.020 — extended qualification and 16.0.8 candidate gate

Production remains 16.0.7 DEV. Research candidate only; no release promotion.

- R22.013: 50/50 relay/effect controls, one real model call; no independent source attribution.
- R22.014: 20/20 available receipts recovered, 80/80 invalid or absent controls held; controlled journal.
- R22.015: measured marginal costs, file p99 up to 51.396 ms; CPU clock granularity limits interpretation.
- R22.016: 5/12 resolution wins, 7 ties; soft deadline, uncontrolled cache, not strict equal-budget proof.
- R22.017: warm-cache competing strategies; priority sorting outside timer; no universal winner.
- R22.018: meta selector 36776 vs two-pass 38768, synthetic costs.
- R22.019: held-out 480 workloads, two-pass 78008 vs gated 77945, oracle 78011; reject meta selector for this workload.

Candidate architecture: retain R21 trust gates; two-pass acquisition as experimental default; QPC plus logical ordering only within trusted clock/sequence scope; read-only recovery with generation, object and integrity checks; HOLD on missing/conflicting evidence. Never infer source from matching payload. Do not treat recovery as guaranteed. Do not promote synthetic fixtures into production data.

Required next gate: integrate these mechanisms in a separate candidate module with explicit trust contract, tests for malformed inputs, replay, object substitution, incomplete transactions, deadline accounting and independent consumption provenance. Compare against existing R21 on identical frozen inputs and measured acquisition costs. Independent labels and separate trust domain remain open. No version bump, merge, or Windows deployment until regression and qualification. Negative results remain in history.
