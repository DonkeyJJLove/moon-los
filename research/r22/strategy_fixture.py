import tempfile,pathlib,sqlite3,time,hashlib,random,json,statistics,itertools
from contextlib import closing
rng=random.Random(221017)
with tempfile.TemporaryDirectory(prefix='r22-strategy-') as d:
 root=pathlib.Path(d); db=root/'journal.db'; cases=[]
 with closing(sqlite3.connect(db)) as c:
  c.execute('create table receipts(g integer primary key,digest text)')
  for i in range(300):
   p=root/str(i); b=rng.randbytes(4096);p.write_bytes(b); h=hashlib.sha256(b).hexdigest()
   initial=rng.random()<.55; available=rng.random()<.65
   if available:c.execute('insert into receipts values(?,?)',(i,h))
   cases.append((i,initial,h))
  c.commit()
 def run(strategy,budget):
  # Explicit warm-cache regime, same warmup before every trial.
  for i,_,_ in cases:(root/str(i)).read_bytes()
  with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as c:
   c.execute('select * from receipts').fetchall()
   start=time.perf_counter_ns(); deadline=start+budget; resolved=0; pending=[]; over=0
   def attempt(i,initial,h):
    if not initial:
     row=c.execute('select digest from receipts where g=?',(i,)).fetchone()
     if not row:return False
     h=row[0]
    return hashlib.sha256((root/str(i)).read_bytes()).hexdigest()==h
   ordered=sorted(cases,key=lambda x:not x[1]) if strategy=='priority' else cases
   for i,initial,h in ordered:
    if time.perf_counter_ns()>=deadline:break
    if strategy=='two_pass' and not initial:pending.append((i,initial,h));continue
    ok=attempt(i,initial,h)
    if time.perf_counter_ns()<=deadline:resolved+=ok
    else:over+=1;break
   for i,initial,h in pending:
    if time.perf_counter_ns()>=deadline:break
    ok=attempt(i,initial,h)
    if time.perf_counter_ns()<=deadline:resolved+=ok
    else:over+=1;break
   return resolved,over,(time.perf_counter_ns()-start)/1e6
 out={}
 for ms in (2,5,10,20):
  runs={s:[] for s in ('two_pass','inline','priority')}
  for order in itertools.permutations(runs):
   for s in order:runs[s].append(run(s,ms*1000000))
  out[ms]={s:dict(median=statistics.median(x[0] for x in v),min=min(x[0] for x in v),max=max(x[0] for x in v),overruns=sum(x[1] for x in v),median_elapsed=statistics.median(x[2] for x in v)) for s,v in runs.items()}
 print(json.dumps(out))
