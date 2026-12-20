"""Wspólne odtworzenie E01. Tylko dane ze sprawdzonych archiwów, bez ekstrakcji."""
import csv
import json
import sys
import tracemalloc
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter_ns, process_time_ns
from zipfile import ZipFile

from research.r27.exhaustive import Exhaustive
from research.r27.legacy_r26043 import fit, masked, stream
from research.r27.predictive import ChangeRisk, ReplayRanker
from research.r27.scale_008 import Scores

ARCHIVE = "c5d2012b7ceeddd6306a2cb1a18c98de96f976213e9f2c5e21d22737fb6053d1"
CONTROL = "bb75809d4dc2fc1e402b6564afd7c43b372a47235321928847a0a0c8dc3eb382"


def check(ok, error):
    if not ok:
        raise ValueError(error)


def pinned(path, expected):
    check(sha256(Path(path).read_bytes()).hexdigest() == expected, "source")
    return ZipFile(path)


def chronology(f, c):
    cycle, stamp = f["cycle"]
    dt = datetime.fromisoformat
    start = dt(f["forecast_utc"])
    rows = [r for r in c["early"] if r[0] == cycle+1]
    check(len(rows) == 1 and rows[0][2] is True, "missing or duplicate")
    _, end, _, empty, _ = rows[0]
    check(dt(stamp) < start < dt(end) <= dt(c["utc"]), "chronology")
    lag = (dt(end)-start).total_seconds()
    ps = [w["next_empty"] for w in f["windows"] if w["seconds"] == 60]
    check(lag <= 60 and len(ps) == 1 and type(ps[0]) is bool and type(empty) is bool,
          "horizon")
    return dict(n=1, lag_s=lag, match=ps[0] == empty)


def sources(path, control):
    with pinned(control, CONTROL) as z:
        first = chronology(json.loads(z.read("forecast47.json")), json.loads(z.read("check.json")))
    with pinned(path, ARCHIVE) as z:
        manifest = z.read("SHA256SUMS").decode().splitlines()
        for row in manifest:
            expected, name = row.split(maxsplit=1)
            check(sha256(z.read(name.removeprefix("./"))).hexdigest() == expected, "manifest")

        def records(name):
            return list(csv.DictReader(z.read("records/"+name+".csv").decode().splitlines()))

        mi = records("mi_registry")
        check(sorted(r["id"] for r in mi) == [f"MI{i:03}" for i in range(1,501)], "MI")
        levels = {r["iteration"]:r["artifact_status"] for r in records("iteration_registry")
                  if r["iteration"] in ("R26.070", "R26.071")}
        check(len(levels) == 2, "registry")
        data = {}
        for prefix in ("", "extra_", "new_"):
            for name, entry in json.loads(z.read("inputs/"+prefix+"benchmark.json")).items():
                check(name not in data and len(entry["seq"]) == 2000, "domain")
                data[name] = entry["seq"]
        check(len(data) == 14, "domains")
        return list(data.values()), dict(control=first, manifest=len(manifest), registry=levels,
                                         definitions=Counter(r["definition_status"] for r in mi))


def adjudicate(ranks, labels):
    # Wzorzec pełnej trajektorii pozostaje poza warstwą prognozy.
    def decode(top):
        if top:
            return [(event, top[0][-1]) for event in top[0][2:-1]]
    a, b = map(decode, ranks)
    target = list(map(tuple, labels))
    check((a is None) == (b is None), "incomplete pair")
    if a is None:
        return Counter(windows=1, empty=1)
    return Counter(windows=1, first_ok=a == target, second_ok=b == target,
                   both_wrong=a != target and b != target, agree=a == b,
                   agree_ok=a == b == target, agree_wrong=a == b != target,
                   type_only=[e for e,o in a] == [e for e,o in target] and a != target)


