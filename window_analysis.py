"""One non-mutating analysis per window. No monitor, shell or model invocation on import."""
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import re
import sqlite3
import sys
import time

if sys.flags.isolated:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
import alarm12 as alarm
import monitor3
import scope3
import observe5
import semantics
from layer_evidence import evaluate_layers

ROOT=Path(__file__).resolve().parent.parent
NAMES=alarm.NAMES
SCHEMA='WindowAnalysis/1'
EXPERIMENTAL_MODE='reconstruct_candidate_native'
RUN=re.compile('[0-9]{8}T[0-9]{12}Z')
INNER="""select c.utc,c.channels,c.host,c.answer,c.lab,a.decision,a.proposed,a.agent,a.checked_by,
a.cycle_hash,a.why,b.rev,p.mask,n.kind,n.digest from cycles c left join actions a using(i)
left join bindings b using(i) left join policies p on p.rev=b.rev left join notes n using(i) where c.i=?"""
TABLES={'cycles':'i utc channels host lab answer','actions':'i cycle_hash decision why agent proposed checked_by',
        'notes':'i kind digest','bindings':'i rev','policies':'rev mask','config':'start deadline'}


def canonical(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()


def digest(x):
    return sha256(canonical(x)).hexdigest()


def decode(raw):
    def unique(pairs):
        d=dict(pairs)
        if len(pairs)!=len(d):raise ValueError('duplicate key')
        return d
    def bad(_):raise ValueError('non-finite')
    return json.loads(raw,object_pairs_hook=unique,parse_constant=bad)


def stamp():
    return datetime.now(timezone.utc).isoformat()


def case_id(run,n,utc,key):
    return sha256(f'{run}|{n}|{utc}|{key}'.encode()).hexdigest().upper()


def target(root,run,archive):
    if not RUN.fullmatch(run):raise ValueError('run')
    folder=root/'runs'
    if not archive:return scope3.scope_target(folder,run,False)
    path=folder/run/'data.sqlite'
    if path.absolute()!=path.resolve(strict=True):raise ValueError('scope')
    return path


def read_snapshot(root,run,i,utc,archive=False):
    """Only copy selected columns to transient memory. Never open production for writing."""
    if type(i)!=int or i<0:raise ValueError('index')
    path=target(root,run,archive)
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.3)) as src:
        src.execute('pragma query_only=ON')
        src.execute('pragma trusted_schema=OFF')
        src.execute('begin')
        rows={}
        for name,cols in TABLES.items():
            present={r[1] for r in src.execute('pragma table_info('+name+')')}
            if not set(cols.split())<=present:raise ValueError('schema '+name)
            query='select '+','.join(cols.split())+' from '+name
            rows[name]=src.execute(query+' where i<=?',(i,)).fetchall() if cols.startswith('i ') else src.execute(query).fetchall()
        after=src.execute('select i,utc,channels from cycles where i>? order by i',(i,)).fetchall()
        read_at=stamp()
        src.rollback()
    if target(root,run,archive)!=path:raise ValueError('trial changed')
    db=sqlite3.connect(':memory:')
    try:
        for name,cols in TABLES.items():
            fields=cols.split()
            db.execute('create table '+name+'('+fields[0]+' primary key,'+','.join(fields[1:])+')')
            db.executemany('insert into '+name+' values('+','.join('?'*len(fields))+')',rows[name])
        db.commit()
        if db.execute('select utc from cycles where i=?',(i,)).fetchone()!=(utc,):
            raise ValueError('window changed or unavailable')
        return db,after,read_at
    except Exception:
        db.close()
        raise


def extension(doc,kind,payload,when=None):
    e=dict(kind=kind,version=1,core_sha256=doc['core_sha256'],available_at=when or stamp(),
           origin='local',payload=payload)
    e['digest']=digest(e)
    doc['extensions'].append(e)


