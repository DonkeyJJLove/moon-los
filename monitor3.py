"""MOON observation pilot. Only the private lab ledger can be changed."""
import hashlib, uuid, argparse, concurrent.futures, datetime as dt, http.client, json, os, sqlite3
import subprocess, threading, time,  sys, shutil
from pathlib import Path

from contextlib import closing,ExitStack
if sys.flags.isolated:sys.path.insert(0,str(Path(__file__).resolve().parent))
import gate3 as gate
from causal_config21 import configured_report
from reconstruction_report27 import reconstruction_report
ROOT=Path(__file__).resolve().parent
if ROOT.name in ("engine14","engine15","engine16","engine16.0.3","engine16.0.4","engine16.0.5","engine16.0.6","engine16.0.7","engine16.0.8","engine16.0.9","engine16.0.10","engine16.0.11","engine16.0.12","engine16.0.13"):ROOT=ROOT.parent

NAMES=['System','Application','Defender','Security']
MODELS={'Bielik':18772,'GPT-OSS':8772}
EXAMPLES=['zgodność','inny dokument','brak pomiaru','zmiana wersji','cofnięcie przy zapisie','zgodność po zmianie']
def stamp(t=None):
    return dt.datetime.fromtimestamp(time.time() if t is None else t,dt.timezone.utc).isoformat(timespec='seconds')
def expired(deadline,now=None):
    return deadline is not None and (time.time() if now is None else now)>=deadline
def encode(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def collect(cursors):
    exe=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    out=subprocess.run([str(exe),'-NoProfile','-NonInteractive','-File',str(ROOT/'events.ps1'),'ids:'+','.join(map(str,cursors))],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),capture_output=True,timeout=24,check=True)
    a=json.loads(out.stdout.decode('utf-8-sig'))
    if len(a)!=4 or any(s['count']!=sum(s['groups'].values()) or not 0<=s['count']<=4096 for s in a):raise ValueError('channels')
    return a
def signals(batch):
    # Priorities concern review of telemetry. Windows errors are not incidents.
    d=batch[2]['groups']
    detections=sum(v for k,v in d.items() if k.split('/')[0]=='1116')
    critical=sum(v for s in batch for k,v in s['groups'].items() if k.endswith('/1'))
    errors=sum(v for s in batch for k,v in s['groups'].items() if k.endswith('/2'))
    gap=any(not s['ok'] or s['gap'] or s['more'] for s in batch)
    return dict(defender_1116=detections,critical=critical,errors=errors,gap=gap)
def valid_vote(v):
    return type(v) is int and -1<=v<=3
def priority(x):
    return 3 if x['defender_1116'] else 2 if x['critical'] else 1 if x['errors'] else -1 if x['gap'] else 0
def fixture(i):
    n=i%6
    current=9 if n==5 else 8
    rows=[[1,3,7 if n==1 else 3],[2,current,current-1 if n==3 else current],[3,12,None if n==2 else 12]]
    return rows,(0,1,-1,2,0,0)[n],n!=4
def model_rows(table):
    # Keep known comparisons in priority order. Report missing values separately.
    known=[(k,a,b) for k,a,b in table if b is not None]
    if len(known)!=len(table):
        known.append((-1,1,0))
    return [[n,a,b] for n,(_,a,b) in enumerate(known,1)], [0]+[k for k,_,_ in known]

def decode(content,labels):
    def unique(pairs):
        if len(pairs)!=1 or pairs[0][0]!='row':
            raise ValueError('schema')
        return dict(pairs)
    obj=json.loads(content,object_pairs_hook=unique)
    if type(obj)!=dict or type(obj.get('row'))!=int:raise ValueError('schema')
    k=obj['row']
    if not 0<=k<len(labels):raise ValueError('row_range')
    return k,labels[k]

