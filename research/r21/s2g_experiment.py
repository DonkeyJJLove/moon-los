"""R21 independent development experiment; not imported by the MOON engine.
Run: python -B research/r21/s2g_experiment.py --engine <path> [--database <read-only path>]
Engine source must match the pinned public 16.0.5 implementation.
No log data or group identifiers are emitted.
"""
import argparse, hashlib, importlib, json, random, statistics, sys, time
from pathlib import Path
PIN="11dd917e140b4a027967f17e6c2112bc79a8d763852753452f6b6e065d375632"
ref=None
def fit_groups(hist):
    if len(hist)<20:
        return None
    cols={}
    for j,(_,_,tokens) in enumerate(hist):
        for token in tokens:
            cols[token]=cols.get(token,0)|(1<<j)
            if len(cols)>24:
                return None
    fit,val=ref.split(len(hist))
    nf,nv=fit.bit_count(),val.bit_count()
    items=sorted(cols.items())
    # Group identical observation profiles, not group identities.
    vectors=tuple(dict.fromkeys(cols.values()))
    counts={x:((x&fit).bit_count(),(x&val).bit_count()) for x in vectors}
    pairs={}
    for i,x in enumerate(vectors):
        for y in vectors[i:]:
            m=x&y
            pair=((m&fit).bit_count(),(m&val).bit_count())
            pairs[x,y]=pair
            pairs[y,x]=pair
    ranking={}
    for b,y in items:
        yf,yv=counts[y]
        p=(yf+.5)/(nf+1)
        loss=yv*(1-p)**2+(nv-yv)*p*p
        selected=(None,p,p,None)
        best_rounded=round(loss,12)
        # Reuse exact candidate loss for identical x vectors for the same y.
        candidates={}
        for a,x in items:
            if a==b:continue
            if x not in candidates:
                m,v=counts[x]
                k,d=pairs[x,y]
                yes=(k+.5)/(m+1) if m>=3 else p
                no=(yf-k+.5)/(nf-m+1) if nf-m>=3 else p
                alt=0.
                alt+=d*(1-yes)**2+(v-d)*yes*yes
                alt+=(yv-d)*(1-no)**2+(nv-v-yv+d)*no*no
                candidates[x]=round(alt,12),yes,no,[(k,m),(d,v)]
            rounded,yes,no,support=candidates[x]
            if rounded<best_rounded:
                selected=(a,yes,no,support.copy())
                best_rounded=rounded
        ranking[b]=selected
    return ranking

def direct_fit_groups(hist):
    if len(hist)<20:
        return None
    cols={}
    for j,(_,_,tokens) in enumerate(hist):
        for token in tokens:
            cols[token]=cols.get(token,0)|(1<<j)
            if len(cols)>24:
                return None
    fit,val=ref.split(len(hist))
    nf,nv=fit.bit_count(),val.bit_count()
    items=sorted(cols.items())
    # Group identical observation profiles, not group identities.
    vectors=tuple(dict.fromkeys(cols.values()))
    counts={x:((x&fit).bit_count(),(x&val).bit_count()) for x in vectors}
    ranking={}
    for b,y in items:
        yf,yv=counts[y]
        p=(yf+.5)/(nf+1)
        loss=yv*(1-p)**2+(nv-yv)*p*p
        selected=(None,p,p,None)
        best_rounded=round(loss,12)
        # Reuse exact candidate loss for identical x vectors for the same y.
        candidates={}
        for a,x in items:
            if a==b:continue
            if x not in candidates:
                m,v=counts[x]
                k,d=((x&y&fit).bit_count(),(x&y&val).bit_count())
                yes=(k+.5)/(m+1) if m>=3 else p
                no=(yf-k+.5)/(nf-m+1) if nf-m>=3 else p
                alt=0.
                alt+=d*(1-yes)**2+(v-d)*yes*yes
                alt+=(yv-d)*(1-no)**2+(nv-v-yv+d)*no*no
                candidates[x]=round(alt,12),yes,no,[(k,m),(d,v)]
            rounded,yes,no,support=candidates[x]
            if rounded<best_rounded:
                selected=(a,yes,no,support.copy())
                best_rounded=rounded
        ranking[b]=selected
    return ranking

