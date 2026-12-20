"""Odłożona kontrola R27.003-F1. Uruchom jako moduł z katalogu repozytorium."""
from collections import defaultdict
from itertools import product, pairwise
from math import log
import json
import random
import time
import tracemalloc

from reconstruction27 import SparseKernel, GuardedKernel, EdgeContext, Frame

SEED = 2703101


def generate():
    rng = random.Random(SEED)
    for i in range(100):
        n = (1, 2, 4, 8, 16)[i % 5]
        c = {a: {b: rng.choice((1, 2, 7, 10**9)) for b in range(n)
                 if i % 7 and rng.random() < 0.3} for a in range(n)}
        qs = [([(j, rng.randrange(n+2), rng.randrange(n+2), rng.randint(1, 64))
                for j in range(1+t%4)], 1+t%2) for t in range(100)]
        yield c, qs, (0, 1, 32)[i%3]


def enumerate_all(c, contexts, width):
    n = len(c)

    def edge(a, b):
        row = c.get(a, {})
        return round(log((row.get(b, 0)+0.5)/(sum(row.values())+(n+1)*0.5))*10**12)

    pools = ([], [])
    for j,(obj,a,b,d) in enumerate(contexts):
        direct = edge(a,b)
        penalty = round(log(d)*10**12)
        for path in product(range(n), repeat=width):
            cost = direct - sum(edge(x,y) for x,y in pairwise((a,*path,b)))
            for pool,extra in zip(pools,(0,penalty)):
                pool.append((cost+extra,j,*path,obj))
    return tuple(tuple(sorted(pool)[:2]) for pool in pools)


def revalidate(c, limit):
    m = GuardedKernel(c,"lab","F1",1,limit)
    frame = Frame(m.binding,4,8,2,(EdgeContext(1,0,0,1,2,6,7),))
    before = m.query(frame)
    m.replace(c,"lab","F1",2)
    after = m.query(frame)
    return before.status=="RANKED_NOT_ATTRIBUTED" and after.reason=="BINDING_MISMATCH"


def run():
    totals = defaultdict(lambda: [0,0])
    latencies = []
    milestones = []

    def measure(name, fn, *args):
        cpu,wall = time.process_time_ns(),time.perf_counter_ns()
        value = fn(*args)
        totals[name][1] += time.perf_counter_ns()-wall
        totals[name][0] += time.process_time_ns()-cpu
        return value

    def queries(m, qs, timed):
        result = []
        for q,w in qs:
            t = time.perf_counter_ns()
            result.append(m.query(q,w))
            if timed:
                latencies.append(time.perf_counter_ns()-t)
        return result

    work = measure("prepare",lambda:list(generate()))
    for i,(c,qs,limit) in enumerate(work):
        m = measure("build",SparseKernel,c,limit)
        r = measure("reverse_build",SparseKernel,dict(reversed(list(c.items()))),limit)
        actual = measure("query",queries,m,qs,True)
        perm = measure("reverse_query",queries,r,qs,False)
        ref = measure("oracle",lambda:[enumerate_all(c,q,w) for q,w in qs])
        for j,(a,b,o) in enumerate(zip(actual,perm,ref,strict=True)):
            if not a == b == o:
                return dict(status="FALSIFIED",epoch=i,index=j,actual=a,reverse=b,oracle=o)
        if not measure("revalidate",revalidate,c,limit):
            return dict(status="FALSIFIED",epoch=i,error="binding")
        if i in (0,9,99):
            milestones.append(100*(i+1))

    def memory():
        for c,qs,limit in work:
            m = SparseKernel(c,limit)
            for q,w in qs:
                m.query(q,w)

    tracemalloc.start()
    measure("memory_replay",memory)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return dict(status="VERIFIED",seed=SEED,queries=len(latencies),rankings=2*len(latencies),
                milestones=milestones,epochs=len(work),mismatches=0,
                p99_ns=sorted(latencies)[9899],peak_python_bytes=peak,
                costs={k:dict(cpu_ms=c/1e6,wall_ms=w/1e6) for k,(c,w) in totals.items()})


if __name__ == "__main__":
    print(json.dumps(run()))
