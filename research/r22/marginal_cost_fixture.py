import tempfile,pathlib,sqlite3,time,hashlib,random,json,statistics
from contextlib import closing
rng=random.Random(221015)
metrics={}
def measure(name,fn):
 t=time.perf_counter_ns(); c=time.process_time_ns(); result=fn(); dt=time.perf_counter_ns()-t; dc=time.process_time_ns()-c
 metrics.setdefault(name,[]).append((dt,dc));return result
with tempfile.TemporaryDirectory(prefix='r22-marginal-') as d:
 root=pathlib.Path(d); db=root/'receipts.db'
 with closing(sqlite3.connect(db)) as c:
  c.execute('create table receipts(g integer primary key,digest text)')
  for i in range(300):
   p=root/str(i); b=rng.randbytes([64,4096,65536][i%3]);p.write_bytes(b)
   if i%5!=0:c.execute('insert into receipts values(?,?)',(i,hashlib.sha256(b).hexdigest()))
  c.commit()
 order=list(range(300));rng.shuffle(order); recovered=0
 for i in order:
  p=root/str(i)
  def query():
   with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as c:return c.execute('select digest from receipts where g=?',(i,)).fetchone()
  row=measure('sqlite_hit' if i%5 else 'sqlite_miss',query)
  raw=measure('file_read_'+str(p.stat().st_size),p.read_bytes)
  digest=measure('sha256_'+str(len(raw)),lambda:hashlib.sha256(raw).hexdigest())
  recovered+=row is not None and row[0]==digest
 def summarize(v):
  a=sorted(x[0]/1e6 for x in v);return dict(n=len(a),median_ms=statistics.median(a),p99_ms=a[min(len(a)-1,int(.99*len(a)))],wall_total_ms=sum(a),cpu_total_ms=sum(x[1] for x in v)/1e6)
 print(json.dumps(dict(recovered=recovered,episodes=300,metrics={k:summarize(v) for k,v in metrics.items()})))