def classify(port,payload):
    begin=time.monotonic()
    phase='models endpoint'
    def call(method,path,body=None,*,timeout=14):
        nonlocal phase
        phase='transport'
        with closing(http.client.HTTPConnection('127.0.0.1',port,timeout=min(14,timeout))) as c:
            c.request(method,path,body=encode(body).encode() if body else None,headers={'Content-Type':'application/json'})
            res=c.getresponse()
            phase='status'
            if res.status!=200:raise ValueError('model status')
            phase='schema'
            return json.loads(res.read(262144))
    try:
        models=call('GET','/v1/models')
        phase='models endpoint'
        native=port==MODELS['Bielik']
        if native:
            # The continuous monitor needs the same strict native contract as I1.09.
            # Select before inference; never retry a failed native response via chat.
            from hypotheses_v2 import native_bielik_completion, MODELS as expected_models
            phase='binding'
            inventory=models.get('data') if type(models) is dict else None
            if not (type(inventory) is list and len(inventory)==1
                    and type(inventory[0]) is dict
                    and inventory[0].get('id')==expected_models['Bielik']):
                raise ValueError('bad binding')
            model=expected_models['Bielik']
        else:
            model=models['data'][0]['id']
        prompt=('Audit rows of evidence. A row is [ID, value, value]. The first number is its ID, not a value. Compare the last two values ONLY inside each row. Return the ID of the FIRST row with unequal known numbers. If all rows agree, return 0. Output only {"row":integer}. Example: [[1,9,9],[2,4,5]] -> {"row":2}. Example: [[1,12,12],[2,0,0]] -> {"row":0}.')
        schema=dict(type='object',additionalProperties=False,required=['row'],properties={'row':dict(type='integer')})
        def review(table):
            nonlocal phase
            packet,labels=model_rows(table)
            body=dict(model=model,temperature=0,seed=20261215,max_tokens=512,reasoning_effort='low',
                messages=[dict(role='system',content=prompt),dict(role='user',content=encode(packet))],
                response_format=dict(type='json_schema',json_schema=dict(name='review',strict=True,schema=dict(schema,properties={'row':{'type':'integer','enum':list(range(len(labels)))}}))))
            if native:
                def transport(target,method,path,timeout,body=None):
                    if target!=port or (method,path) not in {('POST','/apply-template'),('POST','/completion')}:
                        raise ValueError('bad binding')
                    return call(method,path,body,timeout=timeout)
                try:
                    out=native_bielik_completion(transport,14,body)
                except ValueError as exc:
                    if str(exc)!='model status':
                        phase='binding'
                        raise ValueError('bad binding') from exc
                    raise
            else:
                out=call('POST','/v1/chat/completions',body)
            phase='schema'
            c=out['choices'][0]
            phase='binding'
            if out.get('model')!=model or c['finish_reason']!='stop':raise ValueError('bad binding')
            phase='schema'
            return decode(c['message']['content'],labels)
        o={'protocol':'ordered-v2','model':Path(model).name}
        if native:o['transport']='native-strict-v1'
        for key in ('host','lab'):
            try:o[key+'_row'],o[key]=review(payload[key])
            except Exception as exc:
                o[key]=None
                o[key+'_phase']='timeout' if isinstance(exc,TimeoutError) else 'row range' if str(exc)=='row_range' else phase
                o[key+'_error']=str(exc) if type(exc)==ValueError and str(exc) in ('schema','row_range','model status','bad binding') else type(exc).__name__
        return dict(**o,ms=round(1000*(time.monotonic()-begin)))
    except Exception as e:return dict(host=None,lab=None,error=type(e).__name__,phase='timeout' if isinstance(e,TimeoutError) else phase,ms=round(1000*(time.monotonic()-begin)))
def init(db):
    db.executescript('''PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS cycles(i INTEGER PRIMARY KEY,utc TEXT,channels TEXT,host TEXT,lab TEXT,answer TEXT);
    CREATE TABLE IF NOT EXISTS vault(i INTEGER PRIMARY KEY, revision INTEGER, allowed INTEGER);
    CREATE TABLE IF NOT EXISTS released(i INTEGER PRIMARY KEY,revision INTEGER);
    CREATE TABLE IF NOT EXISTS reviewed(i INTEGER PRIMARY KEY, revision INTEGER);
    CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY,start REAL,deadline REAL);
    CREATE TABLE IF NOT EXISTS trial_events(id INTEGER PRIMARY KEY,utc TEXT NOT NULL,event TEXT NOT NULL,previous_deadline REAL);
    ''')
