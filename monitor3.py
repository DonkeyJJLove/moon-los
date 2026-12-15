"""MOON observation pilot. Only the private lab ledger can be changed."""
import argparse, concurrent.futures, datetime as dt, http.client, json, os, sqlite3
import subprocess, threading, time,  sys, shutil
from pathlib import Path

from contextlib import closing
if sys.flags.isolated:sys.path.insert(0,str(Path(__file__).resolve().parent))
import gate3 as gate
ROOT=Path(__file__).resolve().parent
if ROOT.name in ("engine14","engine15"):ROOT=ROOT.parent

NAMES=['System','Application','Defender','Security']
MODELS={'Bielik':18772,'GPT-OSS':8772}
EXAMPLES=['zgodność','inny dokument','brak pomiaru','zmiana wersji','cofnięcie przy zapisie','zgodność po zmianie']
def stamp(t=None):
    return dt.datetime.fromtimestamp(time.time() if t is None else t,dt.timezone.utc).isoformat(timespec='seconds')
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
    def call(method,path,body=None):
        nonlocal phase
        phase='transport'
        with closing(http.client.HTTPConnection('127.0.0.1',port,timeout=14)) as c:
            c.request(method,path,body=encode(body).encode() if body else None,headers={'Content-Type':'application/json'})
            res=c.getresponse()
            phase='status'
            if res.status!=200:raise ValueError('model status')
            phase='schema'
            return json.loads(res.read(262144))
    try:
        models=call('GET','/v1/models')
        phase='models endpoint'
        model=models['data'][0]['id']
        prompt=('Audit rows of evidence. A row is [ID, value, value]. The first number is its ID, not a value. Compare the last two values ONLY inside each row. Return the ID of the FIRST row with unequal known numbers. If all rows agree, return 0. Output only {"row":integer}. Example: [[1,9,9],[2,4,5]] -> {"row":2}. Example: [[1,12,12],[2,0,0]] -> {"row":0}.')
        schema=dict(type='object',additionalProperties=False,required=['row'],properties={'row':dict(type='integer')})
        def review(table):
            nonlocal phase
            packet,labels=model_rows(table)
            out=call('POST','/v1/chat/completions',dict(model=model,temperature=0,seed=20261215,max_tokens=512,reasoning_effort='low',
                messages=[dict(role='system',content=prompt),dict(role='user',content=encode(packet))],
                response_format=dict(type='json_schema',json_schema=dict(name='review',strict=True,schema=dict(schema,properties={'row':{'type':'integer','enum':list(range(len(labels)))}})))))
            phase='schema'
            c=out['choices'][0]
            phase='binding'
            if out.get('model')!=model or c['finish_reason']!='stop':raise ValueError('bad binding')
            phase='schema'
            return decode(c['message']['content'],labels)
        o={'protocol':'ordered-v2','model':Path(model).name}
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
def cycle(db):
    prev=db.execute('select i,channels from cycles order by i desc limit 1').fetchone()
    i=prev[0]+1 if prev else 0
    curs=[s['to'] for s in json.loads(prev[1])] if prev else [-1]*4
    try:batch=collect(curs)
    except Exception as e:batch=[dict(ok=False,to=c,count=0,groups={},gap=True,more=False,error=type(e).__name__) for c in curs]
    x=signals(batch)
    rows,expected,allowed=fixture(i)
    payload=dict(host=[[3,0,x['defender_1116']],[2,0,x['critical']],[1,0,x['errors']],[4,1,None if x['gap'] else 1]],lab=rows)
    with db:
        result=enforce(db,i,rows,allowed)
        goal=['zapis','blokada','oczekiwanie','blokada','blokada','zapis'][i%6]
        lab=dict(name=EXAMPLES[i%6],row=expected,outcome=result,correct=result==goal)
        db.execute('insert into cycles values(?,?,?,?,?,NULL)',(i,stamp(),encode(batch),encode(x),encode(lab)))
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        ans=dict(zip(MODELS,pool.map(lambda port:classify(port,payload),MODELS.values())))
    with db:
        db.execute('update cycles set answer=? where i=?',(encode(ans),i))
        # AI can withhold an additional lab copy, never grant a permission.
        if all(type(r.get('lab')) is int and r['lab']==0 for r in ans.values()):
            db.execute('insert into reviewed select r.i,r.revision from released r join vault v on r.i=v.i and v.allowed=1 and r.revision=v.revision where r.i=?',(i,))
        lab['ai_copy']=bool(db.execute('select 1 from reviewed where i=?',(i,)).fetchone())
        db.execute('update cycles set lab=? where i=?',(encode(lab),i))
    return any(s['more'] for s in batch)
