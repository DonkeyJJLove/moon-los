"""Independent-of-live-data scale controls for benign, synthetic job journals.

Each record represents one operation. Sessions have their own load and history.
Labels describe the simulator outcome, never the identity of an agent.
"""
import json,sys,random,time,math,hashlib,statistics,collections
from evidence import evaluate,cycle_state,corrected
from monitor3 import priority

STAGES={100:7057,1000:7133,10000:7573,100000:7699,500000:7883,50000:9137}
FAMILIES=('steady','gradual','step','periodic','pulse','loss','reset','delay','reversible','overload','other_app','shift')
def ratio(a,b):return round(a/b,7) if b else None
def rates(row):
    tp,tn,fp,fn,ap,an=row;p=tp+fn+ap;n=tn+fp+an
    fpr=ratio(fp,tn+fp);fnr=ratio(fn,tp+fn)
    return dict(n=p+n,matrix=row,fpr=fpr,fnr=fnr,ber=(fpr+fnr)/2 if None not in (fpr,fnr) else None,
        precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fn+fp),
        coverage=ratio(tp+tn+fp+fn,n+p),correct=ratio(tp+tn,p+n),
        adjusted_recall=ratio(tp,p),missed=ratio(fn+ap,p),explicit_false=ratio(fp,n),worst_false=ratio(fp+an,n),
        worst_ber=((fn+ap)/p+(fp+an)/n)/2 if n*p else None)
def quantile(values,q):return sorted(values)[math.ceil(len(values)*q)-1] if values else None
def score_idx(pred,truth):return (4 if truth else 5) if pred is None else (0 if truth else 2) if pred else (3 if truth else 1)
def observe(rng,family,j,length,baseline,arbiter,extra=False):
    frac=j/length
    drift=[1,1+frac,1+int(frac>.5),1+.45*math.sin(12*frac),1+5*(j%40==3),1,1,1,1+(.25<frac<.66),3,1.3,1.8][family]
    expected=rng.randrange(2,20)
    latent=arbiter.random()<(.32 if family in (9,11) else .14)
    late=latent and arbiter.random()<.45
    visible=rng.random()>(.32 if family==5 else .22 if family==9 else .035)
    recorded=visible and rng.random()>.02
    actual=expected+int(latent and not late)
    # Independent benign changes can converge on the same recorded state.
    if rng.random()<(.07 if family>=10 else .012):actual=expected+int(actual==expected)
    delay=arbiter.randint(61,205) if late else arbiter.randint(2,60)
    age=delay+(rng.randint(0,55) if family==7 else 0)
    count=max(0,int(rng.gauss(baseline*drift+latent*12,6))) if visible else None
    rank=priority(dict(defender_1116=0,critical=0,errors=int(rng.random()<(.4 if latent else .015)),gap=not visible))
    result=(count,expected,actual if recorded else None,visible,age,60,None if rank==-1 else int(rank>0)),latent,delay
    return result+(actual,) if extra else result
def bench(n):
    seed=STAGES[n]
    rng=random.Random(seed);truth_rng=random.Random(seed+1000003);left=n;lengths=[];clock=random.Random(seed+85234)
    conf={k:[0]*6 for k in 'ABCDEG'};perf={k:[] for k in conf}
    cpu=time.process_time();wall=time.perf_counter();paired=[];features=[];latency=[];profiles=collections.Counter()
    improved=collections.defaultdict(lambda:[0]*6)
    other=[]
    by_family=collections.defaultdict(lambda:[0]*6)
    digest=hashlib.sha256();predictions=hashlib.sha256()
    while left:
        length=min(left,rng.randint(22,147));left-=length;lengths.append(length)
        family=rng.randrange(10 if n in (100,1000,10000) else 12)
        baseline=rng.randint(2,75)
        history=[];block=[0,0,0];second=[0,0,0]
        for j in range(length):
            if family==6 and j==length//2:history=[]
            start=time.perf_counter_ns()
            sample,truth,delay=observe(rng,family,j,length,baseline,truth_rng)
            # New source, noisy and occasionally unavailable. Never receives labels.
            elapsed=min(sample[4],max(0,delay+clock.choice([-1,0,0,0,1]))) if clock.random()>.01 else None
            features.append(time.perf_counter_ns()-start)
            digest.update(repr(sample).encode())
            result={}
            for name in conf:
                t=time.perf_counter_ns()
                prediction=corrected(sample,elapsed) if name=='G' else evaluate(sample,name,history)
                perf[name].append(time.perf_counter_ns()-t)
                result[name]=prediction
            predictions.update(repr(tuple(result.values())).encode())
            # Labels become available to the scorer only after committing predictions.
            for k,v in result.items():conf[k][score_idx(v,truth)]+=1
            by_family[FAMILIES[family]][score_idx(result['E'],truth)]+=1
            improved[FAMILIES[family]][score_idx(result['G'],truth)]+=1
            second[0]+=int(truth==result['E']);second[1]+=int(truth==result['G']);second[2]+=1
            block[0]+=int(truth==result['D']);block[1]+=int(truth==result['E']);block[2]+=1
            if result['E']==1 and truth:latency.append(sample[4])
            if sample[3] and result['E']==0:history=(history+[sample[0]])[-60:]
            profiles[cycle_state(0,sample[4] if sample[2]!=None else None,sample[3],240,60)]+=1
        paired.append(block);other.append(second)
    elapsed=time.perf_counter()-wall;cost=time.process_time()-cpu
    boot=[];resample=random.Random(920)
    for _ in range(300):
        draw=resample.choices(paired,k=len(paired));d,e,total=map(sum,zip(*draw));boot.append((e-d)/total)
    delta=[]
    for _ in range(300):
        draw=resample.choices(other,k=len(other));e,g,total=map(sum,zip(*draw));delta.append((g-e)/total)
    return dict(improved=improved,delta_correct_G_E_95=[quantile(delta,.025),quantile(delta,.975)] if len(other)>1 else None,seed=seed,n=n,sessions=len(paired),length=[min(lengths),statistics.median(lengths),max(lengths)],
        families=by_family,synthetic_counts=profiles,inputs=digest.hexdigest(),predictions=predictions.hexdigest(),
        metrics={k:rates(v) for k,v in conf.items()},ms={k:[quantile(v,q)/1e6 for q in (.5,.95,.99,1)]+[sum(t>5e6 for t in v)] for k,v in perf.items()},
        simulated_input_p99_ms=quantile(features,.99)/1e6,observed_E_delay_seconds=[len(latency),quantile(latency,.99),max(latency,default=None)],
        cpu_s=round(cost,3),wall_s=round(elapsed,3),delta_correct_E_D_95=[quantile(boot,.025),quantile(boot,.975)] if len(paired)>1 else None)
if __name__=='__main__':
    print(json.dumps(bench(int(sys.argv[1])),ensure_ascii=True))