def validate(core):
    def check(v):
        if type(v) in (str,int,bool,type(None)):return
        if type(v)==dict:
            for k,x in v.items():
                if type(k)!=str:raise ValueError('key')
                check(x)
        elif type(v)==list:
            for x in v:check(x)
        else:raise ValueError('type')
    check(core)
    i=core['i']
    if (type(i)!=int or i<0 or type(core['number'])!=int or core['number']!=i+1
        or core['space']!='windows' or not RUN.fullmatch(core['run'])
        or core['key']!=identity(core['run'],i,core['utc'])):raise ValueError('key')
    if [s['name'] for s in core['sources']]!=list(NAMES):raise ValueError('channels')
    for s in core['sources']:
        full=s['quality']=='ok'
        n=s['observed']
        if s['quality'] not in ('ok','more','gap') or (s['total'] is not None)!=full:raise ValueError('quality')
        if full and (type(s['total'])!=int or s['total']!=n):raise ValueError('total')
        if n is not None and (type(n)!=int or not 0<=n<=4096 or n!=sum(s['groups'].values())):raise ValueError('count')
        if any(not semantics.GROUP.fullmatch(k) or type(v)!=int or v<1 for k,v in s['groups'].items()):raise ValueError('group')
    nodes=core['graph']['nodes']
    if len(set(nodes))!=len(nodes):raise ValueError('duplicate id')
    index={k:j for j,k in enumerate(nodes)}
    objects=core['sources']+core['artifacts']+core['rules']+core['signals']
    if [x['id'] for x in objects]!=nodes:raise ValueError('missing node')
    for a,b,why in core['graph']['edges']:
        if a not in index or b not in index or index[a]>=index[b] or not why:raise ValueError('edge')
    for r in core['rules']:
        if r['value'] not in ('T','F','U') or r['inputs']!=[a for a,b,_ in core['graph']['edges'] if b==r['id']]:
            raise ValueError('rule')
    if len(set(map(tuple,core['graph']['edges'])))!=len(core['graph']['edges']):raise ValueError('duplicate edge')
    if core['as_of']['through']!=i or any(x['as_of']>i for x in core['artifacts']):raise ValueError('future artifact')
    for s in core['signals']:
        deps=['rule/'+v for v in s['bases']]
        if deps!=s['for'] or deps!=[a for a,b,w in core['graph']['edges'] if b==s['id'] and w=='basis']:
            raise ValueError('binding')
        if s['case_id']!=case_id(core['run'],i+1,core['utc'],s['kind']):raise ValueError('case')
        if not s['bases'] or any('rule/'+b not in index for b in s['bases']):raise ValueError('basis')
    for ref in core['history'].values():
        nums=ref.get('accepted',[])
        if nums!=sorted(set(nums)) or any(type(n)!=int or not 1<=n<=i for n in nums):raise ValueError('future')


def finalize(core):
    validate(core)
    return dict(schema=SCHEMA,core=core,core_sha256=digest(core),extensions=[])


def load_record(raw):
    d=decode(raw)
    if set(d)!={'schema','core','core_sha256','extensions'} or type(d['extensions'])!=list or d['schema']!=SCHEMA:raise ValueError('unsupported schema')
    validate(d['core'])
    if d['core_sha256']!=digest(d['core']):raise ValueError('hash')
    for e in d['extensions']:
        if (type(e.get('version'))!=int or e['version']!=1 or not e.get('kind') or not e.get('origin')
                or datetime.fromisoformat(e['available_at']).tzinfo is None):raise ValueError('extension metadata')
        if e['core_sha256']!=d['core_sha256'] or e['digest']!=digest({k:v for k,v in e.items() if k!='digest'}):
            raise ValueError('extension')
    return d


def identity(run,i,utc):
    if datetime.fromisoformat(utc).tzinfo is None:raise ValueError('offset')
    return 'windows|'+run+'|'+str(i)+'|'+utc.replace('%','%25').replace('|','%7C')


def make_source(j,c):
    ok=c['ok']
    observed=c['count'] if ok else None
    return dict(id='src/'+str(j),name=NAMES[j],quality='ok' if alarm.complete(c) else 'more' if c['more'] else 'gap',
                state=c.get('category') or ('available' if ok else 'unavailable'),observed=observed,
                total=observed if alarm.complete(c) else None,groups=c['groups'] if ok else {},
                backlog=c['more'],gap=c['gap'],cursor=c.get('to'),source=c.get('source'),layers=['L6'],
                observed_from=None,observed_until=None,precision='aggregate')


