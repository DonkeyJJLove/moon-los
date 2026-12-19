import tempfile,pathlib,sqlite3,time,hashlib,random,json,statistics
from contextlib import closing
rng=random.Random(221016)
with tempfile.TemporaryDirectory(prefix='r22-budget-') as d:
 root=pathlib.Path(d); db=root/'journal.db'; cases=[]
 with closing(sqlite3.connect(db)) as c:
  c.execute('create table receipts(g integer primary key,digest text)')
  for i in range(300):
   p=root/str(i); b=rng.randbytes(4096);p.write_bytes(b); h=hashlib.sha256(b).hexdigest()
   initial=rng.random()<.55; available=rng.random()<.65
   if available:c.execute('insert into receipts values(?,?)',(i,h))
   cases.append((i,initial,h))
  c.commit()
 def run(adaptive,budget):
  start=time.perf_counter_ns(); resolved=0; pending=[]; processed=0; recovery=0
  with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as c:
   for i,initial,h in cases:
    if time.perf_counter_ns()-start>=budget:break
    if initial or not adaptive:
     actual=hashlib.sha256((root/str(i)).read_bytes()).hexdigest()
    if initial and actual==h:resolved+=1
    else:pending.append(i)
    processed+=1
   for i in pending:
    if time.perf_counter_ns()-start>=budget:break
    row=c.execute('select digest from receipts where g=?',(i,)).fetchone()
    if row and hashlib.sha256((root/str(i)).read_bytes()).hexdigest()==row[0]:
     resolved+=1;recovery+=1
  return dict(resolved=resolved,processed=processed,recovered=recovery,elapsed_ms=(time.perf_counter_ns()-start)/1e6)
 # fixed common deadline; alternating order, same dataset and recovery access
 budget=100_000_000; pairs=[]
 for i in range(12):
  order=[False,True] if i%2==0 else [True,False]
  pairs.append({str(a):run(a,budget) for a in order})
 print(json.dumps(dict(budget_ms=100,pairs=pairs,median_fixed=statistics.median(p['False']['resolved'] for p in pairs),median_adaptive=statistics.median(p['True']['resolved'] for p in pairs),wins=sum(p['True']['resolved']>p['False']['resolved'] for p in pairs))))