def summary(db):
    config=db.execute('select start,deadline from config').fetchone()
    rows=db.execute('select * from cycles order by i desc').fetchall()
    stats={m:dict(answered=0,match=0,lab=0) for m in MODELS}
    out=dict(lost_seconds=0,ai_ok=0,samples=len(rows),start=stamp(config[0]),end=stamp(config[1]),events=[0]*4,coverage=[0]*4,gaps=0,lab_ok=0,stats=stats,alerts=0,latest=[],attention=[])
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
        out['lab_ok']+=int(lab['correct'])
        out['ai_ok']+=int(lab.get('ai_copy') is (i%6 in (0,5)))
        for m,v in stats.items():
            reply=ans.get(m,{})
            v['answered']+=int(valid_vote(reply.get('host')))
            v['match']+=int(valid_vote(reply.get('host')) and reply['host']==ref)
            v['lab']+=int(type(reply.get('lab')) is int and reply['lab']==lab['row'])
            review|=not valid_vote(reply.get('host')) or reply['host']!=ref
        item=dict(i=i,utc=utc,ref=ref,host=x,lab=lab,models=ans,review=review,counts=[s['count'] if s['ok'] else '—' for s in channels],top=[sorted(s['groups'].items(),key=lambda kv:-kv[1])[:5] for s in channels])
        if len(out['latest'])<15:out['latest'].append(item)
        if review:
            out['alerts']+=1
            if len(out['attention'])<12:out['attention'].append(item)
    return out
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

    parser.add_argument('--report',action='store_true')
    parser.add_argument('--smoke',action='store_true')
    args=parser.parse_args()
    folder=ROOT/('validation' if args.smoke else 'runs')
    folder.mkdir(exist_ok=True)
    pointer=folder/'last.txt'
    if args.report:
        run=folder/pointer.read_text().strip()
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
        run=folder/pointer.read_text().strip() if pointer.exists() else None
        if not run or args.smoke or (run/'DONE').exists():
            run=folder/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            run.mkdir();pointer.write_text(run.name)
        stop=ROOT/'STOP'
        if not args.smoke:stop.unlink(missing_ok=True)
        with closing(sqlite3.connect(run/'data.sqlite')) as db:
            init(db)
            gate.prepare(db)
            agent_view={}
            now=time.time()
            with db:db.execute('insert or ignore into config values(1,?,?)',(now,now+3600*args.hours))
            start,end=db.execute('select start,deadline from config').fetchone()
            status='paused'
            def refresh():
                o=summary(db);o.update(status=status,updated=stamp(),elapsed_slots=max(1,int((time.time()-start)/60)+1))
                o['agents']=agent_view

                publish(run/'report.json',o)
                return o
            try:
                status='running'
                refresh()
                while time.time()<end and (args.smoke or not stop.exists()):
                    tick=time.monotonic()
                    if shutil.disk_usage(folder).free<512*1024**2:raise OSError('low disk')
                    backlog=cycle(db)
                    
                    try:agent_view=gate.update(db,run/'advice')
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
                    while time.monotonic()-tick < (5 if backlog else 60) and time.time()<end and not stop.exists():time.sleep(1)
                status='completed' if args.smoke or time.time()>=end else 'stopped'
            except KeyboardInterrupt:status='stopped'
            finally:
                refresh()
                if status=='completed':(run/'DONE').touch()
                print(run/'report.json')

if __name__=='__main__':main()
