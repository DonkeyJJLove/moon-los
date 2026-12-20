# R23.002 — historical recovery

Reference: actual Windows observation gap during upgrade 16.0.7 → 16.0.8. UI window 1612 = database cycle 1611. Original observation remains immutable.

## Contract

Read original cycle and adjacent cycles in one read-only SQLite snapshot. Bind original row digest, run identity, channel and cursor. Observer session is not source generation. A Windows record number alone cannot certify source generation. Require independently established source continuity (including historical anchor identity and log-clear/rotation evidence); missing historical generation evidence must yield HOLD, not an invented marker.

Acquire bounded historical records between the last valid cursor and a subsequent valid cursor, verify ordering, uniqueness, channel, time bounds and completeness. A zero-length range is a valid candidate only if both endpoints are trusted and coverage is established. Distinguish no recorded events from no activity.

Reclassify a separate candidate projection using the original versioned deterministic classifier and historical prefix. Never overwrite cycles, decisions, original model responses or authorization. Emit a separate advisory receipt with original digest, evidence digest, source continuity status, range and limitations. No automatic mitigation.

## Acceptance

Test empty, nonempty, missing anchor, changed generation, replay, duplicate, truncated range, timestamp ambiguity and denied access. Actual MOON case is not ground truth for historical source generation. If that evidence was never recorded, classify as partial reconstruction / HOLD. Compare with direct read and record costs. No production installation or publication of private event contents during this experiment.
