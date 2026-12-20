"""Reproducible synthetic same-objective benchmark, no live telemetry."""
import argparse,json,random,statistics,time,sys,platform
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from reconstruction27 import SparseKernel,SCALE
from legacy_r26043 import Model
from exhaustive import Exhaustive
class PriorCorrected(Model):
    def __init__(self,counts):super().__init__(counts,scale=SCALE)
    def replace(self,c):
        super().replace(dict(sorted(c.items())))
        self.low=sorted(self.r,key=lambda i:(-self.base[i],i))
def generate():
    rng=random.Random(2700901);result=[]
    for n in (24,48,96):
        for epoch in range(3):
            c={a:{b:rng.randrange(1,1000) for b in rng.sample(range(n),min(n,4+epoch))} for a in range(n)}
            queries=[([(j,rng.randrange(n+1),rng.randrange(n+1),rng.randrange(1,64)) for j in range(3)],w) for _ in range(100) for w in (1,2)]
            result.append((c,queries))
    return result
def run(rounds=7):
    work=generate();expected_count=0;prior_edges=new_edges=0
    for c,qs in work:
        a=PriorCorrected(c);b=SparseKernel(c);o=Exhaustive(c)
        for q,w in qs:
            oracle=tuple(tuple(t) for t in o.query(q,w));assert tuple(tuple(t) for t in a.query(q,w))==b.query(q,w)==oracle
            expected_count+=1
        prior_edges+=a.ops['edge_build'];new_edges+=b.ops['middle_edge_visits']
    times={k:[] for k in ('prior_corrected','new_bounded_sparse','exhaustive_cached')}
    for i in range(rounds):
        classes=[('prior_corrected',PriorCorrected),('new_bounded_sparse',SparseKernel),('exhaustive_cached',Exhaustive)]
        if i%2:classes.reverse()
        for name,cls in classes:
            t=time.process_time_ns()
            for c,qs in work:
                m=cls(c)
                for q,w in qs:m.query(q,w)
            times[name].append((time.process_time_ns()-t)/1e6)
    return dict(seed=2700901,python=platform.python_version(),platform=platform.system(),epochs=len(work),queries=expected_count,rankings=2*expected_count,mismatches=0,rounds=rounds,prior_middle_edge_visits=prior_edges,new_middle_edge_visits=new_edges,median_cpu_ms={k:statistics.median(v) for k,v in times.items()},raw_cpu_ms=times)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rounds',type=int,default=7);a=p.parse_args();print(json.dumps(run(a.rounds),indent=2))
