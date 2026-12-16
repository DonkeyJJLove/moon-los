"""Passive prefix controls. No file writes, agents or live collection."""
from collections import Counter, deque
import json
import alarm12
import semantics


def plans(hist):
    """Fit on past rows only. Remove the whole undirected component, then select again."""
    if not 20<=len(hist)<=60:raise ValueError('history')
    fit,val=semantics.split(len(hist))
    allbits=fit|val
    cols={}
    for i,items in enumerate(hist):
        for k in items:
            cols[k]=cols.get(k,0)|(1<<i)
            if len(cols)>semantics.MAX_TYPES:raise ValueError('capacity')
    options={}
    edges={k:set() for k in cols}
    for target,y in sorted(cols.items()):
        def branch(key,mask):
            cells=[(mask,True),(allbits^mask,False)]
            _,risk,yes=semantics._loss(y,cells,fit,val)
            no=semantics._loss(y,[(mask,False),(allbits^mask,True)],fit,val)[2]
            return key,round(risk,12),yes,no
        # The constant model wins ties. All alternatives are fitted only to prior rows.
        items=[branch(None,allbits)]+[branch(k,v) for k,v in sorted(cols.items()) if k!=target]
        items.sort(key=lambda t:t[1])
        options[target]=items
        key=items[0][0]
        if key is not None:
            edges[target].add(key)
            edges[key].add(target)
    result={}
    for key,items in options.items():
        seen=set()
        todo=[key]
        while todo:
            k=todo.pop()
            if k not in seen:
                seen.add(k)
                todo.extend(edges[k]-seen)
        result[key]=dict(G=items[0],family=frozenset(seen),
                         isolated=next(x for x in items if x[0] not in seen),
                         other=next(x for x in items if x[0] is None or x[0][0]!=key[0]))
    return result


def predict(plan,seen,kind):
    key,_,yes,no=plan['isolated' if kind=='family' else kind]
    if kind=='family' and key in plan['family']:raise ValueError('leaked component')
    return yes if key is None or key in seen else no


def next_guess(number,available,hist):
    """Use only the last collected prefix. Never consult a future transition or its label."""
    if len(hist)>60 or any(n>number for n,_,_ in hist):raise ValueError('prefix')
    answer={'for':number+1,'full':available,'h4':None,'last':None}
    if not available or len(hist)<20 or hist[-1][0]!=number:return answer
    answer['h4']=tuple(int(x['p']>.5) for x in semantics.forecast(hist))
    answer['last']=tuple(int(n>0) for n in hist[-1][1])
    return answer


def run(db):
    view=alarm12.shadow_replay(db)
    hist=deque(maxlen=60)
    arms=('G','family','other')
    families={k:Counter() for k in arms}
    tail={k:Counter() for k in arms}
    exposure=Counter()
    pending=None
    for i,raw in db.execute('select i,channels from cycles where answer is not null order by i'):
        number=i+1
        counts,tokens=semantics.groups(json.loads(raw))
        full=None not in counts
        if pending:
            if pending['for']!=number:exposure['broken_index']+=1
            else:
                exposure['availability_%d%d'%(pending['full'],full)]+=1
                if pending['h4'] is None:exposure['no_vector']+=1
                elif not full:exposure['lost_label']+=1
                else:
                    y=tuple(int(n>0) for n in counts)
                    exposure['labelled']+=1
                    exposure['active']+=int(any(y))
                    for run in ('h4','last'):
                        pred=pending[run]
                        exposure[run+'_exact']+=int(pred==y)
                        exposure[run+'_active_exact']+=int(any(y) and pred==y)
                        exposure[run+'_false_activity']+=int(not any(y) and any(pred))
        current=view[number]
        s=current['semantic']
        if not s or not s['size']:hist.clear()
        if s and len(hist)!=s['size']:raise ValueError('mismatched history')
        if s and s['status']=='ready' and full:
            selectors=plans([x[2] for x in hist])
            for target,plan in selectors.items():
                label=target in tokens
                for name in arms:
                    hit=predict(plan,tokens-{target},name)>.5
                    key=('tp' if label else 'fp') if hit else ('fn' if label else 'tn')
                    families[name][key]+=1
                    if number>2*len(view)//3:tail[name][key]+=1
        if (s and current['learn'] and current['trace']['linked'] and
                current['trace']['effect']=='summary' and full and len(tokens)<=semantics.MAX_TYPES):
            hist.append((number,counts,tokens))
        pending=next_guess(number,full,list(hist))
    return dict(all=families,tail=tail,forecast=exposure,unscored_last=int(pending is not None))


def disk_study(source,isolated,rounds=6,cold=False):
    """Use a private scratch directory on an isolated test system. Never use the active run.
    Replay locally bound answers with synthetic actions. Excludes remote requests and UI.
    Arrays contain CPU ms, elapsed ms, p99 ms, maximum ms and count above 5 ms.
    """
    from study_ablation import jobs,quantiles
    import monitor3 as m,gate3,time,sqlite3
    from contextlib import closing
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    inputs=list(jobs(source))
    if not __debug__ or not inputs:raise ValueError('active checks and bound inputs required')
    roles={port:n for n,port in m.MODELS.items()}
    def scenario(use):
        with TemporaryDirectory(dir=isolated) as d:
            dbf=Path(d)/'data.sqlite'
            with closing(sqlite3.connect(dbf)) as db2:
                m.init(db2)
                gate3.prepare(db2)
                db2.execute('insert into config values(1,1,10000000000)')
                obs=dict(session='a'*32,build='DEV')
                m.configure_usage(db2,obs,True,{'MOON_USAGE_RESEARCH':str(int(use))})
                db2.commit()
                def collect(_):return json.loads(raw)
                def classify(port,_):return json.loads(answers)[roles[port]]
                with gate3.receipt_reader(dbf,use and not cold) as check,patch.object(m,'collect',collect),patch.object(m,'classify',classify):
                    times=[]
                    readbacks=0
                    start=time.process_time_ns()
                    wall=time.perf_counter_ns()
                    for seq,(_,_,raw,_,_,answers) in enumerate(inputs):
                        begin=time.perf_counter_ns()
                        m.cycle(db2,obs)
                        if check is not None:
                            assert check.commit(db2,seq)=='linked'
                            readbacks+=1
                        else:
                            usage=gate3.commit_current(db2,seq)
                            if use:
                                assert usage and gate3.verify_saved(dbf,seq,usage)=='linked'
                                readbacks+=1
                        times.append((time.perf_counter_ns()-begin)/1e6)
                    cpu=(time.process_time_ns()-start)/1e6
                    elapsed=(time.perf_counter_ns()-wall)/1e6
                assert db2.execute('pragma integrity_check').fetchone()==('ok',)
                assert db2.execute('select count(*) from notes').fetchone()[0]==len(inputs)
                assert readbacks==int(use)*len(inputs)
                return [cpu,round(elapsed,2),quantiles(times)['p99'],max(times),sum(t>5 for t in times)]
    out={0:[],1:[]}
    for j in range(rounds):
        for mode in [j%2,1-j%2]:out[mode].append(scenario(mode))
    return dict(windows=len(inputs),cold=cold,series=out)