def explain_window(db,run,i,after=None,read_at=None):
    row=db.execute(INNER,(i,)).fetchone()
    if not row:raise ValueError('no committed window')
    utc,raw,h,a,l,decision,proposed,author,checker,cycle_hash,why,rev,mask,note,note_hash=row
    channels=decode(raw)
    semantics.groups(channels)
    sources=[make_source(j,c) for j,c in enumerate(channels)]
    history={}
    actual=monitor3.signals(channels)
    answers=decode(a) if a is not None else {}
    obs=channels[0].get('observer',{})
    lab=decode(l)
    prior=db.execute('select i,utc from cycles where i<? order by i desc limit 1',(i,)).fetchone()
    delta=int((datetime.fromisoformat(utc)-datetime.fromisoformat(prior[1])).total_seconds()*1000) if prior else None
    result=dict(status='pending' if a is None else 'reconstructed',host=monitor3.priority(actual),
                recorded=decode(h),matches=decode(h)==actual,elapsed_ms=delta,review=None,fired=[])
    models=[]
    for name in list(scope3.MODELS)[::1 if i%2==0 else -1]:
        ans=answers.get(name) or {}
        v=ans.get('host')
        models.append(dict(name=name,role='proposer' if not models else 'checker',model=ans.get('model'),
                           identified=ans.get('model')==scope3.MODELS[name],vote=v if monitor3.valid_vote(v) else None,
                           valid=monitor3.valid_vote(v),lab=ans.get('lab'),protocol=ans.get('protocol'),
                           ms=ans.get('ms') if type(ans.get('ms'))==int else None))
    action=(decision,proposed,author,checker,cycle_hash,why) if decision else None
    trace=semantics.check_trace(i,utc,raw,h,a,rev,mask,action,(note,note_hash) if note else None) if a is not None else None
    op=dict(decision=decision,proposal=proposed,revision=rev,mask=mask,entry=note,agent=author,checker=checker,
            cycle_hash=cycle_hash,receipt=note_hash,why=why,trace=trace,effect=None,usage=None)
    core=dict(key=identity(run,i,utc),space='windows',run=run,i=i,number=i+1,utc=utc,session=obs.get('session'),
              mode='reconstructed',origin='cycles',as_of=dict(through=i,published=None),
              versions=dict(observer=obs.get('build'),monitor=obs.get('monitor_sha256'),source=obs.get('commit'),
                            detector='alarm12/16.0.3',pairs='R1',policy=rev,project_at_event=None,projection=1),
              sources=sources,models=models,lab={k:lab.get(k) for k in ('name','correct','row')},
              history=history,results=result,operation=op,artifacts=[],rules=[],signals=[],
              limits=['aggregates','no_event_order','no_external_receipt'],
              cause=dict(status='unknown',actor=None,missing=['object_id','event_time','independent_receipt']))
    core['layers']=evaluate_layers(core,[],{})
    edges=[]
    roots=[s['id'] for s in sources]
    def artifact(key,kind,value,layers):
        core['artifacts'].append(dict(id=key,kind=kind,value=value,source='cycles',as_of=i,
                                     layers=layers,verification='local replay',quality='missing' if value is None else 'observed'))
    for src in sources:
        for group,count in sorted(src['groups'].items()):
            k=src['id']+'/'+group
            artifact(k,'group',count,['L6'])
            edges.append([src['id'],k,'group'])
    artifact('models','votes',models,['L6'])
    artifact('operation','ledger',op,['L7'])
    artifact('lab','synthetic',core['lab'],[])
    artifact('session','observer',core['session'],['L5'])
    projection=alarm.alerts(db,15,through=i,trace=history) if a is not None else {}
    fired=sorted((s for s in projection.get('items',[])+projection.get('extra',[]) if s['number']==i+1),key=lambda s:s['key'])
    result['fired']=[s['key'] for s in fired]
    if a is not None:
        result['review']=bool(result['host'] or actual['gap'] or not lab.get('correct') or
                              any(x['vote']!=result['host'] for x in models))
    def rule(key,formula,inputs,values,hit,eligible=True):
        ref='rule/'+key
        inputs=list(dict.fromkeys(inputs))
        core['rules'].append(dict(id=ref,formula=formula,inputs=inputs,values=values,
            expected=True,value=('T' if hit else 'F') if eligible else 'U',
            why='evaluated' if eligible else 'insufficient',version='R1' if key.startswith('pair') else '16.0.3'))
        edges.extend([v,ref,'input'] for v in inputs)
    if a is not None:
        keys=result['fired']
        for k,r in history.items():
            if k=='change':continue
            base='ref/'+k
            artifact(base,'reference',r['accepted'],['L6'])
            if k.startswith('pair'):
                j,t=map(int,k[-2:])
                hit=any(pair['sources']==[j,t] for s in fired for pair in s.get('relations',[]))
                r['after']=[] if None in r['current'] else r['accepted'] if hit else (r['accepted']+[i+1])[-20:]
                rule(k,'R1: n=20, A>0, B>0, AB=0, teraz A i B',[roots[j],roots[t],base],r,hit,
                     r['n']==20 and None not in r['current'])
            elif k=='novel':
                rule(k,'nowe grupy w ≥2 kanałach po 20 pełnych oknach',roots+[base],r,k in keys,r['groups'] is not None)
            else:
                j=int(k[-1])
                rule(k,'n≥5, liczba ≥100 i ≥8 × max(1, mediana)',[roots[j],base],r,k in keys,
                     r['n']>=5 and sources[j]['total'] is not None)
        control=history['change']
        artifact('controls','controls',control,['L7'])
        rule('change','True → False',['controls'],control,'change' in keys,bool(control['before']))
        rule('gap','odmowa, luka lub kolejka',roots,[s['quality'] for s in sources],'gap' in keys)
        rule('critical','dowolna grupa poziomu 1',roots,actual['critical'],'critical' in keys)
        rule('def','pełny Defender, ID 1116 / 1118 / 5001',[roots[2]],sources[2]['groups'],'def' in keys,sources[2]['total'] is not None)
        rule('split','dwa różne głosy całkowite',['models'],[x['vote'] for x in models],'split' in keys,
             all(type((answers.get(m) or {}).get('host'))==int for m in scope3.MODELS))
        rule('ledger','niezgodność skrótu lub wpisu',roots+['models','operation'],decision,'ledger' in keys,rev is not None and bool(decision))
        rule('scope','wpis poza maską lub zakresem luki',roots+['operation','rule/ledger'],mask,'scope' in keys,
             mask is not None and bool(note) and rev is not None and 'ledger' not in keys and author in scope3.MODELS)
        rule('review','priorytet, luka, kontrola lub rozbieżność',roots+['models','lab'],result['host'],result['review'])
        for s in fired:
            k=s['key']
            bases=[k] if k!='relation' else []
            bases+=['pair'+''.join(map(str,p['sources'])) for p in s.get('relations',[])]
            sid='signal/'+k
            core['signals'].append(dict(id=sid,kind=k,rank=s['rank'],case_id=case_id(run,i+1,utc,k),
                bases=bases,status='reconstructed',**{'for':['rule/'+v for v in bases],'against':[]}))
            edges.extend([f'rule/{v}',sid,'basis'] for v in bases)
    core['graph']=dict(nodes=roots+[o['id'] for part in ('artifacts','rules','signals') for o in core[part]],
                       edges=edges,edge_defaults=dict(origin='local',time=utc,condition='same_snapshot',layers=['L6']))
    doc=finalize(core)
    if after is None:after=db.execute('select i,utc,channels from cycles where i>? order by i',(i,)).fetchall()
    samples=[(i+1,datetime.fromisoformat(utc),channels)]
    for j,t,cc in after:
        samples.append((j+1,datetime.fromisoformat(t),decode(cc)))
        if len(samples)>=4 and not actual['gap']:break
    recovery=alarm.recovery(samples)
    later=dict(recovery={NAMES[j]:rec for (n,j),rec in recovery.items() if n==i+1},
               following=[dict(number=n,utc=t.isoformat(),counts=[v['count'] if alarm.complete(v) else None for v in cc])
                          for n,t,cc in samples[1:4]])
    extension(doc,'followup',later,read_at)
    return doc