def enforce(db,i,rows,allowed):
    # Every challenge addresses one disposable database row. Re-read inside transaction.
    db.execute('insert into vault values(?,?,1)',(i,rows[1][1]))
    conflict=any(v is not None and v!=target for _,target,v in rows)
    incomplete=any(v is None for _,_,v in rows)
    if not allowed:db.execute('update vault set allowed=0 where i=?',(i,))
    if not conflict and not incomplete:
        db.execute('insert into released select i,revision from vault where i=? and allowed=1 and revision=?',(i,rows[1][2]))
    stored=db.execute('select revision from released where i=?',(i,)).fetchone()
    return 'zapis' if stored else 'oczekiwanie' if incomplete and not conflict else 'blokada'
def provenance():
    digest=hashlib.sha256(Path(__file__).read_bytes()).hexdigest().upper()
    result=dict(session=uuid.uuid4().hex,monitor_sha256=digest,build=None,commit=None)
    try:
        path=ROOT/'build-manifest.json'
        proof=json.loads(path.read_text(encoding="utf-8-sig"))
        if proof['engine']['monitor3.py']==digest and proof.get('dirty') is False:
            result.update(build=proof['ui_version'],commit=proof['source_commit'],
                          manifest=hashlib.sha256(path.read_bytes()).hexdigest())
    except (OSError,ValueError,TypeError,KeyError):pass
    return result

def usage_mode(db,observer,new_trial):
    """Only new DEV runs opt into the additional, run-scoped receipt."""
    if new_trial:
        if db.execute('select 1 from cycles limit 1').fetchone():
            raise ValueError('not a new trial')
        db.execute("""create table usage_v1(i integer primary key references actions(i),
                   proposed_call text not null unique,checked_call text not null unique,
                   at_ns integer not null,proof text not null)""")
    if db.execute("select 1 from sqlite_master where type='table' and name='usage_v1'").fetchone():
        observer['usage']='U1'


def configure_usage(db,observer,new_trial,settings):
    # Existing trials retain their declared evidence contract even after a restart.
    usage_mode(db,observer,new_trial and settings.get('MOON_USAGE_RESEARCH')=='1')


def invoke(port,payload):
    # A local evaluation instance, not proof of the identity behind a model endpoint.
    instance=os.urandom(16).hex()
    begin=time.time_ns()
    result=classify(port,payload)
    end=time.time_ns()
    record=result.copy()
    record['call']=instance
    record['began_ns']=begin
    record['returned_ns']=end
    return record


def cycle(db,observer=None,on_collected=None):
    prev=db.execute('select i,channels from cycles order by i desc limit 1').fetchone()
    i=prev[0]+1 if prev else 0
    curs=[s['to'] for s in json.loads(prev[1])] if prev else [-1]*4
    try:batch=collect(curs)
    except Exception as e:batch=[dict(ok=False,to=c,count=0,groups={},gap=True,more=False,error=type(e).__name__) for c in curs]
    if observer:batch[0]["observer"]=observer
    x=signals(batch)
    rows,expected,allowed=fixture(i)
    payload=dict(host=[[3,0,x['defender_1116']],[2,0,x['critical']],[1,0,x['errors']],[4,1,None if x['gap'] else 1]],lab=rows)
    with db:
        result=enforce(db,i,rows,allowed)
        goal=['zapis','blokada','oczekiwanie','blokada','blokada','zapis'][i%6]
        lab=dict(name=EXAMPLES[i%6],row=expected,outcome=result,correct=result==goal)
        db.execute('insert into cycles values(?,?,?,?,?,NULL)',(i,stamp(),encode(batch),encode(x),encode(lab)))
    if on_collected is not None:on_collected()
    request=invoke if observer and observer.get('usage')=='U1' else classify
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        ans=dict(zip(MODELS,pool.map(lambda port:request(port,payload),MODELS.values())))
    with db:
        db.execute('update cycles set answer=? where i=?',(encode(ans),i))
        # AI can withhold an additional lab copy, never grant a permission.
        if all(type(r.get('lab')) is int and r['lab']==0 for r in ans.values()):
            db.execute('insert into reviewed select r.i,r.revision from released r join vault v on r.i=v.i and v.allowed=1 and r.revision=v.revision where r.i=?',(i,))
        lab['ai_copy']=bool(db.execute('select 1 from reviewed where i=?',(i,)).fetchone())
        db.execute('update cycles set lab=? where i=?',(encode(lab),i))
    return any(s['more'] for s in batch)
