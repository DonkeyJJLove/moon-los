"""Development-only paired measurement of a second receipt of a benign operation.
One simulator, two imperfect measurements of its state. No assertion of independence
of the underlying evidence. This module is excluded from all installed packages.
"""
from validate_replay import observe,rates,score_idx,quantile,FAMILIES,STAGES
from evidence import corrected,corroborate
import hashlib,random,json,sys,collections,time,statistics

def compare(n,seed,shared):
    rng=random.Random(seed)
    truths=random.Random(seed+1000003)
    clock=random.Random(seed+85234)
    receiver=random.Random(seed+713)
    by_family=collections.defaultdict(lambda:[0]*6)
    changes=collections.Counter()
    other=collections.Counter()
    digest=hashlib.sha256()
    view=hashlib.sha256()
    predicted=hashlib.sha256()
    rows=[];cost=[];lengths=[];latency=[];receipts=0;left=n
    start=time.process_time()
    while left:
        length=min(left,rng.randint(22,147));left-=length
        family=rng.randrange(10 if n in (100,1000,10000) else 12)
        baseline=rng.randint(2,75)
        lengths.append(length)
        block=[0]*12
        for j in range(length):
            sample,truth,delay,recorded=observe(rng,family,j,length,baseline,truths,True)
            elapsed=min(sample[4],max(0,delay+clock.choice([-1,0,0,0,1]))) if clock.random()>.01 else None
            # The stress run forces a common information gap and keeps the seed paired.
            available=receiver.random()>.02
            second=min(sample[4],max(0,delay+receiver.choice([-1,0,0,0,1])))
            receipt=(recorded,second) if available and (not shared or sample[2]!=None) else None
            receipts+=int(receipt!=None)
            digest.update(repr(sample).encode())
            view.update(repr((sample,elapsed,receipt)).encode())
            g=corrected(sample,elapsed)
            tick=time.perf_counter_ns()
            h=corroborate(sample,elapsed,receipt)
            cost.append(time.perf_counter_ns()-tick)
            predicted.update(repr((g,h)).encode())
            changes[str(g)+'->'+str(h)]+=1
            jh=score_idx(h,truth);jg=score_idx(g,truth)
            other[str(jg)+'->'+str(jh)]+=1
            by_family[FAMILIES[family]][jh]+=1
            block[jh]+=1;block[6+jg]+=1
            if h and truth:latency.append(sample[4])
        rows.append(block)
    seconds=time.process_time()-start
    samples=collections.defaultdict(list)
    resample=random.Random(2229)
    if len(rows)>1:
        for i in range(300):
            block=list(map(sum,zip(*resample.choices(rows,k=len(rows)))))
            h,g=rates(block[:6]),rates(block[6:])
            for k in ('coverage','adjusted_recall','fpr','fnr','ber','worst_ber','worst_false','correct','missed'):
                if h[k]!=None:samples[k].append(h[k])
            samples['delta_correct_H_G'].append(h['correct']-g['correct'])
    ci={k:[quantile(v,.025),quantile(v,.975)] for k,v in samples.items()}
    row=list(map(sum,zip(*rows)))
    return dict(block_ci95=ci,n=n,seed=seed,shared=shared,sessions=len(rows),
                lengths=[min(lengths),statistics.median(lengths),max(lengths)],
                inputs=digest.hexdigest(),receipt_input=view.hexdigest(),predictions=predicted.hexdigest(),
                receipt_count=receipts,G=rates(row[6:]),H=rates(row[:6]),families_H=by_family,
                change=changes,confusion_change=other,cpu_s=round(seconds,3),
                H_ms=[quantile(cost,q)/1e6 for q in (.5,.95,.99,1)]+[sum(t>5e6 for t in cost)],
                H_delay_s=[len(latency),quantile(latency,.99),max(latency,default=None)])

if __name__=='__main__':
    n=int(sys.argv[1])
    print(json.dumps(compare(n,89253 if n==60000 else STAGES[n],'--shared' in sys.argv)))