def simulate(db,doc,number,channel,group=None,count=None):
    """SAVEPOINT is allowed only on our private RAM database. Never mint a case."""
    if any(row[2] for row in db.execute('pragma database_list')):raise ValueError('only RAM')
    core=doc['core']
    if type(number)!=int or not 1<=number<=core['number'] or type(channel)!=int or not 0<=channel<4:
        raise ValueError('simulation scope')
    row=db.execute('select channels from cycles where i=?',(number-1,)).fetchone()
    if not row:raise ValueError('missing input')
    cc=decode(row[0])
    c=cc[channel]
    if group is None:
        c.update(ok=False,gap=True,category='masked')
    else:
        if not alarm.complete(c) or not semantics.GROUP.fullmatch(group) or type(count)!=int or not 0<=count<=4096:
            raise ValueError('group')
        if count:c['groups'][group]=count
        else:c['groups'].pop(group,None)
        c['count']=sum(c['groups'].values())
        semantics.groups(cc)
    db.execute('savepoint variant')
    try:
        db.execute('update cycles set channels=?,host=? where i=?',(monitor3.encode(cc),monitor3.encode(monitor3.signals(cc)),number-1))
        revised=explain_window(db,core['run'],core['i'],[])['core']
        before={r['id']:r['value'] for r in core['rules']}
        after={r['id']:r['value'] for r in revised['rules']}
        exclude={'rule/ledger','rule/scope','rule/split','rule/review'} if number==core['number'] else set()
        return dict(mode='simulation',number=number,channel=NAMES[channel],group=group,count=count,
                    changed={k:[v,after[k]] for k,v in before.items() if k not in exclude and after[k]!=v},
                    same=[k for k,v in before.items() if k not in exclude and v==after[k]],
                    stale=sorted(exclude),host=revised['results']['host'])
    finally:
        db.execute('rollback to variant')
        db.execute('release variant')


