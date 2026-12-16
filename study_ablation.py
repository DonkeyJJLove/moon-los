"""Development follow-ups S2 and U1. Never attach a database to the replay connection.
Do not pass free text through the semantic classifier or assert external identities.
"""
import json
import sqlite3
import time
from collections import Counter, deque
from contextlib import closing
from itertools import combinations
from statistics import median
import alarm12
import semantics as s
import gate3
import monitor3 as m
from study_semantics import quantiles


def models(hist):
    """Fit five local models without the trial window, including the feature selector."""
    n=len(hist)
    if n<20:return {}
    index={}
    for t,keys in enumerate(hist):
        for k in keys:
            index[k]=index.get(k,0) | 1<<t
            if len(index)>s.MAX_TYPES:raise ValueError('capacity exceeded')
    fit,val=s.split(n)
    allbits=(1<<n)-1
    plans={}
    for target,y in sorted(index.items()):
        def model(keys,bitset,op):
            cells=[(bitset,True),(allbits^bitset,False)]
            train,dev,yes=s._loss(y,cells,fit,val)
            no=s._loss(y,[(x,not z) for x,z in cells],fit,val)[2]
            return (train,dev,yes,no,keys,op)
        base=model((),allbits,'all')
        alternatives=[k for k in sorted(index) if k!=target]
        others=tuple(k for k in alternatives if k[0]==target[0])
        present=0
        for k in others:present|=index[k]
        one=[model((k,),index[k],'all') for k in alternatives]
        cross=[p for p in one if p[4][0][0]!=target[0]]
        top=sorted(one,key=lambda p:p[0])[:4]
        pairs=[]
        for a,b in combinations(top,2):
            left,right=a[4][0],b[4][0]
            pairs.append(model((left,right),index[left]&index[right],'all'))
        def choose(items):
            return min([base]+items,key=lambda p:round(p[1],12))
        plans[target]=dict(F=base,K=choose([model(others,present,'any')]),
                           G=choose(one),X=choose(cross),P=choose(one+pairs))
    return plans


def predict(plan,keys):
    return {name:(yes if (all if op=='all' else any)(k in keys for k in need) else no)
            for name,(_,_,yes,no,need,op) in plan.items()}


def metrics(rows):
    if not rows:return {}
    targets=[y for _,y,_ in rows]
    n=len(rows)
    total=sum(targets)
    report={}
    for name in ('F','K','G','X','P'):
        bins=Counter()
        hits=Counter()
        errors=0.
        matrix=[0]*4
        paired=[0]*4
        for x,y,_ in rows:
            p=x[name]
            bins[p]+=1
            hits[p]+=y
            guess=p>.5
            matrix[(0 if guess else 3) if y else (2 if guess else 1)]+=1
            paired[2*int((x['K']>.5)==y)+int(guess==y)]+=1
            errors+=(p-y)**2
        ap=0.
        seen=tp=0
        for p in sorted(bins,reverse=True):
            tp+=hits[p]
            seen+=bins[p]
            ap+=tp/seen*hits[p]
        report[name]=dict(matrix=matrix,brier=errors/n,ap=ap/total if total else None,vs_k=paired)
    return dict(n=n,occurred=total,results=report)


