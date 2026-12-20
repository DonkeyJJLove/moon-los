# R27 — results of integrated 16.0.9 DEV candidate

Linux / Python 3.12.16; locally measured, synthetic unless stated otherwise. Baseline 16.0.8: 351 discovered, 350 passed, one skipped. Updated candidate: 361 discovered, 360 passed, one skipped (Windows-only). Ten dedicated reconstruction tests passed. 530 binary matrices (33,376 queries), 100 seeded randomized matrices (10,000 queries), 729 width-2 checks with one-slot cache; no ranking discrepancies. Historical replay: 14 domains, 3,360 queries / 6,720 rankings, zero mismatches; same prior datasets, not independent data or new measured live acquisition. Both original R26.043 counterexamples reproduced and corrected. 56 synthetic version-switch directions 16.0.2–16.0.9, with history preserved.

Benchmark: nine synthetic model epochs, 1,800 paired queries / 3,600 rankings, no mismatches; seven sequential CPU measurement rounds per implementation, median includes model build + query. No guard cost included. Prior corrected kernel is R27.002 sparse algorithm (same score, canonical rows, quantized tie order); exhaustive reference caches exhaustive local enumerations. Middle edge visits 173376 → 2520. Median CPU 195.157 ms → 175.813 ms; exhaustive cached 1455.078 ms. Only this fixture, not whole system or wall-time, not OpenTelemetry.

Raw benchmark record:

```json
{
  "seed": 2700901,
  "python": "3.12.16",
  "platform": "Linux",
  "epochs": 9,
  "queries": 1800,
  "rankings": 3600,
  "mismatches": 0,
  "rounds": 7,
  "prior_middle_edge_visits": 173376,
  "new_middle_edge_visits": 2520,
  "median_cpu_ms": {
    "prior_corrected": 195.156912,
    "new_bounded_sparse": 175.812848,
    "exhaustive_cached": 1455.077617
  },
  "raw_cpu_ms": {
    "prior_corrected": [
      181.902796,
      187.081465,
      192.746443,
      195.156912,
      232.142649,
      245.558666,
      226.007274
    ],
    "new_bounded_sparse": [
      166.580167,
      170.423959,
      181.102742,
      175.812848,
      221.70843,
      164.212431,
      239.721477
    ],
    "exhaustive_cached": [
      1437.779974,
      1442.498443,
      1406.156072,
      1526.182848,
      1473.66336,
      1538.615986,
      1455.077617
    ]
  }
}
```

Windows build and UI verification, deployment and real trial are distinct gates; local Linux execution does not pass them. No host configuration or process modified.