def emit(obj):
    s=json.dumps(obj,ensure_ascii=True,separators=(',',':'),allow_nan=False)
    if len(s)>16000000:raise ValueError('output limit')
    print(s,flush=True)


def receive():
    line=sys.stdin.buffer.readline(16000001)
    if len(line)>16000000:raise ValueError('request limit')
    return decode(line.decode('utf-8-sig'))


def attach_engine(doc,rows,exchange):
    token=digest([doc['core_sha256'],rows])
    answer=exchange(dict(rows=rows,token=token))
    if answer.get('token')!=token:raise ValueError('engine binding')
    if not answer.get('rules'):
        extension(doc,'engine',dict(status='unavailable'))
        return
    rules=answer['rules']
    if not 12<=len(rules)<=50:raise ValueError('engine count')
    for j,r in enumerate(rules):
        if (type(r['val'])!=int or r['val'] not in (-1,0,1) or
            any(type(n)!=int or not 0<=n<j for n in r['inputs'])):raise ValueError('engine inputs')
    if len(answer['definition'])!=len(rules):raise ValueError('engine definition')
    extension(doc,'engine',dict(status='current',input_hash=token,definition_hash=digest(answer['definition']),
              definition=answer['definition'],rules=rules,required=answer['required'],
              numbers=[r[0] for r in rows],feeds=rows[-1][14:16]))