def synthetic():
    r=random.Random(310821)
    out=[]
    for i in range(600):
        n=r.randrange(19,61)
        k=r.randrange(1,28)
        masks=[r.getrandbits(n) for _ in range(k)]
        if i%2: masks=[masks[j//3] for j in range(k)]
        tokens=[(j%4, f'{j}/1') for j in range(k)]
        out.append([(t,(1,1,1,1),frozenset(tokens[j] for j,m in enumerate(masks) if (m>>t)&1)) for t in range(n)])
    return out

def real(db_path):
    import sqlite3
    from pathlib import Path
    from collections import deque
    # Read-only completed windows, no export of logs or identifiers.
    db=sqlite3.connect(Path(db_path).resolve().as_uri()+'?mode=ro',uri=True)
    db.execute('pragma query_only=ON')
    history=deque(maxlen=60)
    out=[]
    for num,raw in db.execute('SELECT i,channels FROM (SELECT i,channels FROM cycles WHERE answer IS NOT NULL ORDER BY i DESC LIMIT 2000) ORDER BY i'):
        try: counts,tokens=ref.groups(json.loads(raw))
        except (ValueError,TypeError,KeyError,AttributeError,IndexError):
            history.clear();continue
        if None in counts or len(tokens)>ref.MAX_TYPES:
            history.clear();continue
        if history and history[-1][0]+1!=num:history.clear()
        history.append((num,counts,tokens))
        if len(history)>=20 and num%5==0:
            out.append(list(history))
    db.close()
    return out
def run(histories,repeats):
    baseline=[ref.fit_groups(h) for h in histories]
    candidate=[fit_groups(h) for h in histories]
    assert baseline==candidate==[direct_fit_groups(h) for h in histories]
    valid=[h for h,z in zip(histories,baseline) if z is not None and z]
    r=random.Random(42)
    timings=[]
    for i in range(repeats):
        fns=[('original',ref.fit_groups),('candidate',fit_groups),('direct',direct_fit_groups)]
        r.shuffle(fns)
        sample={}
        for name,f in fns:
            t=time.process_time_ns()
            for _ in range(24):
                res=[f(h) for h in valid]
            sample[name]=time.process_time_ns()-t
            assert res==[z for z in baseline if z is not None and z]
        timings.append(sample)
    savings=[1-t['candidate']/t['original'] for t in timings] if valid else []
    return {'histories':len(histories),'eligible':len(valid),'equal':True,'repeats':repeats,
            'median_cpu_ms':{k:statistics.median(t[k]/1e6 for t in timings) for k in ('original','candidate','direct')},
            'loops':24,'median_vs_direct':statistics.median(1-t['candidate']/t['direct'] for t in timings) if valid else None,'direct_vs_original':statistics.median(1-t['direct']/t['original'] for t in timings) if valid else None,'median_paired_saving':statistics.median(savings) if savings else None,'min_paired_saving':min(savings) if savings else None,'timings_ns':timings}

def main():
    global ref
    p=argparse.ArgumentParser()
    p.add_argument('--engine',type=Path,required=True)
    p.add_argument('--database',type=Path)
    p.add_argument('--repeats',type=int,default=12)
    args=p.parse_args()
    engine=args.engine.resolve()
    # Read text bytes as pinned (LF), allowing Windows checkout newline conversion.
    data=(engine/'semantics.py').read_bytes().replace(b'\r\n',b'\n')
    assert hashlib.sha256(data).hexdigest()==PIN, 'unexpected reference source'
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(engine))
    ref=importlib.import_module('semantics')
    source=synthetic() if args.database is None else real(args.database)
    print(json.dumps(run(source,args.repeats)))

if __name__=='__main__':main()
