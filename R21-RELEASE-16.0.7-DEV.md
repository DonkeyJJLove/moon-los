# MOON ŁOŚ 16.0.7 DEV — R21 Causal Semantic Classifier

Status: merged development source, technically qualified on the integration branch; not a production deployment or binary release.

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

[CI run 50504268039](https://github.com/DonkeyJJLove/moon-los/actions/runs/50504268039) qualified commit ad7582aeb484e11ab0807b0dc1844c756ca3019a: 337 full and 63 dedicated tests per platform (Windows and Ubuntu), 800 executions including overlap; Windows build, 23 engine files, 25 pins, 3 assets, 7 separate files, isolated synthetic GUI self-check exit 0. [PR #2](https://github.com/DonkeyJJLove/moon-los/pull/2) merged as b60795d11abe633662f143bb7836cc3dc0d4d05e. Post-merge CI, operator acceptance, real continuous trial and local service tests are separate. No active MOON installation, operational data or credentials are part of this candidate.

## Deployment and rollback

Use the versioned engine16.0.7 directory. Preserve prior binaries, engines,
history and reader identity. Do not overwrite an active installation. Validate
package provenance and rollback compatibility on an isolated copy first.
Production activation and live evidence qualification are separate gates.

## Next research

Connect an independently trusted execution witness and generation authority;
measure external effect/receipt atomicity, crash recovery, replay resistance,
and end-to-end observation cost under matched baselines.

## Component map

| Module | Responsibility |
|---|---|
| causal21.py | Episode classification and temporal binding |
| causal_integrity21.py | Authenticated manifest and channel completeness |
| causal_plan21.py | Budgeted observation selection, advisory only |
| causal_adapter21.py / causal_report21.py | Verdict and report contract |
| causal_source21.py | Bounded strict envelope parsing |
| causal_producer21.py | Closure checks and sealing |
| causal_journal21.py | Transactional local journal and publication |
| causal_reader21.py | Read-only authenticated consumption |
| causal_config21.py | Explicit trusted opt-in configuration |

## Reproduction

Run in an isolated checkout on Windows with Python 3.12 and the documented .NET Framework toolchain:

```powershell
python -B -m unittest discover -v
.\build.ps1
python -B check_package.py
python -B demo_fixture.py
$env:MOON_CHECK_PYTHON = (Get-Command python).Source
$p = Start-Process .\dist\MOON-LOS.exe -ArgumentList '--check' -Wait -PassThru
$p.ExitCode
```

Never deploy the synthetic fixture. Keep the 60-second monitor cadence unchanged. Adaptive probe selection is an advisory component, not a live scheduling change. GUI publication is explicitly marshaled onto its owning control; stale tickets and mismatched trial identity are rejected. The self-check does not dispose a shared WinForms synchronization context.

## Research evidence and limitations

The separate [R21-LIVE experiment](research/r21/live-causal-2026-12-19/README.md) recorded 200/200 correct classifications under trusted complete evidence, 29% false attribution without consumption evidence versus 0% with it, 32/32 intervention pairs, and 24.10% fewer queries. These are scoped experimental results, not production sensitivity or false-positive rates. No general Windows attribution or system-wide performance superiority is established.