def label(rule,core):
    k=rule['id'].split('/')[1]
    h=core['history'].get(k,{})
    if k=='novel':
        return 'Nowe grupy · '+str(h['n'])+'/20 · '+('  '.join(NAMES[j]+' '+', '.join(g)
            for j,g in enumerate(h['groups'] or []) if g) or 'brak różnicy lub niepełne dane')
    if k.startswith('pair'):
        a,b=map(int,k[-2:])
        return (NAMES[a]+' + '+NAMES[b]+' · R1 · '+str(h['n'])+'/20 · wcześniej razem '+str(h['both'])+
                (' · wcześniejsze trafienia nie uczą R1 · '+', '.join('#'+str(n) for n in h['excluded']) if h['excluded'] else ''))
    if k.startswith('burst'):
        j=int(k[-1])
        return (NAMES[j]+' · liczba '+str(core['sources'][j]['total'])+' · mediana '+str(h['median'])+
                ' · próg '+str(h['threshold'])+' · n='+str(h['n']))
    if k=='gap':return 'Niepełny odczyt · '+', '.join(x['name']+' '+x['state'] for x in core['sources'] if x['total'] is None)
    return rule['formula']+' · '+str(rule['values'])


def present(doc,db):
    c=doc['core']
    rules={r['id']:r for r in c['rules']}
    def fmt(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)
    result=c['results']
    reasons=[]
    choices=[]
    for signal in c['signals']:
        for k in signal['bases']:
            why=label(rules['rule/'+k],c)
            reasons.append(why)
            choices.append(dict(key=signal['case_id'],basis=k,title=signal['kind']+' · '+why))
    op=c['operation']
    modeltext='   ·   '.join(x['name']+' '+str(x['vote']) for x in c['models'])
    preview=('Oczekiwanie na ocenę' if result['status']=='pending' else
             '\n'.join(reasons) or 'Brak wskazań detektorów w odtworzeniu.')
    if any(x['value']=='U' and k.startswith('rule/pair') for k,x in rules.items()):
        preview+='\nBrak podstawy porównania dla części par. Sprawdź liczności R1.'
    if all(s['total']==0 for s in c['sources']):preview+='\nPełny odczyt · 0 zdarzeń'
    for s in c['sources']:
        if s['state']=='denied':preview+='\n'+s['name']+' · Odmowa · pełna liczba nieznana'
        elif s['backlog']:preview+='\n'+s['name']+' · Kolejka · czas wystąpienia nieustalony'
    preview+=('\n\nPriorytet hosta '+str(result['host'])+'   ·   '+modeltext+
              '\nOceny hosta dotyczą bieżącej próbki. R1 i nowość porównują historię.'+
              '\nKontrola syntetyczna · '+str(c['lab']['name'])+
              '\n\nPrzyczyna zdarzeń nieustalona. Brakuje powiązania z obiektem i niezależnym skutkiem.')
    theories=('\n\nPorównaj zasięg i rytm źródeł przed i po oknie. Sprawdź wersję obserwatora i kolejkę. '
              'Powtórzenie przy ciągłym odczycie osłabia wyjaśnienie samym powrotem dostępu. '
              'Alternatywą jest zwykła zmiana aktywności. Do rozstrzygnięcia potrzeba niezależnego pomiaru obiektu.'
              '\nWspólna próbka nie stanowi dwóch potwierdzeń. Kolejność wewnątrz okna jest nieznana.')
    events=[]
    for x in c['sources']:
        txt='pełny odczyt · '+str(x['total']) if x['total'] is not None else (
            'odmowa' if x['state']=='denied' else 'kolejka' if x['backlog'] else 'luka')+' · pełna liczba nieznana'
        events.append(x['id']+'   '+x['name']+'   '+txt)
        events.extend(x['id']+'/'+g+'   '+x['name']+'   '+g+' × '+str(n) for g,n in x['groups'].items())
    prior=[]
    for n,utc,raw in db.execute('select i,utc,channels from cycles where i<? order by i desc limit 20',(c['i'],)):
        prior.append('#'+str(n+1)+'   '+utc+'   '+' / '.join(str(x['count']) if alarm.complete(x) else '—' for x in decode(raw)))
    events+=['','Wcześniejsze okna · System / Application / Defender / Security']+prior
    layers=['Warstwy · pokrycie dla badanego obiektu']
    layers.append('Brak źródła dla '+str(sum(x['coverage']=='missing' for x in c['layers'].values()))+' z 7 warstw')
    for k,item in sorted(c['layers'].items(),key=lambda x:x[1]['coverage']=='missing'):
        layers.append(k+'  '+item.get('scope','Brak źródła')+' · '+item['required'])
    rules_text=['T spełniony   F niespełniony   U brak podstawy']
    for k,r in rules.items():
        rules_text.append(k+'   '+r['value']+'   '+label(r,c)+'\n'+r['formula']+'\n'+fmt(r['values']))
    engine=next((x['payload'] for x in doc['extensions'] if x['kind']=='engine'),{})
    rules_text+=['Projekt współczesny · bez potwierdzenia definicji historycznej']+[
        r['name']+' · '+r['why']+' · '+str(r['val']) for r in engine.get('rules',[])]
    obj={x['id']:fmt(x) for part in ('sources','artifacts','rules','signals') for x in c[part]}
    if engine.get('status')=='current':
        for j,r in enumerate(engine['rules']):obj['engine/'+str(j)]=r['name']+'\n'+r['why']
    record=canonical(doc)
    load_record(record)
    public=dict(schema='WindowSummary/1',coverage=[x['quality'] for x in c['sources']],
                omitted=['identifiers','times','counts','history','models','ledger','notes'],
                reproducible=False)
    public['digest']=digest(public)
    later=doc['extensions'][0]['payload']
    recovery='\n'.join(k+(' · potwierdzony powrót w oknie #'+str(v[2]) if v[2] is not None else ' · brak potwierdzenia powrotu · '+str(v[3])+'/3') for k,v in later['recovery'].items())
    return dict(key=c['key'],run=c['run'],utc=c['utc'],number=c['number'],hash=doc['core_sha256'],
                record=record.decode(),redacted=fmt(public),choices=choices,objects=obj,edges=c['graph']['edges'],
                engine=engine.get('rules',[]),preview=preview,later=recovery+'\n'+fmt(later),pending=result['status']=='pending',
                pages=[preview+theories+'\n\nSesja obserwatora · '+str(c['session'])+'\nOdstęp w ms · '+str(result['elapsed_ms']),
                       '\n'.join(events),'\n\n'.join(layers),'\n\n'.join(rules_text),
                       'Brak oceny tej hipotezy. Historyczne głosy dotyczą priorytetu hosta.\n'+fmt(c['models']),
                       fmt(doc),'Rejestr aplikacji · skutek zewnętrzny nieustalony\n'+fmt(op)])


