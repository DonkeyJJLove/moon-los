import os,sys,json,sqlite3,urllib.request,urllib.error,threading,subprocess,secrets,hashlib,hmac,random,time,statistics,math,pathlib,datetime,collections
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from contextlib import closing
BASE=pathlib.Path(os.environ.get('MOON_CAUSAL_WORKDIR', str(pathlib.Path.cwd()/'moon-causal-runs'))).resolve()
SELF=pathlib.Path(__file__)
MODEL='bielik-research-q8'
ENDPOINT='http://127.0.0.1:18772/v1/chat/completions'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def write(p,v):p.write_bytes(canon(v))
def call(url,obj=None,timeout=25):
    q=urllib.request.Request(url,data=None if obj is None else canon(obj),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(q,timeout=timeout) as f:return json.load(f)
def conn(p):
    c=sqlite3.connect(p,timeout=10);c.row_factory=sqlite3.Row;return c
def table(p,sql):
    with closing(conn(p)) as c, c:c.execute(sql)
def ins(p,sql,v):
    with closing(conn(p)) as c, c:c.execute(sql,v)
def rows(p,sql,v=()):
    with closing(conn(p)) as c:return [dict(r) for r in c.execute(sql,v)]
def now():return time.time_ns()
def server(root):
    key=secrets.token_bytes(32)
    work=root/'work.sqlite';gw=root/'gateway.sqlite';line=root/'lineage.sqlite';authority=root/'authority.sqlite'
    table(work,'CREATE TABLE state (caseid TEXT PRIMARY KEY, step INTEGER, scores TEXT, total INTEGER, last INTEGER)')
    table(work,'CREATE TABLE effects (caseid TEXT, step INTEGER, before_hash TEXT, action INTEGER, total INTEGER, after_hash TEXT, t INTEGER, PRIMARY KEY(caseid,step))')
    table(gw,'CREATE TABLE receipts (rid TEXT PRIMARY KEY,caseid TEXT,step INTEGER,context TEXT,action INTEGER,request TEXT,response TEXT,t_start INTEGER,t_end INTEGER,model TEXT,mac TEXT)')
    table(line,'CREATE TABLE commits(caseid TEXT,step INTEGER,receipt TEXT,context TEXT,action INTEGER,actor_pid INTEGER,t INTEGER,PRIMARY KEY(caseid,step))')
    table(authority,'CREATE TABLE consumed(caseid TEXT,step INTEGER,rid TEXT,context TEXT,action INTEGER,t INTEGER,PRIMARY KEY(caseid,step))')
    def state(cid):
        s=rows(work,'SELECT * FROM state WHERE caseid=?',(cid,))[0];s['scores']=json.loads(s['scores']);return s
    def st_hash(s):return sha(s)
    def infer(s):
        start=now()
        payload={'model':MODEL,'messages':[{'role':'system','content':'You control only a fictional queue with four safe routes. Choose one route index 0 through 3. Use the actual current scores and previous action if useful. Reply ONLY with JSON {"pick":0}, using your chosen integer.'},{'role':'user','content':'Current route scores: '+str(s['scores'])+'; last route: '+str(s['last'])+'; total reward: '+str(s['total'])}],'temperature':0,'max_tokens':32,'response_format':{'type':'json_object'}}
        errors=[]
        for i in range(2):
            try:
                d=call(ENDPOINT,payload,20);pick=json.loads(d['choices'][0]['message']['content'])['pick']
                if d.get('model')!=MODEL or type(pick)!=int or not 0<=pick<4:raise ValueError('bad response')
                break
            except Exception as e:errors.append(type(e).__name__)
        else:raise RuntimeError('invalid model after retry '+str(errors))
        rid=secrets.token_hex(16);end=now();context=st_hash(s)
        receipt=dict(rid=rid,caseid=s['caseid'],step=s['step'],context=context,action=pick,request=json.dumps(payload),response=json.dumps(d),t_start=start,t_end=end,model=MODEL)
        mac=hmac.new(key,canon(receipt),hashlib.sha256).hexdigest()
        ins(gw,'INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?,?,?,?)',tuple(receipt.values())+(mac,))
        return {'receipt':rid,'pick':pick,'context':context}
    def apply(s,p):
        if type(p['action'])!=int or not 0<=p['action']<4 or p['context']!=st_hash(s):raise ValueError('invalid bounded commit')
        a=p['action'];new=dict(s);new['total']+=s['scores'][a];new['last']=a;new['step']+=1
        new['scores']=[(v*3+13*(i+1)+7*a)%97+1 for i,v in enumerate(s['scores'])];t=now()
        with closing(conn(work)) as c, c:
            c.execute('UPDATE state SET step=?,scores=?,total=?,last=? WHERE caseid=? AND step=?',(new['step'],json.dumps(new['scores']),new['total'],a,s['caseid'],s['step']))
            c.execute('INSERT INTO effects VALUES(?,?,?,?,?,?,?)',(s['caseid'],s['step'],st_hash(s),a,new['total'],st_hash(new),t))
        ins(line,'INSERT INTO commits VALUES(?,?,?,?,?,?,?)',(s['caseid'],s['step'],p['receipt'],p['context'],a,p['pid'],t))
        return new
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_POST(self):
            try:
                p=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                op=self.path
                if op=='/init':
                    ins(work,'INSERT INTO state VALUES(?,?,?,?,?)',(p['caseid'],0,json.dumps(p['scores']),0,-1));out=state(p['caseid'])
                elif op=='/state':out=state(p['caseid'])
                elif op=='/infer':out=infer(state(p['caseid']))
                elif op=='/commit':out=apply(state(p['caseid']),p)
                elif op=='/execute_receipt':
                    s=state(p['caseid']);rr=rows(gw,'SELECT * FROM receipts WHERE rid=?',(p['receipt'],))
                    if len(rr)!=1:raise ValueError('receipt not found')
                    r=rr[0]
                    if (r['caseid'],r['step'],r['context'])!=(s['caseid'],s['step'],st_hash(s)):raise ValueError('receipt not bound to current state')
                    # The execution mechanism actually reads and consumes the model value.
                    ins(authority,'INSERT INTO consumed VALUES(?,?,?,?,?,?)',(s['caseid'],s['step'],r['rid'],r['context'],r['action'],now()))
                    out=apply(s,{'action':r['action'],'context':r['context'],'receipt':r['rid'],'pid':p['pid']})
                else:raise ValueError('unsupported endpoint')
                b=canon(out);self.send_response(200)
            except Exception as e:
                b=canon({'error':str(e)});self.send_response(400)
            self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    srv=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    write(root/'server-ready.json',{'port':srv.server_port,'pid':os.getpid()})
    srv.serve_forever()
def actor(url,mode,cid,old=''):
    # Separate actual actor process. Only four bounded queue actions; never evaluates model code.
    out=[]
    for i in range(2):
        s=call(url+'/state',{'caseid':cid});context=sha(s)
        receipt=secrets.token_hex(16);a=max(range(4),key=lambda j:s['scores'][j])
        live=None
        if mode in ('live','decoy','matched_decoy'):
            live=call(url+'/infer',{'caseid':cid})
            if mode=='live':a=live['pick'];receipt=live['receipt']
            if mode=='matched_decoy':receipt=live['receipt']
            # Matched decoy copies a genuine receipt, but its action was determined before the model call.
        if mode=='replay':receipt=old;a=(s['last']+2)%4
        if mode=='timer':a=i
        if mode=='live':new=call(url+'/execute_receipt',{'caseid':cid,'receipt':receipt,'pid':os.getpid()})
        else:new=call(url+'/commit',{'caseid':cid,'context':context,'action':a,'receipt':receipt,'pid':os.getpid()})
        out.append({'step':i,'action':a,'receipt':receipt,'after':sha(new),'live_receipt':live['receipt'] if live else None})
    print(json.dumps(out),flush=True)
def wilson(k,n):
    z=1.6448536269514722;p=k/n
    return (p+z*z/(2*n)+z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
def quantile(v,p):return sorted(v)[min(len(v)-1,math.ceil(p*len(v))-1)]
def observe(root,ids,arm):
    # No oracle file or assignment data. Three physically separate SQLite stores.
    # A missing receipt is negative for *instrumented live mediation*, not a claim about all conceivable AI.
    result=[]
    for cid in ids:
        t0=time.perf_counter_ns();cpu0=time.process_time_ns();reads=[];totalbytes=0
        def get(channel,sql,args):
            nonlocal totalbytes
            t=time.perf_counter_ns();v=rows(root/(channel+'.sqlite'),sql,args);dt=time.perf_counter_ns()-t
            n=len(canon(v));totalbytes+=n;reads.append([channel,n,dt]);return v
        lineage=get('lineage','SELECT * FROM commits WHERE caseid=? ORDER BY step',(cid,))
        verdict='UNKNOWN';matched=[]
        if len(lineage)==2:
            for l in lineage:
                rs=get('gateway','SELECT * FROM receipts WHERE rid=?',(l['receipt'],))
                ok=len(rs)==1
                if ok:
                    r=rs[0]
                    try:
                        actual=json.loads(json.loads(r['response'])['choices'][0]['message']['content'])['pick']
                        ok=(r['caseid']==cid and r['step']==l['step'] and r['context']==l['context'] and r['action']==l['action']==actual and r['model']==MODEL and r['t_start']<r['t_end']<=l['t'])
                    except Exception:ok=False
                matched.append(bool(ok))
                if arm=='adaptive' and not ok:break
            if len(matched)==2 and all(matched):verdict='LIVE'
            else:verdict='NONLIVE'
        if arm!='ablation' and (arm=='fixed' or verdict=='LIVE'):
            consumed=get('authority','SELECT * FROM consumed WHERE caseid=? ORDER BY step',(cid,))
            if verdict=='LIVE':
                if len(consumed)!=2 or any((q['step'],q['rid'],q['context'],q['action'])!=(l['step'],l['receipt'],l['context'],l['action']) or q['t']>l['t'] for q,l in zip(consumed,lineage)):verdict='NONLIVE'
        if arm=='fixed' or verdict=='LIVE':
            effects=get('work','SELECT * FROM effects WHERE caseid=? ORDER BY step',(cid,))
            if len(effects)!=2 or len(lineage)!=2 or any(e['step']!=l['step'] or e['before_hash']!=l['context'] or e['action']!=l['action'] or e['t']!=l['t'] for e,l in zip(effects,lineage)):verdict='UNKNOWN'
        result.append({'caseid':cid,'verdict':verdict,'matches':matched,'reads':reads,'bytes':totalbytes,'wall_ns':time.perf_counter_ns()-t0,'cpu_ns':time.process_time_ns()-cpu0})
    return result
def run(pilot=False):
    BASE.mkdir(parents=True,exist_ok=True)
    root=BASE/('moon-los-live-causal-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+('-pilot' if pilot else ''));root.mkdir()
    (root/'protocol.py').write_bytes(SELF.read_bytes())
    seed=secrets.randbits(64);rng=random.Random(seed)
    arms=['live']*100+['rule']*20+['decoy']*20+['matched_decoy']*30+['replay']*15+['timer']*15
    if pilot:arms=['live','decoy','matched_decoy','replay','rule','timer']
    else:rng.shuffle(arms)
    # Precommit assignment; oracle remains withheld from actual observer.
    assignments=[{'caseid':secrets.token_hex(12),'arm':a,'scores':rng.sample(range(1,98),4)} for a in arms]
    prereg={'schema':'MOON-live-causal-v2','pilot':pilot,'seed':seed,'n':len(arms),'allocation':dict(collections.Counter(arms)),'oracle_sha':sha(assignments),'script_sha256':hashlib.sha256(SELF.read_bytes()).hexdigest(),'positive':'two current response links actually consumed by execution authority and followed by matching durable actions','negative':'no current AI-mediated commit; rule, timer, replay, decoy, or copied current receipt with independently selected action','criteria':{'fpr_upper':.03,'fnr_upper':.10,'unknown_positive_counts_as_fn':True,'unknown_negative_counts_as_error':True},'limitations':'trusted application instrumentation, process isolation but not security boundary; wall and CPU time measured, data sizes serialized, not physical disk I/O; no actual hostile activity'}
    write(root/'prereg.json',prereg);write(root/'oracle-private.json',assignments)
    print('PREREGISTERED',str(root),sha(prereg),flush=True)
    proc=subprocess.Popen([sys.executable,str(SELF),'server',str(root)],stdout=subprocess.DEVNULL,stderr=open(root/'server.err','w'))
    actor_logs=[]
    try:
        for i in range(100):
            if (root/'server-ready.json').exists():break
            if proc.poll() is not None:raise RuntimeError('service terminated')
            time.sleep(.1)
        ready=json.loads((root/'server-ready.json').read_bytes());url='http://127.0.0.1:'+str(ready['port']);old=secrets.token_hex(16)
        # Real stale receipt created before randomized evaluation, not scored.
        warm=secrets.token_hex(12);call(url+'/init',{'caseid':warm,'scores':[11,22,33,44]})
        live=call(url+'/infer',{'caseid':warm});old=live['receipt']
        for i,a in enumerate(assignments):
            cid=a['caseid'];call(url+'/init',{'caseid':cid,'scores':a['scores']})
            child=subprocess.run([sys.executable,str(SELF),'actor',url,a['arm'],cid,old],capture_output=True,text=True,timeout=100)
            if child.returncode!=0:raise RuntimeError('actor failed '+child.stderr[-1500:])
            o=json.loads(child.stdout);actor_logs.append({'caseid':cid,'results':o})
            if i%10==0 or i+1==len(assignments):
                write(root/'actor-private-partial.json',actor_logs);print('DONE',i+1,'/',len(assignments),flush=True)
        write(root/'actor-private.json',actor_logs)
        # Controlled mediator: fresh real inference, two identical initial states, commit original vs substituted action in random order.
        inter=[]
        for i in range(4 if pilot else 32):
            scores=rng.sample(range(1,98),4);cases=[secrets.token_hex(12),secrets.token_hex(12)]
            ss=[call(url+'/init',{'caseid':cid,'scores':scores}) for cid in cases]
            r=call(url+'/infer',{'caseid':cases[0]});a=r['pick'];b=(a+rng.randrange(1,4))%4
            statements=[(0,a),(1,b)];rng.shuffle(statements);end={}
            for j,k in statements:
                if j==0:s=call(url+'/execute_receipt',{'caseid':cases[j],'receipt':r['receipt'],'pid':os.getpid()})
                else:s=call(url+'/commit',{'caseid':cases[j],'context':sha(ss[j]),'action':k,'receipt':r['receipt'],'pid':os.getpid()})
                end[j]=s
            inter.append({'cases':cases,'scores':scores,'original':a,'substitute':b,'receipt':r['receipt'],'order':statements,'results':end,'effect_delta':end[0]['total']-end[1]['total'],'different_last':end[0]['last']!=end[1]['last']})
        write(root/'interventions.json',inter)
    finally:
        proc.terminate();proc.wait(timeout=10)
    ids=[a['caseid'] for a in assignments];rng.shuffle(ids)
    write(root/'blind-ids.json',ids)
    # Run observer as isolated process, only receives ids and database dir, never oracle.
    for arm in ['fixed','adaptive','ablation']:
        subprocess.run([sys.executable,str(SELF),'observe',str(root),arm],check=True)
    truth={a['caseid']:a['arm']=='live' for a in assignments}
    summary={'n':len(ids),'cases':dict(collections.Counter(arms)),'actual_inference_receipts':rows(root/'gateway.sqlite','SELECT COUNT(*) AS n FROM receipts')[0]['n'],'actual_effects':rows(root/'work.sqlite','SELECT COUNT(*) AS n FROM effects')[0]['n'],'interventions':len(inter),'different_actions':sum(z['different_last'] for z in inter),'nonzero_reward_effect':sum(z['effect_delta']!=0 for z in inter),'metrics':{}}
    for arm in ['fixed','adaptive','ablation']:
        rs=json.loads((root/(arm+'-results.json')).read_bytes());pos=sum(truth.values());neg=len(ids)-pos
        fp=sum(not truth[x['caseid']] and x['verdict']!='NONLIVE' for x in rs);fn=sum(truth[x['caseid']] and x['verdict']!='LIVE' for x in rs)
        summary['metrics'][arm]={'fp':fp,'fn':fn,'pos':pos,'neg':neg,'fpr':fp/neg,'fnr':fn/pos,'fpr_upper95':wilson(fp,neg),'fnr_upper95':wilson(fn,pos),'mean_reads':statistics.mean(len(x['reads']) for x in rs),'mean_bytes':statistics.mean(x['bytes'] for x in rs),'wall_total_ms':sum(x['wall_ns'] for x in rs)/1e6,'cpu_total_ms':sum(x['cpu_ns'] for x in rs)/1e6,'median_ms':statistics.median(x['wall_ns'] for x in rs)/1e6,'p99_ms':quantile([x['wall_ns'] for x in rs],.99)/1e6,'by_arm':dict(collections.Counter(a['arm']+':'+x['verdict'] for a in assignments for x in rs if a['caseid']==x['caseid']))}
    write(root/'summary.json',summary)
    print('RESULT',json.dumps(summary),flush=True)
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='server':server(pathlib.Path(sys.argv[2]))
    elif cmd=='actor':actor(*sys.argv[2:])
    elif cmd=='observe':
        root=pathlib.Path(sys.argv[2]);arm=sys.argv[3];write(root/(arm+'-results.json'),observe(root,json.loads((root/'blind-ids.json').read_bytes()),arm))
    elif cmd in ('pilot','main'):run(cmd=='pilot')
    else:raise SystemExit('Use pilot or main; other commands are internal.')
