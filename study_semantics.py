"""Offline research only. Aggregate outputs for one immutable, already stopped run."""
import json
import math
import statistics
import time
from collections import Counter
import alarm12
import evidence
import semantics


def quantiles(dt):
    d=sorted(dt)
    return dict(n=len(d),p50=statistics.median(d),p95=d[math.ceil(.95*len(d))-1],
                p99=d[math.ceil(.99*len(d))-1],maximum=d[-1],over5=sum(v>5 for v in d))


def vectors(rows):
    results={}
    for name in ('zero','last','mode','h2','h3','h4','h3_low','h4_low'):
        results[name]=[0]*5
    brier=Counter()
    pairs=Counter()
    dims=Counter()
    misses=0
    for v in rows:
        s=v['semantic']
        if 'prediction' not in v or v['prediction']['match'] is None:
            continue
        if not s or not s['h4']:
            misses+=1
            continue
        y=tuple(v['states'])
        alt=v['alternative']
        preds=dict(zero=(0,)*4,last=alt['last'],mode=alt['mode'],h2=v['prediction']['state'])
        for name,prob in [('h3',alt['prob']),('h4',[q['p'] for q in s['h4']]),('freq',alt['base'])]:
            brier[name]+=sum((z-x)**2 for z,x in zip(y,prob))
            if name!='freq':
                for suffix,cut in [('',.5),('_low',.25)]:
                    preds[name+suffix]=tuple(int(x>cut) for x in prob)
        dims.update(len(q['terms']) for q in s['h4'])
        for name,p in preds.items():
            r=results[name]
            r[0]+=1
            r[1]+=p==y
            r[2]+=bool(any(y))
            r[3]+=p==y and any(y)
            r[4]+=not any(y) and any(p)
        if any(y):
            for name in ('last','h3'):
                pairs[name+':'+str(int(preds[name]==y))+str(int(preds['h4']==y))]+=1
    n=results['zero'][0]
    return dict(missing_h4=misses,counts=results,active_pairs=pairs,features=dims,
                brier={k:x/(4*n) for k,x in brier.items()})


def masked(rows):
    def calc(cells):
        matrices={}
        for name in ('zero','mode','last','same','cross','any'):
            mat=[0]*5
            for z in cells:
                a=False if name=='zero' else z[name]
                if a is None:
                    mat[4]+=1
                else:
                    mat[(0 if a else 3) if z['seen'] else (2 if a else 1)]+=1
            matrices[name]=mat
        return matrices
    ready=[r for r in rows if r['semantic'] and r['semantic']['status']=='ready']
    tests=[z for r in ready for z in r['semantic']['tests']]
    valid=[z for z in tests if z['available']]
    full=[z for r in ready if None not in r['states'] for z in r['semantic']['tests']]
    return dict(ready=len(ready),windows_with_rules=sum(r['semantic']['rules']>0 for r in ready),
                potential=len(ready)*4,missing_target=len(tests)-len(valid),
                no_group=4*len(ready)-len(tests),n=len(valid),
                full_n=len(full),full=calc(full),known=calc(valid),
                per_channel={k:calc([z for z in valid if z['target'][0]==c])['any']
                             for c,k in enumerate(semantics.NAMES)},
                same_evidence=sum(z['same'] for z in valid if z['any']),
                corroborated=sum(z['same'] and z['cross'] for z in valid))


def ledger(db,base):
    states=Counter()
    reason=Counter()
    effects=Counter()
    priority=Counter()
    contrast=[0,0]
    ranked=Counter()
    query='''select c.i,c.channels,c.host,c.answer,b.rev,p.mask,a.decision,n.kind
        from cycles c left join bindings b using(i) left join policies p on p.rev=b.rev
        left join actions a using(i) left join notes n using(i) where c.answer is not null'''
    for i,raw,h,a,rev,mask,decision,receipt in db.execute(query):
        trace=base[i+1]['trace']
        states[trace['state']]+=1
        reason[trace['reason']]+=1
        if trace['state'] in ('linked','hold'):
            effects[trace['effect']]+=1
            channels,host,answers=map(json.loads,(raw,h,a))
            import monitor3
            simple='summary' if monitor3.priority(host)==0 else 'review'
            priority['match' if simple==trace['effect'] else 'miss']+=1
            ranked['active' if trace['activity'] else 'empty' if not trace['incomplete'] else 'gap']+=1
            for j,name in enumerate(('Bielik','GPT-OSS')):
                ablated={k:v for k,v in answers.items() if k!=name}
                contrast[j]+=semantics.expected(i,channels,host,ablated,rev,mask)[0]!=trace['target']
    return dict(states=states,reasons=reason,effects=effects,priority=priority,
                changed_without_vote=contrast,content=ranked)