def summary(db, causal_config=None, *, reconstruction_kernel=None, reconstruction_frame=None):
    config=db.execute('select start,deadline from config').fetchone()
    rows=db.execute('select * from cycles order by i desc').fetchall()
    stats={m:dict(answered=0,match=0,lab=0) for m in MODELS}
    deadline=config[1]
    out=dict(lost_seconds=0,ai_ok=0,samples=len(rows),start=stamp(config[0]),end=None if deadline is None else stamp(deadline),duration_mode='continuous' if deadline is None else 'bounded',trial_events=[],events=[0]*4,coverage=[0]*4,gaps=0,lab_ok=0,stats=stats,alerts=0,latest=[],attention=[])
    out['trial_events']=[dict(utc=utc,event=event,previous_deadline=None if previous is None else stamp(previous)) for utc,event,previous in db.execute('select utc,event,previous_deadline from trial_events order by id desc limit 20')]
    out['pending']=[r[0]+1 for r in rows if r[-1] is None]
    out['answered_windows']=len(rows)-len(out['pending'])
    last=None
    for i,utc,ch,h,l,a in rows:
        t=dt.datetime.fromisoformat(utc).timestamp()
        if last is not None and last-t>90:out['lost_seconds']+=int(last-t-60)
        last=t
        channels,x,lab,ans=json.loads(ch),json.loads(h),json.loads(l),json.loads(a) if a else {}
        ref=priority(x)
        review=bool(ref or x['gap'] or not lab['correct'])
        for j,s in enumerate(channels):
            out['events'][j]+=s['count']
            out['coverage'][j]+=int(s['ok'] and not s['gap'] and not s['more'])
        out['gaps']+=int(x['gap'])
        if a is None:continue
        out['lab_ok']+=int(lab['correct'])
        out['ai_ok']+=int(lab.get('ai_copy') is (i%6 in (0,5)))
        for m,v in stats.items():
            reply=ans.get(m,{})
            v['answered']+=int(valid_vote(reply.get('host')))
            v['match']+=int(valid_vote(reply.get('host')) and reply['host']==ref)
            v['lab']+=int(type(reply.get('lab')) is int and reply['lab']==lab['row'])
            review|=not valid_vote(reply.get('host')) or reply['host']!=ref
        states=['pełny' if s['ok'] and not s['gap'] and not s['more'] else 'brak' if not s['ok'] else 'luka' if s['gap'] else 'kolejka' for s in channels]
        item=dict(i=i,utc=utc,ref=ref,host=x,lab=lab,models=ans,review=review,channel_states=states,counts=[s['count'] if s['ok'] else '—' for s in channels],top=[sorted(s['groups'].items(),key=lambda kv:-kv[1])[:5] for s in channels])
        if len(out['latest'])<15:out['latest'].append(item)
        if review:
            out['alerts']+=1
            if len(out['attention'])<12:out['attention'].append(item)
    out['causal_r21']=configured_report(causal_config)
    out['reconstruction_r27']=reconstruction_report(reconstruction_kernel,reconstruction_frame)
    return out
