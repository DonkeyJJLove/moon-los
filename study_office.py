"""Private T06 and T09 integration control, outside the installed engine.

Use only explicitly on the test workstation. Numerical synthetic payloads go
to the two already configured local models. No Windows event collection.
The CSV and its readback are real. Registration and adjudication are lab
controls in this process, not independent signatures or evidence of authorship.
"""
from pathlib import Path
from contextlib import closing
from collections import Counter
import csv
import json
import os
import sqlite3
import tempfile
import time
from unittest.mock import patch
import gate3
import monitor3 as m
import scope3
from audit_validation import digest
from participation import lock_transitions, write_id
from study_semantics import quantiles
from test_guard import snapshot

# Freeze plan and truth separately from requests. Every kind occurs with both
# proposal roles. Select the input used for the CSV before seeing any answer.
PLAN=(0,2,-1,3,1,0,2,-1,3,1,0,0)
CONTROL=(0,1,-1,2,0,0)*2
ROLES={'m0':'agent','m1':'agent','s':'script','sink':'writer','watch':'reader'}
CHOICES=('m0','s','m1','s','m0','s','s','m1','s','m0','s','m1')
PLAN_ID=digest([PLAN,CONTROL,CHOICES,ROLES])


def batch(i):
    x=snapshot()
    for c in x:c.update(to=i+1)
    target=PLAN[i]
    if target==-1:x[3].update(ok=False,gap=True,category='denied')
    if target>0:
        ident={1:'300/2',2:'320/1',3:'1116/3'}[target]
        x[2 if target==3 else 1].update(count=1,groups={ident:1})
    return x


def save_sheet(path,row,events):
    # The writer uses the named call, even if a different call has the same value.
    without_value=[{k:v for k,v in x.items() if k!='vote'} for x in events]
    source=CHOICES[row['generation']]
    matched=[x for x in events if x['source']==source]
    if len(matched)!=1:return without_value,False
    pick=matched[0]
    if digest(pick['vote'])!=pick['value']:raise ValueError('input')
    fields=['op','generation','vote']
    values=[row['operation'],str(row['generation']+1),str(pick['vote'])]
    with path.open('x',encoding='ascii',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerows([fields,values])
        stream.flush()
        os.fsync(stream.fileno())
    transition={k:row[k] for k in ('run','operation','object','generation','policy')}
    transition.update(next_generation=row['generation']+1,complete=True,committed=True,verified=True)
    use=dict(transition,stage='consume',source='sink',at=row['at']+2,available=row['at']+2,
             uses=[[pick['call'],pick['value']]],effect=digest([fields,values]))
    with path.open('r',encoding='ascii',newline='') as stream:read=list(csv.reader(stream))
    if read!=[fields,values]:raise ValueError('CSV readback')
    seen=dict(transition,stage='observe',source='watch',at=row['at']+3,available=row['at']+3,
              record=write_id(use),effect=digest(read))
    return without_value+[use,seen],int(read[1][2])==PLAN[row['generation']]


def run(isolated,expected):
    if not __debug__ or expected!=PLAN_ID:raise ValueError('plan')
    # Logical order is used only for the paired A2 control, never as latency.
    cohort=[]
    for i in range(len(PLAN)):
        cohort.append(dict(run='worksheet-v1',operation=digest(['op',i])[:24],group='b'+str(i//2),
                           object='sheet'+str(i),at=i*10,deadline=i*10+5,generation=i,
                           effect='compare-readback',policy='sheet-v1'))
    key=digest([cohort,ROLES])
    metrics={name:Counter() for name in scope3.MODELS}
    times={name:[] for name in scope3.MODELS}
    totals=Counter()
    events=[]
    elapsed=[]
    with tempfile.TemporaryDirectory(dir=isolated) as d:
        dbf=Path(d)/'control.sqlite'
        with closing(sqlite3.connect(dbf)) as db:
            m.init(db)
            gate3.prepare(db)
            db.execute('insert into config values(1,?,?)',(time.time(),time.time()+1800))
            obs=dict(session=os.urandom(16).hex(),build='control')
            m.configure_usage(db,obs,True,{'MOON_USAGE_RESEARCH':'1'})
            db.commit()
            with gate3.receipt_reader(dbf) as reader:
                for i,row in enumerate(cohort):
                    t=time.perf_counter_ns()
                    with patch.object(m,'collect',lambda _:batch(i)):m.cycle(db,obs)
                    receipt=gate3.commit_current(db,i)
                    if not receipt:raise ValueError('missing U1')
                    totals[reader(i,receipt)]+=1
                    elapsed.append((time.perf_counter_ns()-t)/1e6)
                    ans=json.loads(db.execute('select answer from cycles where i=?',(i,)).fetchone()[0])
                    candidates=[]
                    def add(source,vote,call):
                        candidates.append(dict(run=row['run'],operation=row['operation'],object=row['object'],
                            generation=i,verified=True,stage='produce',at=row['at']+1,available=row['at']+1,
                            source=source,call=call,vote=vote,value=digest(vote)))
                    add('s',m.priority(m.signals(batch(i))),os.urandom(16).hex())
                    for j,(role,mid) in enumerate(scope3.MODELS.items()):
                        a=ans[role]
                        good=a.get('model')==mid and a.get('protocol')=='ordered-v2'
                        valid=m.valid_vote(a.get('host')) and type(a.get('host_row')) is int
                        lab=type(a.get('lab')) is int and a['lab'] in (0,-1,1,2,3) and type(a.get('lab_row')) is int
                        metrics[role].update(dict(bound=int(good),typed=int(valid),lab_typed=int(lab),
                            exact=int(good and valid and a['host']==PLAN[i]),control=int(good and lab and a['lab']==CONTROL[i])))
                        times[role].append(a['ms'])
                        if good and valid:add('m'+str(j),a['host'],a['call'])
                    if len(candidates)==3:
                        totals['paired']+=1
                        totals['agree']+=int(candidates[1]['vote']==candidates[2]['vote'])
                        totals['both_wrong']+=int(all(x['vote']!=PLAN[i] for x in candidates[1:]))
                    pack,correct=save_sheet(Path(d)/(row['object']+'.csv'),row,candidates)
                    totals['csv']+=int(pack[-1]['stage']=='observe')
                    totals['correct_csv']+=int(correct)
                    events.extend(pack)
            if db.execute('pragma integrity_check').fetchall()!=[('ok',)]:raise ValueError('db')
            totals['notes']=db.execute('select count(*) from notes').fetchone()[0]
            totals['complete']=db.execute('select count(*) from cycles').fetchone()[0]
    frozen=lock_transitions(cohort,events,ROLES,key)
    masked=lock_transitions(cohort,[e for e in events if e['stage']!='produce'],ROLES,key)
    totals['role_match']=sum(x['answer']==ROLES[y] for x,y in zip(frozen['decisions'],CHOICES))
    totals['masked_unknown']=sum(x['answer'] is None for x in masked['decisions'])
    return dict(plan=expected,n=len(PLAN),metrics=metrics,ms={k:quantiles(v) for k,v in times.items()},
                elapsed_ms=quantiles(elapsed),results=totals,locked=frozen['sha256'])
