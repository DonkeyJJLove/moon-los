"""K2. Testy powtórzone i dodatkowa macierz kontrolna na nowych danych."""
import json
import sys
from random import Random

from research.r27.benchmark_k1 import run, enumerate_all
from research.r27.local_top2 import LocalTop2


def fresh(_paths):
    rng = Random(2700819)
    for i in range(40):
        n = (3, 5, 9, 12)[i%4]
        c = {a:{b:rng.choice((1,1,2,2,9,10**9)) for b in range(n)
                if rng.random() < (i%5)/5} for a in range(n)}
        rows = []
        for j in range(100):
            w = 1+j%2
            q = [(k, rng.randrange(n+3), rng.randrange(n+3), rng.randint(1,64))
                 for k in range(j%7)]
            for x in (q, q[::-1]):
                rows.append((x, w, enumerate_all(c, x, w)))
        yield c, (0, 2, 16, 128)[(i//4)%4], rows


def qualify(report, n):
    return (report["n"] == n and report["mismatches"] == 0
            and min(report["paired_savings"]) >= .1
            and max(r[2] for r in report["measurements"]["LocalTop2"]["runs"]) <= 5000000)


if __name__ == "__main__":
    panels = {"F1":run(candidate=LocalTop2), "fresh":run(candidate=LocalTop2, source=fresh)}
    if sys.argv[1:]:
        panels["history"] = run(sys.argv[1:], candidate=LocalTop2)
    for key, panel in panels.items():
        panel["passed"] = qualify(panel, {"F1":20000, "fresh":8000, "history":3360}[key])
    print(json.dumps(panels))