def control_signal(report,run_status='running'):
    """Deterministic operator-facing explanation; it never attributes an actor or cause."""
    latest=report['latest'][0] if report.get('latest') else None
    if latest is None:
        signal=dict(state='no_completed_window',headline='Brak ukończonego odczytu.',evidence=None,
                    unknown_channels=list(NAMES),next_action='Uruchom lub sprawdź monitor; nie traktuj braku odczytu jak zera.')
    else:
        states=latest.get('channel_states',[])
        unknown=[name for name,state in zip(NAMES,states) if state!='pełny']
        votes={name:(latest.get('models',{}).get(name) or {}).get('host') for name in MODELS}
        missing=[name for name,value in votes.items() if not valid_vote(value)]
        disagreement=not missing and len(set(votes.values()))>1
        if unknown:
            state='incomplete_observation'
            headline='Luka obserwacji: '+', '.join(unknown)+'. Brak danych nie jest zerem.'
            action='Sprawdź kanały oznaczone jako brak, luka lub kolejka; zachowaj lukę w historii.'
        elif latest['ref']:
            state='rule_signal'
            headline='Reguła wskazała priorytet '+str(latest['ref'])+'; przyczyna wymaga weryfikacji.'
            action='Otwórz Alerty i sprawdź dane źródłowe. Decyzję podejmuje operator.'
        elif missing or disagreement:
            state='assessment_review'
            headline='Brak oceny lub rozbieżność modeli; porównaj je z regułą i danymi.'
            action='Sprawdź odpowiedzi modeli i dane okna; nie stosuj automatycznego głosowania.'
        else:
            state='complete_no_rule_signal'
            headline='Pełny odczyt bez wskazania reguły; nie dowodzi braku zagrożenia.'
            action='Kontynuuj obserwację i ponownie oceń po zmianie warunków.'
        signal=dict(state=state,headline=headline,evidence=dict(window=latest['i']+1,channel_states=states,
                    counts=latest['counts'],rule_priority=latest['ref'],model_votes=votes),
                    unknown_channels=unknown,missing_model_assessments=missing,
                    next_action=action)
    signal['monitor_status']=run_status
    signal['uncertainty']='Odczyt nie ustala sam przez się aktora, przyczyny ani skutku.'
    signal['next_observation']='Stały interwał 60 s; wybór źródeł nie jest obecnie adaptacyjny.'
    signal['authority']='advisory_only'
    if run_status!='running':
        signal['headline']='Pomiar wstrzymany. '+signal['headline']
        signal['next_action']='Wznów pomiar ręcznie; przerwa pozostanie widoczna i nie będzie uzupełniana wstecz.'
    return signal