def semantic_recovery(db):
    base=alarm12.shadow_replay(db)
    hist=deque(maxlen=60)
    now=[]
    shifted=[]
    unknown=0
    used=0
    recent=[]
    start=time.perf_counter_ns()
    work=[]
    window=0
    compared=0
    for i,raw in db.execute('select i,channels from cycles where answer is not null order by i'):
        r=base[i+1]
        decision=r['semantic']
        if not decision:
            hist.clear()
            continue
        if not decision['size']:hist.clear()
        if len(hist)!=decision['size']:raise ValueError('incorrect prefix')
        counts,tokens=s.groups(json.loads(raw))
        if decision['status']=='ready' and None not in counts:
            t=time.perf_counter_ns()
            method=models(hist)
            fast=s.fit_groups([(k,None,groups) for k,groups in enumerate(hist)])
            estimate=s.reconstruct(fast,tokens) if fast is not None else None
            if decision['groups']!=s.contrast(fast,tokens,True):
                raise ValueError('different view')
            unknown+=len(tokens-set(method))
            used+=len(tokens)
            window+=1
            for b,plan in method.items():
                answer=predict(plan,tokens-{b})
                if estimate is not None:
                    if estimate[b]!=answer['G']:raise ValueError('masked target leaked')
                    compared+=1
                y=b in tokens
                now.append((answer,y,b))
                if i+1>len(base)*2//3:recent.append((answer,y,b))
                shifted.append((predict(plan,hist[-1]-{b}),y,b))
            work.append((time.perf_counter_ns()-t)/1e6)
        if r['learn'] and r['trace']['linked'] and r['trace']['effect']=='summary' and None not in counts and len(tokens)<=s.MAX_TYPES:
            hist.append(tokens)
    elapsed=(time.perf_counter_ns()-start)/1e6
    return dict(n=window,compared=compared,new_types_at_test=unknown,observed=used,ms=elapsed,
                timing=quantiles(work) if work else None,all=metrics(now),tail=metrics(recent),
                lag=metrics(shifted),channels={k:metrics([r for r in now if r[2][0]==j])
                for j,k in enumerate(s.NAMES)})


def jobs(source):
    base=alarm12.shadow_replay(source)
    for i,t,c,h,l,a in source.execute('select * from cycles where answer is not null order by i'):
        if not base[i+1]['trace']['linked']:continue
        yield i,t,c,h,l,a


def bench(inputs,usage,arm='original',verify=True,legacy=None):
    """This time and these calls describe the laboratory, never the source trial."""
    outcomes=Counter()
    states=Counter()
    counters=Counter()
    observer=dict(session='a'*32,build='REPLAY')
    with closing(sqlite3.connect(':memory:')) as db:
        m.init(db)
        gate3.prepare(db)
        db.execute('insert into config values(1,1,10000000000)')
        if usage:m.usage_mode(db,observer,True)
        mask=0 if arm=='no-right' else 31
        db.execute('update policies set mask=?',(mask,))
        db.commit()
        ms=[]
        cpu=time.process_time_ns()
        start=time.perf_counter_ns()
        for i,t,c,h,l,a in inputs:
            ts=time.perf_counter_ns()
            channels=json.loads(c)
            channels[0]['observer']=observer
            ans=json.loads(a)
            if arm in ('Bielik','GPT-OSS'):ans[arm]['host']=None
            if arm=='wrong-id':ans['GPT-OSS']['model']='other-contract'
            if usage:
                for j,name in enumerate(m.MODELS):
                    ans[name].update(call=('%032x'%(i*2+j)),began_ns=1,returned_ns=2)
            if verify:
                expect=s.expected(i,channels,json.loads(h),ans,1,mask)[0]
                simple='review' if m.priority(json.loads(h)) else 'summary'
            with db:db.execute('insert into cycles values(?,?,?,?,?,?)',(i,t,m.encode(channels),h,l,m.encode(ans)))
            if legacy:legacy.check(db,i,legacy.identity(db,i))
            else:gate3.commit_current(db,i,record_use=usage)
            if verify:
                receipt=db.execute('select kind from notes where i=?',(i,)).fetchone()
                got='hold' if receipt is None else receipt[0]
                outcomes[got]+=1
                counters['priority_hit']+=simple==got
                counters['relation_hit']+=expect==got
            ms.append((time.perf_counter_ns()-ts)/1e6)
        wall_ms=(time.perf_counter_ns()-start)/1e6
        cpu_ms=(time.process_time_ns()-cpu)/1e6
        pages=db.execute('pragma page_count').fetchone()[0]
        size=pages*db.execute('pragma page_size').fetchone()[0]
        out=dict(n=len(inputs),wall_ms=wall_ms,cpu_ms=cpu_ms,batch=quantiles(ms),
                 changes=db.total_changes,bytes=size)
        if verify:
            replay=alarm12.shadow_replay(db)
            states.update(r['trace']['state'] for r in replay.values())
            links=Counter(r['trace']['usage'] for r in replay.values())
            out.update(outcomes=outcomes,states=states,counters=counters,links=links)
        return out