K3_MODE='reconstruct_k3'

def security_cursor_bounds(db, core):
    """Only contiguous committed windows with complete same-context Security counts."""
    i=core['i']
    if i<=0:return None
    prior=db.execute('select channels from cycles where i=?',(i-1,)).fetchone()
    if prior is None:return None
    previous=make_source(3,decode(prior[0])[3])
    current=core['sources'][3]
    lo,hi=previous['cursor'],current['cursor']
    if (previous['quality']==current['quality']=='ok' and previous['source']==current['source']
        and previous['source'] and type(lo) is int and type(hi) is int
        and 0<lo<hi<2**63 and hi-lo<=512 and current['total']==hi-lo):
        return (lo,hi)
    return None


def serve(req,exchange,root=ROOT):
    mode=req.get('mode')
    if mode not in (None,'ai','reconstruct','variant',EXPERIMENTAL_MODE,K3_MODE):
        raise ValueError('unknown analysis mode')
    if 'candidate_only' in req or 'native_bielik' in req:
        raise ValueError('experimental contract requires explicit mode')
    experimental=mode==EXPERIMENTAL_MODE
    consolidated=mode==K3_MODE
    if consolidated and (type(req.get('hash')) is not str or re.fullmatch('[a-f0-9]{64}',req['hash']) is None):
        raise ValueError('K3 requires exact snapshot')
    if experimental and (type(req.get('case')) is not str or not req['case']
                         or type(req.get('basis')) is not str or not req['basis']
                         or type(req.get('hash')) is not str
                         or re.fullmatch('[a-f0-9]{64}',req['hash']) is None):
        raise ValueError('experimental contract requires exact case, basis and snapshot')
    run,i,utc=req['run'],req['i'],req['utc']
    db,after,at=read_snapshot(root,run,i,utc)
    with closing(db):
        doc=explain_window(db,run,i,after,at)
        c=doc['core']
        if req.get('hash') and req['hash']!=doc['core_sha256']:raise ValueError('snapshot changed')
        if req.get('case') and req['case'] not in [s['case_id'] for s in c['signals']]:raise ValueError('case not found')
        if req.get('basis') and not any(s['case_id']==req.get('case') and req['basis'] in s['bases'] for s in c['signals']):raise ValueError('basis')
        if mode in ('reconstruct',EXPERIMENTAL_MODE,K3_MODE):
            if req.get('hash')!=doc['core_sha256'] or c['results']['status']=='pending':
                raise ValueError('incomplete snapshot')
            from hypotheses_v2 import investigate
            selection={'basis':req['basis']} if req.get('basis') else {}
            bounds=security_cursor_bounds(db,c) if consolidated else None
            if bounds is not None:selection['cursor_bounds']=bounds
            narrative=investigate(c,candidate_only=True,native_bielik=True,**selection) if experimental else investigate(c,operator_case=True,artifact_allowed=lambda:(root/'STOP').is_file(),**selection) if consolidated else investigate(c,**selection)
            if target(root,run,False).parent.name!=run:
                raise ValueError('trial changed')
            # K3 and I1 results must still belong to the same selected snapshot.
            current, later, checked_at=read_snapshot(root,run,i,utc)
            with closing(current):
                if explain_window(current,run,i,later,checked_at)['core_sha256']!=doc['core_sha256']:
                    raise ValueError('snapshot changed during investigation')
                if consolidated and security_cursor_bounds(current,c)!=bounds:
                    raise ValueError('cursor changed during investigation')
            if experimental:
                return dict(text=narrative+'\nTryb: EKSPERYMENTALNY I1 (candidate-only / native Bielik)'
                            +'\nSnapshot SHA256: '+doc['core_sha256'],mode=EXPERIMENTAL_MODE,
                            hash=doc['core_sha256'],run=run,utc=utc,number=i+1,
                            case_id=req['case'],basis=req['basis'])
            if consolidated:
                return dict(text=narrative+'\nTryb: RAPORT OPERATORSKI K3 (doradczy)\nSnapshot SHA256: '+doc['core_sha256'],
                            mode=K3_MODE,hash=doc['core_sha256'],run=run,utc=utc,number=i+1,
                            case_id=req.get('case'),basis=req.get('basis'))
            return dict(text=narrative+'\nSnapshot SHA256: '+doc['core_sha256'])
        if req.get('mode')=='ai':
            if not (root/'STOP').is_file():raise ValueError('active trial')
            from hypotheses_v2 import compare
            return dict(text=json.dumps(compare(doc,req['blind'],req['question'],req.get('basis')),ensure_ascii=False,indent=2))
        if req.get('mode')=='variant':
            started=time.monotonic()
            result=simulate(db,doc,req['number'],req['channel'],req.get('group'),req.get('count'))
            result['ms']=int(1000*(time.monotonic()-started))
            return dict(text='SYMULACJA · bez zmiany historii\n'+json.dumps(result,ensure_ascii=False,indent=2))
        if c['results']['status']!='pending':
            depth=req['depth']
            if type(depth)!=int or not 0<=depth<=4641:raise ValueError('depth')
            folder=root/'model-local' if req.get('feeds') else root/'runs'/run/'unused'
            rows=observe5.read(db,15,depth,run,folder=folder)[-depth-1:]
            attach_engine(doc,rows,exchange)
        if target(root,run,False).parent.name!=run:raise ValueError('run changed')
        return present(doc,db)


def handoff(message):
    emit(message)
    return receive()


if __name__=='__main__':
    try:emit(serve(receive(),handoff))
    except Exception as exc:
        emit(dict(error=type(exc).__name__+' · '+str(exc)[:155]))