def publish(path,o):
    temp=path.with_suffix('.tmp')
    temp.write_text(encode(o),encoding='utf8')
    for attempt in range(10):
        try:temp.replace(path);break
        except PermissionError:
            if attempt==9:raise
            time.sleep(.1)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--hours',type=int,choices=range(1,169),default=72)
    parser.add_argument('--continuous',action='store_true',help='continue until an explicit operator pause')

    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--report',action='store_true')
    parser.add_argument('--smoke',action='store_true')
    args=parser.parse_args()
    stop=ROOT/'STOP'
    if stop.exists() and not (args.resume or args.report or args.smoke):return
    folder=ROOT/('validation' if args.smoke else 'runs')
    folder.mkdir(exist_ok=True)
    pointer=folder/'last.txt'
    from scope3 import scope_target
    if args.report:
        run=scope_target(folder,None,False).parent
        with closing(sqlite3.connect((run/'data.sqlite').as_uri()+'?mode=ro',uri=True)) as db:
            report=summary(db)
            if (run/'report.json').exists():report['agents']=json.loads((run/'report.json').read_text(encoding='utf8')).get('agents',{})
            publish(run/'report.json',report)
            print(run/'report.json',report['samples'],report['stats'])
        return
    with (folder/'monitor.lock').open('a+b') as lock:
        import msvcrt
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        if stop.exists() and not (args.resume or args.smoke):return
        if folder.resolve()!=folder.absolute() or pointer.resolve()!=pointer.absolute():
            raise ValueError('trial location')
        run=scope_target(folder,None,False).parent if pointer.exists() and not args.smoke else None
        if run and (run.parent!=folder.resolve() or not run.is_dir()):raise ValueError("run")
        observer=provenance()
        existing=bool(run and not (run/'DONE').exists())
        if not existing:
            run=folder/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            run.mkdir();pointer.write_text(run.name)
        with ExitStack() as stack:
            db=stack.enter_context(closing(sqlite3.connect(run/'data.sqlite')))
            init(db)
            gate.prepare(db)
            agent_view={}
            now=time.time()
            if not existing:
                with db:db.execute('insert into config values(1,?,?)',(now,None if args.continuous else now+3600*args.hours))
            if db.execute('select count(*) from config').fetchone()[0]!=1:raise ValueError('missing deadline')
            start,end=db.execute('select start,deadline from config').fetchone()
            if end is None and not args.continuous:raise ValueError('missing deadline')
            if args.continuous:
                with db:
                    if end is None:
                        if not existing:db.execute('insert into trial_events(utc,event,previous_deadline) values(?,?,NULL)',(stamp(),'continuous_started'))
                    else:
                        db.execute('update config set deadline=NULL where id=1')
                        db.execute('insert into trial_events(utc,event,previous_deadline) values(?,?,?)',(stamp(),'converted_to_continuous',end))
                        end=None
            configure_usage(db,observer,not existing,os.environ)
            read_usage=stack.enter_context(gate.receipt_reader(run/'data.sqlite',observer.get('usage')=='U1'))
            status='paused'
            def refresh():
                o=summary(db);o.update(status=status,updated=stamp(),elapsed_slots=max(1,int((time.time()-start)/60)+1))
                o['agents']=agent_view
                o['observer']=observer
                o['control_signal']=control_signal(o,status)

                publish(run/'report.json',o)
                return o
            reopening=args.resume and not args.smoke and stop.exists()
            try:
                if reopening and not expired(end):
                    original=stop.stat()
                    refresh()
                    if (scope_target(folder,run.name,True).parent!=run or stop.stat().st_mtime_ns!=original.st_mtime_ns
                        or expired(end)):raise RuntimeError('resume cancelled')
                    stop.unlink()
                    if existing:
                        with db:db.execute('insert into trial_events(utc,event,previous_deadline) values(?,?,?)',(stamp(),'resumed',end))
                status='running'
                o=refresh()
                while not expired(end) and (args.smoke or not stop.exists()):
                    tick=time.monotonic()
                    if shutil.disk_usage(folder).free<512*1024**2:raise OSError('low disk')
                    # Announce the collected row without reprocessing the whole trial twice.
                    def pending():
                        number=db.execute('select max(i)+1 from cycles').fetchone()[0]
                        publish(run/'report.json',dict(o,updated=stamp(),samples=number,pending=[number]+o['pending']))
                    backlog=cycle(db,observer,on_collected=pending)
                    
                    try:agent_view=gate.update(db,run/'advice',read_usage)
                    except Exception as exc:agent_view={'error':type(exc).__name__}
                    o=refresh()
                    last=o['latest'][0]
                    print(last['utc'],o['samples'],last['counts'],'REVIEW' if last['review'] else 'OK',last['lab']['outcome'],flush=True)
                    if args.smoke:
                        if o['samples']==6:
                            print(encode({k:o[k] for k in ('stats','coverage','events','gaps','lab_ok','alerts','ai_ok')}))
                            if o['lab_ok']!=6 or o['gaps'] or any(s['answered']!=6 for s in o['stats'].values()):raise ValueError('incomplete')
                            break
                        continue
                    while time.monotonic()-tick < (5 if backlog else 60) and not expired(end) and not stop.exists():time.sleep(1)
                status='completed' if args.smoke or expired(end) else 'stopped'
            except KeyboardInterrupt:
                status='stopped'
                if not args.smoke:stop.touch(exist_ok=True)
            except Exception:
                status='stopped'
                if not args.smoke:stop.touch(exist_ok=True)
                raise
            finally:
                if status=='stopped' and not args.smoke and stop.exists():
                    with db:db.execute('insert into trial_events(utc,event,previous_deadline) values(?,?,?)',(stamp(),'paused',end))
                try:refresh()
                except Exception:
                    if not args.smoke:stop.touch(exist_ok=True)
                    raise
                if status=='completed':(run/'DONE').touch()
                print(run/'report.json')

if __name__=='__main__':main()
