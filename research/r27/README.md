# R27 — Evidence Recovery and Algorithmic Consolidation

Base release: 16.0.8 DEV, main 3cc44822c6b94fef6b1c661c63a024c20c3b7289.
R27.001–002 recovered source archives R26.043–046 and the number–name pairs
MI001–MI500 from indexed research summaries. Ten fragments of conditions were
reported; zero complete formal definitions qualified. No name was merged or
declared equivalent. The R26.047–071 packages were not recovered in that
audit. These are provenance limitations, not missing-event observations.

## Contract
Reconstruction only; target precedes observed right endpoint and decision.
Every context supplies the object identifier, left/right event IDs, distance,
left/right times and time of availability. The caller must establish the real
meaning and provenance of these fields. The module checks structure,
generation, model digest, observer, session and a process-local random epoch,
not origin authenticity, same-object continuity, global time or durable replay
protection. Unsupported width, incomplete or stale context => HOLD. A rank
never authorizes execution or certifies AI use.

For n contiguous event IDs, score each edge by rounding 10^12 times the
natural log of (count+0.5)/(row sum+0.5(n+1)); unknown endpoints use n.
The two objectives subtract the direct transition score and optionally the
quantized log distance. Candidate order is a meaningful tie-break.

For width 1 the union of observed outgoing neighbors and observed predecessors
of the endpoint, augmented with two best remaining default candidates in
quantized order, contains TOP-2. For width 2 the candidate tails include two
best default rows, two best observed middle-edge candidates under default
first/final transitions, successors of observed first edges, and observed
predecessors of the right endpoint. All omitted paths are dominated by two
admitted paths under the same ordered integer objective (observed edge
increments are nonnegative); within each tail only the top two prefixes are
needed. The default first-edge contribution is constant even when its value
differs between starting events, hence its middle-edge ordering can be
computed once per generation. No equivalence to unquantized floating point
or arbitrary trajectory length is asserted. LRU eviction only recomputes.
The vocabulary cap (512), per-row total (10^15), context cap (64) and
cache limit (4096 default, max 8192) are engineering limits, not empirical
security thresholds. Limits fail closed at the guarded boundary.

## Reproduce
From repository root: `python -B -m unittest -v test_reconstruction27`;
`python -B research/r27/benchmark.py`; standard full discovery.
The independent exhaustive reference and original historical kernel are
synthetic-comparison code, not installed in the engine. Prior corrected
baseline uses canonical rows and quantized tie order. No customer data,
private context extracts, model keys or operational records included.

## New research directions — R27.003+
1. Dynamic quotient equivalence under drift: partition refinement, stale
   certificate rejection, split/merge cost and full-model comparison.
2. Actual cost calibration: independent instrumentation of acquisition,
   certificate maintenance, latency, memory and opportunity costs, with
   preregistered budgets and paired held-out streams.
3. Temporal/causal evidence: independent consumption witness, persistent
   monotonic epoch, object identity attestation, publication atomicity, and
   observer falsification; do not infer missing data from silence.
4. Mapping to Windows semantics: versioned vocabulary, real adapter and
   read-only shadow evaluation; hold all incomplete sources.
5. Equal-task OpenTelemetry comparison: same raw source/time/budget, actual
   OpenTelemetry Collector plus an explicitly defined reconstruction layer.
   Keep collection throughput separate from inference and evidence cost.
6. Independent live actor/non-actor labels, blind operator evaluation,
   72 h actual run, drift, precision/recall, FPR/FNR/BER, p99 latency;
   treat abstentions separately. No current evidence qualifies production.