class Certificate:
    def __init__(self, calibration):
        self.valid = calibration["agree_ok"] >= 3 and not calibration["agree_wrong"]

    def consume(self, decision):
        if not self.valid or not decision["agree"]:
            return Counter(hold=1)
        if decision["agree_wrong"]:
            self.valid = False
            return Counter(accepted=1, revoked=1)
        return Counter(accepted=1, correct=1)


def prepare(data):
    batches, stats, example = [], {}, None
    scores = Scores()
    for width in (1, 2):
        cal, test, cert = Counter(), Counter(), Counter()
        for domain, seq in enumerate(data):
            counts = fit(seq)
            ref = Exhaustive(counts)
            for start in (800, 1400):
                rows = []
                for i, q in enumerate(stream(masked(seq, start, width), width)):
                    key = tuple(q)
                    ranks = tuple(map(tuple, ref.query(key, width)))
                    pos = start+2+5*i
                    outcome = adjudicate(ranks, seq[pos:pos+width])
                    if start == 800:
                        if i == 0:
                            training = Counter()
                        training.update(outcome)
                        cal.update(outcome)
                    else:
                        test.update(outcome)
                        event = gate.consume(outcome)
                        cert.update(event)
                        if event["revoked"] and example is None:
                            example = dict(width=width, domain=domain, step=i,
                                           calibration_ok=training["agree_ok"])
                        if pos+32 < 2000:
                            rows.append((key, ranks))
                if start == 800:
                    gate = Certificate(training)
                    cert["qualified_series"] += gate.valid
            check(len(rows) == 114, "horizon")
            risk = ChangeRisk()
            for i in range(1, len(rows)):
                forecast = risk.predict(), *risk.controls()
                y = int(rows[i][1] != rows[i-1][1])
                if i > 20:
                    scores.add(forecast, y, (width, domain, i))
                risk.observe(y)
            batches.append((counts, width, rows))
        stats[width] = dict(calibration=cal, test=test, sequential=cert)
    return batches, dict(trajectory=stats, counterexample=example, prediction=scores.report())


def measure(batches, mode):
    latency, reuse, outputs = [], 0, []
    cpu, start = process_time_ns(), perf_counter_ns()
    for j, (counts, width, rows) in enumerate(batches):
        engine = ReplayRanker(counts, width, mode)
        epoch = ("lab", j)
        for i, (q, _) in enumerate(rows):
            t = perf_counter_ns()
            outputs.append(engine.query(epoch, i, q))
            latency.append(perf_counter_ns()-t)
        reuse += engine.reused
    wall_ms = (perf_counter_ns()-start)/1e6
    cpu_ms = (process_time_ns()-cpu)/1e6
    check(outputs == [r for _, _, rows in batches for _, r in rows], "oracle")
    return dict(wall_ms=wall_ms, cpu_ms=cpu_ms, reused=reuse, n=len(outputs),
                mismatches=0, p99_ns=sorted(latency)[(99*len(latency)-1)//100])


def benchmark(batches):
    modes = ["full", "last", "M1"]
    costs = {m:[] for m in modes}
    for i in range(5):
        k = i % 3
        for m in modes[k:]+modes[:k]:
            costs[m].append(measure(batches, m))
    result = {}
    for m, runs in costs.items():
        tracemalloc.start()
        try:
            measure(batches, m)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        result[m] = {k:median(r[k] for r in runs) for k in runs[0]}
        result[m].update(peak_python_bytes=peak, runs=runs)
    return result


def replay(path, control):
    start, cpu = perf_counter_ns(), process_time_ns()
    data, audit = sources(path, control)
    batches, report = prepare(data)
    report.update(audit=audit, prep_with_oracle_ms=(perf_counter_ns()-start)/1e6,
                  prep_cpu_ms=(process_time_ns()-cpu)/1e6)
    report["costs"] = benchmark(batches)
    return report


if __name__ == "__main__":
    print(json.dumps(replay(*sys.argv[1:]), ensure_ascii=True))
