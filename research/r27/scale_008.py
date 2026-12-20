"""Pomiar binarnej prognozy zmiany. Bez dostępu do stanu generatora."""
import json
from random import Random
from time import perf_counter_ns, process_time_ns
from research.r27.predictive import ChangeRisk


class Scores:
    def __init__(self):
        self.errors = [0.] * 4
        self.cm = [0] * 4
        self.example = {}

    def add(self, ps, y, index):
        pred = int(ps[0] >= .5)
        self.cm[2*y+pred] += 1
        if pred != y:
            self.example.setdefault("fn" if y else "fp", (index, ps[0], y))
        for i, p in enumerate(ps):
            self.errors[i] += (p-y)**2

    def report(self):
        def div(a, b):
            return a/b if b else None
        tn, fp, fn, tp = self.cm
        fpr, fnr = div(fp, tn+fp), div(fn, tp+fn)
        n = sum(self.cm)
        best = min(self.errors[1:])
        return dict(n=n, tn=tn, fp=fp, fn=fn, tp=tp, fpr=fpr, fnr=fnr,
                    sensitivity=div(tp, tp+fn), hold=0, coverage=div(n, n),
                    ber=None if None in (fpr, fnr) else (fpr+fnr)/2,
                    brier=dict(zip(("M1", "last", "global", "order1"),
                                   (div(x, n) for x in self.errors))),
                    skill=None if not best else 1-self.errors[0]/best,
                    examples=self.example.copy())


def run(seed, noise):
    start, cpu = perf_counter_ns(), process_time_ns()
    model, score, rng = ChangeRisk(), Scores(), Random(seed)
    rows = []
    for i in range(1_000_000):
        p = model.predict(), *model.controls()
        y = rng.getrandbits(1) if noise else int("00010111"[(i+seed+3*(i>=500000))%8])
        if i >= 20:
            score.add(p, y, i)
        model.observe(y)
        if i+1 in (100, 1000, 10000, 100000, 500000, 1000000):
            r = score.report()
            rows.append([i+1, r["fp"], r["fn"], r["skill"]])
    return dict(seed=seed, noise=noise, checkpoints=rows, final=r,
                wall_ms=(perf_counter_ns()-start)/1e6, cpu_ms=(process_time_ns()-cpu)/1e6)


if __name__ == "__main__":
    print(json.dumps([run(seed, noise) for seed in (2700801, 2700802)
                      for noise in (False, True)]))
