"""Passive experiment on prior UI markers. No writes or production inference."""
from itertools import product
from datetime import datetime
import json
from pathlib import Path
import sqlite3
from contextlib import closing

ON=('request','ready')
OFF=('end','start','stop','stopped')
CODES={('Security','Żądanie UAC'):'request', ('Security','Czytnik gotowy'):'ready',
       ('Security','Zakończenie odczytu'):'end', ('Monitor','Żądanie startu'):'start',
       ('Monitor','Żądanie zatrzymania'):'stop', ('Monitor','Zatrzymany'):'stopped'}


def predict(events,cut,mode,issued=None):
    """events contains only delivered markers. issued is a producer count as of cut."""
    if mode not in ('last','sequence','checkpoint'):raise ValueError('mode')
    if mode=='checkpoint' and (type(issued) is not int or issued<=0):return None
    stamps={}
    last=0
    before=None
    for seq,at,name in events:
        if at>cut:break
        if at<cut-72*3600:continue
        if seq<=last or name not in ON+OFF or (before is not None and before>at):return None
        if mode!='last' and seq!=last+1:stamps.clear()
        stamps[name]=seq
        last=seq
        before=at
    if mode=='checkpoint' and last!=issued:return None
    votes={None if a not in stamps and b not in stamps else stamps.get(a,0)>stamps.get(b,0)
           for a,b in product(ON,OFF)}
    return votes.pop() if len(votes)==1 else None


def replay(events,truth,masks):
    result={}
    for mode in ('last','sequence','checkpoint'):
        out=[0,0,0]
        for lost in masks:
            kept=[e for e in events if e[0] not in lost]
            for t,full in truth:
                # The complete pre-mask clock is a simulation, never a live witness.
                high=sum(at<=t for _,at,_ in events) if mode=='checkpoint' else None
                v=predict(kept,t,mode,high)
                out[2 if v is None else int(v!=full)]+=1
        result[mode]=out
    return result


def infer(events,samples):
    """Fit transition rules on the earlier part and show unresolved prefixes separately."""
    if len(samples)<=384 or not events:raise ValueError('missing development prefix')
    train=[(t,y) for t,y in samples[:384] if t>=events[0][1]]
    if not train:raise ValueError('no training observations')
    codes=ON+OFF
    tried=0
    best=None
    winners=[]
    for vectors in product((False,True,None),repeat=len(codes)):
        if True not in vectors or False not in vectors:continue
        tried+=1
        table=dict(zip(codes,vectors))
        active=sum(x is not None for x in vectors)
        errors=0
        for t,y in train:
            pred=next((table[s] for _,at,s in reversed(events) if t-259200<=at<=t and table[s] is not None),None)
            errors+=pred!=y
        if best is None or errors<best:best=errors;winners=[]
        if errors==best:winners.append((active,vectors))
    size=min(k for k,_ in winners)
    minimal=[tuple(c for c,x in zip(codes,v) if x is not None) for k,v in winners if k==size]
    expected=set(product(ON,OFF))
    return dict(tried=tried,samples=len(train),minimum_error=best,winners=len(winners),
                minimum_size=size,tied=len(minimal),matches_pair_set=set(minimal)==expected)


def controls(root):
    root=root.resolve(strict=True)
    pointer=root/'runs'/'last.txt'
    assert pointer.resolve(strict=True)==pointer
    k=pointer.read_bytes()
    run=pointer.parent/k.decode('utf-8-sig').strip()
    assert run.parent==pointer.parent and run.resolve(strict=True)==run
    path=run/'data.sqlite'
    journal=root/'diagnostics'/'app.jsonl'
    report=run/'report.json'
    for f in [path,journal,report]:assert f.resolve(strict=True)==f
    original=report.read_bytes()
    if not (root/'STOP').is_file() or json.loads(original.decode('utf-8-sig'))['status']!='stopped':
        raise ValueError('stopped development history only')
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=1)) as db:
        db.execute('pragma query_only=ON')
        db.execute('begin')
        if not db.execute("select 1 from sqlite_master where type='table' and name='cycles'").fetchone():raise ValueError('schema')
        if not {'utc','i','channels','answer'}<={r[1] for r in db.execute('pragma table_info(cycles)')}:raise ValueError('schema')
        rows=db.execute('select i,utc,channels from cycles where answer is not null order by i limit 4321').fetchall()
        db.rollback()
    if not 385<=len(rows)<=4320 or any(i!=row[0] for i,row in enumerate(rows)):raise ValueError('range')
    def stamp(t):
        value=datetime.fromisoformat(t)
        if value.tzinfo is None:raise ValueError('timezone')
        return value.timestamp()
    truth=[]
    for _,utc,raw in rows:
        c=json.loads(raw)[3]
        truth.append((stamp(utc),c['ok'] is True and c['gap'] is False and c['more'] is False))
    samples=truth
    truth=samples[384:]
    events=[]
    sessions={}
    with journal.open(encoding='utf-8-sig') as source:
        for line in source:
            x=json.loads(line)
            name=CODES.get((x['area'],x['kind']))
            if not name or x['code']!='OK':continue
            t=stamp(x['utc'])
            if not stamp(rows[0][1])<=t<=stamp(json.loads(original.decode('utf-8-sig'))['updated']):continue
            seq=len(events)+1
            events.append((seq,t,name))
            sessions.setdefault(x['session'],set()).add(seq)
    if any(a[1]>b[1] for a,b in zip(events,events[1:])):raise ValueError('order')
    assert pointer.read_bytes()==k and report.read_bytes()==original and (root/'STOP').is_file()
    pairs=[{i,j} for (i,t,s),(j,u,q) in zip(events,events[1:]) if (s,q)==ON and 0<u-t<3]
    masks={'baseline':[set()],'single':[{i} for i,_,_ in events],'pair':pairs,'session':list(sessions.values())}
    out={k:dict(n=len(v),counts=replay(events,truth,v)) for k,v in masks.items()}
    out['search']=infer(events,samples)
    return out


if __name__=='__main__':
    import sys
    if not __debug__:raise ValueError('requires checks')
    print(json.dumps(controls(Path(sys.argv[1])),sort_keys=True))
