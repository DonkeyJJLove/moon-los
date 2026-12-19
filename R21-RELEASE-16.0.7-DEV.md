# MOON ŁOŚ 16.0.7 DEV — R21 Causal Semantic Classifier

Status: development candidate, not a production deployment.

## Scope

R21 adds a bounded causal classification path: normalized lineage, effects,
consumption and receipts; authenticated completeness manifest; adaptive probe
selection; advisory report; envelope reader; snapshot producer; transactional
SQLite journal; read-only consumer; explicit opt-in source configuration.

The monitor publishes causal_r21 in its report and the existing operator advice
panel displays the historical advisory verdict. LIVE is scoped to the selected
episode, NONLIVE to a complete observed episode without consumption evidence,
and HOLD to unresolved or unavailable evidence. None authorizes execution.

## Trust boundary

The expected case, generation and key must be supplied by trusted external
instrumentation. The journal cannot independently establish external effect
atomicity, witness completeness or global generation monotonicity. The default
monitor invocation has no configured source and remains HOLD. No Windows-wide
AI attribution, production key distribution or OpenTelemetry superiority is
claimed. The historical research protocol is unchanged.

## Qualification

Run 50501644839 confirmed full Python regression on Windows and Ubuntu and
Windows compilation. Run 50501761380 adds package provenance and isolated UI
self-check; final results must be checked before release. No active MOON
installation, operational data or credentials are part of this candidate.

## Deployment and rollback

Use the versioned engine16.0.7 directory. Preserve prior binaries, engines,
history and reader identity. Do not overwrite an active installation. Validate
package provenance and rollback compatibility on an isolated copy first.
Production activation and live evidence qualification are separate gates.

## Next research

Connect an independently trusted execution witness and generation authority;
measure external effect/receipt atomicity, crash recovery, replay resistance,
and end-to-end observation cost under matched baselines.
