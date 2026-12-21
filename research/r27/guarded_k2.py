"""R27.009-GK. Prerejestracja i kod, 21.12.2026, rodzic 88cae8c.

Hipoteza. K2 oszczędza ≥10% mediany sparowanej czasu i CPU także po
walidacji Frame i wystawieniu potwierdzenia. Wymagamy w MOON i Linux
p99 ≤5 ms w każdym przebiegu, 0 różnic pełnych Outcome i rankingów
z niezależnym pełnym sortowaniem oraz 100/100 HOLD po wymianie generacji.
F1 seed 2703101, 10 000 ramek, zwiększenie dystansów o 2, pięć par
naprzemiennych. Jeden proces laboratoryjny do 180 s, 0 tokenów. Przerwać
po różnicy. Bez wnioskowania o LIVE, bez zmiany progów M1 i K2.

Uruchamiać wyłącznie jako osobny proces testowy. Stała epoka służy wyłącznie
do porównania potwierdzeń dwóch wykonań wewnątrz tego procesu.
"""
import json
from statistics import median
from time import perf_counter_ns, process_time_ns
from unittest.mock import patch
from uuid import UUID

import reconstruction27 as r
from research.r27.kernel_1609 import SparseKernel
from research.r27.factorization_f1 import generate, enumerate_all
from research.r27.local_top2 import LocalTop2
from research.r27.replay_008 import check


def prepare():
    for idx, (counts, qs, limit) in enumerate(generate()):
        rows = []
        for q, w in qs:
            contexts = tuple(r.EdgeContext(o,a,b,d+2,1,d+3,d+3) for o,a,b,d in q)
            ref = enumerate_all(counts, [(o,a,b,d+2) for o,a,b,d in q], w)
            rows.append((contexts, w, ref))
        yield idx, counts, limit, rows


def measure(cls, work):
    latency, output = [], []
    with patch.object(r, "SparseKernel", cls), patch.object(r, "uuid4", return_value=UUID(int=1)):
        cpu, start = process_time_ns(), perf_counter_ns()
        for idx, counts, limit, rows in work:
            guard = r.GuardedKernel(counts, "lab", str(idx), 1, limit)
            for ctx, width, _ in rows:
                t = perf_counter_ns()
                frame = r.Frame(guard.binding, 2, 70, width, ctx)
                output.append(guard.query(frame))
                latency.append(perf_counter_ns()-t)
            guard.replace(counts, "lab", str(idx), 2)
            old = guard.query(frame)
            check(old.status == "HOLD" and old.reason == "BINDING_MISMATCH", "generation")
        elapsed = (perf_counter_ns()-start)/1e6
        cpu_ms = (process_time_ns()-cpu)/1e6
    check(len(output) == 10000 and len(work) == 100, "sample")
    for result, ref in zip(output, (ref for *_, rows in work for _,_,ref in rows), strict=True):
        check(result.ranks == ref and result.frame_digest
              and result.status == "RANKED_NOT_ATTRIBUTED", "oracle")
    return output, [elapsed, cpu_ms, sorted(latency)[9899]]


def run():
    t = perf_counter_ns()
    work = list(prepare())
    prep = (perf_counter_ns()-t)/1e6
    variants = [SparseKernel, LocalTop2]
    runs = {c.__name__:[] for c in variants}
    for i in range(5):
        pair = []
        for cls in variants[::(-1 if i%2 else 1)]:
            out, cost = measure(cls, work)
            pair.append(out)
            runs[cls.__name__].append(cost)
        check(pair[0] == pair[1], "receipt")
    savings = [median(1-b[k]/a[k] for a,b in zip(*runs.values())) for k in (0,1)]
    passed = min(savings) >= .10 and max(x[2] for x in runs["LocalTop2"]) <= 5000000
    return dict(passed=passed, prep_oracle_ms=prep, n=10000, mismatches=0,
                hold_per_run=100, fields=["wall_ms","cpu_ms","p99_ns"],
                runs=runs, paired_savings=savings)


if __name__ == "__main__":
    print(json.dumps(run()))
