"""A1 controlled paired fault injection. Real SQLite, replayed responses.
The event producer names, observation clock, registry and adjudication are laboratory
fixtures. Nothing is signed, no person or AI is called, not an actual origin study.
"""
from collections import Counter
import json
import random
import sqlite3
from contextlib import closing
import time
from audit_validation import digest
from participation import lock, write_id
from qualify_actor import score
from study_semantics import quantiles

REGISTRY={'p0':'agent','p1':'script','sink':'writer','watch':'reader'}
RUN='pair-v1'


def operation(number,source,db,kind,epoch=100):
    """Both alternatives arrive. A committed readback identifies which one was used."""
    object_id='card'
    op=digest(['work',number])[:24]
    plain={'run':RUN,'operation':op,'object':object_id,'generation':number}
    effect=digest([object_id,number,kind])
    c=dict(plain,effect=effect,group='block'+str(number//2),at=epoch,deadline=epoch+12)
    def event(stage,origin,offset,**content):
        return dict(plain,stage=stage,source=origin,verified=True,at=epoch+offset,
                    available=epoch+offset+1,**content)
    candidates=[event('produce',s,1,call=digest([op,s]),value=digest(kind)) for s in ('p0','p1')]
    choice=[x for x in candidates if x['source'] in source]
    use=event('consume','sink',2,uses=[[e['call'],e['value']] for e in choice],effect=effect)
    with db:
        db.execute('insert into actual values(?,?,?,?,?)',(op,object_id,number,kind,write_id(use)))
    obj,rev,value,record=db.execute('select object,rev,kind,record from actual where op=?',(op,)).fetchone()
    obs=event('observe','watch',3,record=record,effect=digest([obj,rev,value]))
    return c,candidates+[use,obs]


def setup(db):
    db.execute('create table actual(op text primary key, object text, rev integer,kind text,record text)')


def sample(db):
    """Each case uses identical frozen model proposal and independent deterministic output."""
    import monitor3,scope3
    for i,raw,h,a in db.execute('select i,channels,host,answer from cycles where answer is not null order by i'):
        ans=json.loads(a)
        ref=monitor3.priority(monitor3.signals(json.loads(raw)))
        if not all(ans.get(name,{}).get('model')==mid and type(ans[name].get('host')) is int
                   and ans[name]['host']==ref for name,mid in scope3.MODELS.items()):
            continue
        model='summary' if ans['Bielik' if i%2==0 else 'GPT-OSS']['host']==0 else 'review'
        plain='review' if ref!=0 else 'summary'
        yield model,plain


def run(db):
    inputs=list(sample(db))
    rng=random.Random(16122026)
    rng.shuffle(inputs)
    cases=[]
    events=[]
    oracle=[]
    times=[]
    with closing(sqlite3.connect(':memory:')) as scratch:
        setup(scratch)
        for j,(model,plain) in enumerate(inputs):
            if model!=plain:raise ValueError('not an equal-output pair')
            pair=['p0','p1']
            rng.shuffle(pair)
            for k,chosen in enumerate(pair):
                start=time.perf_counter_ns()
                num=j*2+k
                c,packet=operation(num,[chosen],scratch,model if chosen=='p0' else plain)
                cases.append(c)
                events.extend(packet)
                oracle.append(dict(run=RUN,operation=c['operation'],actor='agent' if chosen=='p0' else 'script',
                                   judge='control-schedule'))
                times.append((time.perf_counter_ns()-start)/1e6)
        commit_count=scratch.execute('select count(*) from actual').fetchone()[0]
    scope=digest([cases,REGISTRY])
    rng.shuffle(events)
    results={}
    for arm in ('complete','no_use','no_observation','late','other_link','tampered','clock','wrong_output'):
        obs=[]
        for r in events:
            if arm=='no_use' and r['stage']=='consume':continue
            if arm=='no_observation' and r['stage']=='observe':continue
            if r['stage']=='observe':
                if arm=='late':r=dict(r,available=r['available']+20)
                if arm=='tampered':r=dict(r,record=digest('other'))
                if arm=='wrong_output':r=dict(r,effect=digest('wrong effect'))
            if r['stage']=='consume':
                if arm=='other_link':
                    other='p1' if r['uses'][0][0]==digest([r['operation'],'p0']) else 'p0'
                    r=dict(r,uses=[[digest([r['operation'],other]),r['uses'][0][1]]])
                if arm=='clock':r=dict(r,at=99)
            obs.append(r)
        start=time.perf_counter_ns()
        frozen=lock(cases,obs,REGISTRY,scope)
        elapsed=(time.perf_counter_ns()-start)/1e6
        outcome=score(frozen,frozen['sha256'],oracle,'control-schedule')
        results[arm]=dict(matrix=outcome['actor_matrix'],reasons=outcome['reasons'],
                          freeze=frozen['sha256'],lock_ms=elapsed)
    return dict(qualification=False,pairs=len(inputs),real_sqlite_writes=commit_count,scope=scope,
                label='prior output consumed in synthetic route',samples=dict(Counter(x[0] for x in inputs)),
                write_read_ms=quantiles(times),arms=results)
