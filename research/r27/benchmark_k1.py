"""Zamrożone porównanie K1 z silnikiem wydania na wspólnych wejściach."""
import json
import sys
import tracemalloc
from statistics import median
from time import perf_counter_ns, process_time_ns

from research.r27.kernel_1609 import SparseKernel
from research.r27.factorization_f1 import generate, enumerate_all
from research.r27.replay_008 import check, sources, Exhaustive, fit, stream, masked
from research.r27.streaming_top2 import StreamingKernel


def workload(paths):
    if paths:
        data, _ = sources(*paths)
        for seq in data:
            c = fit(seq)
            ref = Exhaustive(c)
            qs = [(q, w) for w in (1, 2) for q in stream(masked(seq, width=w), w)]
            yield c, 4096, [(q, w, tuple(map(tuple, ref.query(q, w)))) for q,w in qs]
    else:
        for c, qs, limit in generate():
            yield c, limit, [(x, w, enumerate_all(c, x, w))
                             for q,w in qs for x in (q, q[::-1])]


def measure(cls, work):
    latency, values = [], []
    cpu, start = process_time_ns(), perf_counter_ns()
    for c, limit, rows in work:
        kernel = cls(c, limit)
        for q, w, _ in rows:
            tick = perf_counter_ns()
            values.append(kernel.query(q, w))
            latency.append(perf_counter_ns()-tick)
    wall_ms = (perf_counter_ns()-start)/1e6
    cpu_ms = (process_time_ns()-cpu)/1e6
    for i, (_, _, expected) in enumerate(r for _, _, rows in work for r in rows):
        check(values[i] == expected, f"{cls.__name__} mismatch {i}")
    return [wall_ms, cpu_ms, sorted(latency)[(99*len(latency)-1)//100]]


def run(paths=(), candidate=StreamingKernel, source=workload):
    start = perf_counter_ns()
    work = list(source(paths))
    prep_ms = (perf_counter_ns()-start)/1e6
    variants = [SparseKernel, candidate]
    runs = {cls:[] for cls in variants}
    for i in range(10):
        for cls in variants[::(-1 if i%2 else 1)]:
            runs[cls].append(measure(cls, work))
    stats = {}
    for cls in variants:
        tracemalloc.start()
        try:
            measure(cls, work)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        stats[cls.__name__] = dict(peak_python_bytes=peak, runs=runs[cls],
                                   medians=list(map(median, zip(*runs[cls]))))
    savings = [median(1-b[k]/a[k] for a,b in zip(*runs.values())) for k in (0, 1)]
    return dict(prep_oracle_ms=prep_ms, n=sum(len(rows) for _,_,rows in work),
                fields=["wall_ms", "cpu_ms", "p99_ns"], mismatches=0,
                measurements=stats, paired_savings=savings)


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1:])))