def controls(db):
    counters=Counter()
    for a,release,review in db.execute('''select c.answer,r.revision,w.revision from cycles c
          left join released r using(i) left join reviewed w using(i) where c.answer is not null'''):
        votes=json.loads(a)
        eligible=release is not None
        match=eligible and all(type(votes.get(m,{}).get('lab')) is int
                               and votes[m]['lab']==0 for m in ('Bielik','GPT-OSS'))
        seen=review is not None
        counters['eligible']+=eligible
        counters['witnessed']+=seen
        counters['contradiction']+=match!=seen or (seen and review!=release)
        counters['all']+=1
    return counters


def run(db):
    start=time.perf_counter_ns()
    full=alarm12.alerts(db,4320)
    blocked={p['number'] for p in full['items']+full['extra']}
    base=dict(evidence.forecast_audit(evidence.explore(full['points'],blocked)))
    if not base or len(base)!=db.execute('select count(*) from cycles where answer is not null').fetchone()[0]:
        raise ValueError('incomplete')
    t=time.perf_counter_ns()
    steps=[]
    semantics.replay(db,full['points'],base,measure=steps)
    end=time.perf_counter_ns()
    rows=list(base.values())
    out=dict(ledger=ledger(db,base),controls=controls(db),legacy=rows[-1]['comparison'],
             learn=sum(r['learn'] for r in rows),n=len(rows),
             perf=dict(core=quantiles(steps),before_ms=(t-start)/1e6,added_ms=(end-t)/1e6),
             origin=sum(bool(r['semantic'] and r['semantic']['known']) for r in rows))
    for title,subset in [('all',rows),('tail',rows[len(rows)*2//3:])]:
        out[title]=dict(n=len(subset),vectors=vectors(subset),masked=masked(subset))
    return out


if __name__=='__main__':
    import sqlite3,sys
    from contextlib import closing
    from pathlib import Path
    if len(sys.argv) not in (2,3) or (len(sys.argv)==3 and sys.argv[2]!='--extended'):
        raise ValueError('provide the path to one stopped trial and optional --extended')
    folder=Path(sys.argv[1]).resolve(strict=True)
    pointer=folder.parent/'last.txt'
    def confirm():
        if (folder.parent.name!='runs' or not (folder.parent.parent/'STOP').is_file()
                or pointer.read_text(encoding="utf-8-sig").strip()!=folder.name):
            raise ValueError('use current stopped trial only')
    confirm()
    path=folder/'data.sqlite'
    if path.resolve(strict=True)!=path:raise ValueError('database link')
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.5)) as db:
        db.execute('pragma query_only=ON')
        db.execute('begin')
        required=dict(cycles='i utc channels host lab answer',actions='i cycle_hash decision why agent proposed checked_by',
          config='id start deadline',bindings='i rev',policies='rev mask utc who kind',notes='i kind digest',
          released='i revision',reviewed='i revision')
        if db.execute("select 1 from sqlite_master where type='table' and name='usage_v1'").fetchone():
            required['usage_v1']='i proposed_call checked_call at_ns proof'
        for table,cols in required.items():
            if [r[1] for r in db.execute('pragma table_info('+table+')')]!=cols.split():
                raise ValueError('schema change')
        if db.execute('select count(*) from cycles').fetchone()[0]>4320:raise ValueError('limit')
        rows={k:db.execute('select * from '+k).fetchall() for k in required}
        db.rollback()
    with closing(sqlite3.connect(':memory:')) as local:
        for k,cols in required.items():
            local.execute('create table '+k+'('+','.join(cols.split())+')')
            local.executemany('insert into '+k+' values('+','.join('?'*len(cols.split()))+')',rows[k])
        local.commit()
        local.execute('pragma query_only=ON')
        data=run(local)
        if len(sys.argv)==3:
            import study_consumption,study_ablation,study_release16
            data['prefix_controls']=study_release16.run(local)
            data['s2']=study_ablation.semantic_recovery(local)
            data['interventions']=study_ablation.interventions(local)
            data['paired']=study_consumption.run(local)
    confirm()
    print(json.dumps(data,sort_keys=True,ensure_ascii=True))