def sql_counts(sample,usage):
    """Count statement executions separately to keep the timer clean."""
    counts=Counter()
    with closing(sqlite3.connect(':memory:')) as db:
        m.init(db)
        gate3.prepare(db)
        db.execute('insert into config values(1,1,10000000000)')
        observer=dict(session='b'*32,build='REPLAY')
        if usage:m.usage_mode(db,observer,True)
        db.commit()
        i,t,c,h,l,a=sample
        channels=json.loads(c)
        channels[0]['observer']=observer
        ans=json.loads(a)
        if usage:
            for j,name in enumerate(m.MODELS):
                ans[name].update(call='%032x'%j,began_ns=1,returned_ns=2)
        def record(sql):
            counts[sql.split()[0].lower()]+=1
        db.set_trace_callback(record)
        with db:db.execute('insert into cycles values(?,?,?,?,?,?)',(i,t,m.encode(channels),h,l,m.encode(ans)))
        gate3.commit_current(db,i,record_use=usage)
        db.set_trace_callback(None)
    return counts


def interventions(db):
    inputs=list(jobs(db))
    if not inputs:raise ValueError('no bound records')
    out={arm:bench(inputs,True,arm) for arm in ['original','Bielik','GPT-OSS','no-right','wrong-id']}
    samples={0:[],1:[]}
    for j in range(4):
        for k in (j%2,1-j%2):
            samples[k].append(bench(inputs,bool(k),verify=False))
    result=dict(arms=out,series=samples,sql={k:sql_counts(inputs[0],bool(k)) for k in (0,1)})
    for name in ('wall_ms','cpu_ms'):
        nums=[median(r[name] for r in samples[k]) for k in (0,1)]
        result[name]=nums+[nums[1]/nums[0] if nums[0]>0 else None]
    return result


def cycle_cost(source,rounds=4):
    """CPU of local collection adapters, scheduler and ledger with recorded replies.
    Mock I/O and network only. Do not initialize any producer, service or UI.
    """
    from unittest.mock import patch
    inputs=list(jobs(source))
    sources={port:name for name,port in m.MODELS.items()}
    def cold(mode):
        with closing(sqlite3.connect(':memory:')) as db:
            m.init(db)
            gate3.prepare(db)
            db.execute('insert into config values(1,1,10000000000)')
            observer=dict(session='a'*32,build='REPLAY')
            if mode:m.usage_mode(db,observer,True)
            db.commit()
            def load(_):
                return json.loads(channels)
            def classify(port,_):
                # Clone the recorded payload conventionally. No external model requests.
                return json.loads(answers)[sources[port]]
            with patch.object(m,'collect',load),patch.object(m,'classify',classify):
                wall=time.perf_counter_ns()
                cpu=time.process_time_ns()
                ms=[]
                for i,(_,_,channels,_,_,answers) in enumerate(inputs):
                    begin=time.perf_counter_ns()
                    m.cycle(db,observer)
                    gate3.commit_current(db,i)
                    ms.append((time.perf_counter_ns()-begin)/1e6)
                elapsed=(time.perf_counter_ns()-wall)/1e6
                process=(time.process_time_ns()-cpu)/1e6
            count=db.execute('select count(*) from notes').fetchone()[0]
            if count!=len(inputs):raise ValueError('replay did not preserve all notes')
            return dict(wall=elapsed,cpu=process,timing=quantiles(ms),notes=count)
    samples={0:[],1:[]}
    for j in range(rounds):
        for k in (j%2,1-j%2):samples[k].append(cold(bool(k)))
    out=dict(samples=samples)
    for name in ('cpu','wall'):
        centers=[median(row[name] for row in samples[k]) for k in (0,1)]
        out[name]=centers+[centers[1]/centers[0] if centers[0] else None]
    return out
