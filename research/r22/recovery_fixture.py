import tempfile,pathlib,sqlite3,subprocess,sys,json,time,hashlib,statistics
from contextlib import closing
worker="""import sqlite3,sys,pathlib,hashlib
db,p,mode,g=sys.argv[1:]
b=b'R22 recovery marker'; pathlib.Path(p).write_bytes(b)
if mode!='lost':
 c=sqlite3.connect(db); c.execute('insert into receipts values(?,?,?)',(g,hashlib.sha256(b).hexdigest(),'committed')); c.commit(); c.close()
"""
modes=['available','lost','stale','changed','conflict']; counts={m:[0,0] for m in modes}; timings=[]; reads=0
with tempfile.TemporaryDirectory(prefix='r22-recover-') as d:
 for i in range(100):
  mode=modes[i%5]; p=pathlib.Path(d)/str(i); db=str(p)+'.db'
  with closing(sqlite3.connect(db)) as c:c.execute('create table receipts(g text,digest text,status text)');c.commit()
  subprocess.run([sys.executable,'-c',worker,db,str(p),mode,str(i)],check=True)
  with closing(sqlite3.connect(db)) as c:
   if mode=='stale':c.execute('update receipts set g=?',(str(i-1),))
   if mode=='conflict':c.execute('insert into receipts values(?,?,?)',(str(i),'0'*64,'committed'))
   c.commit()
  if mode=='changed':p.write_bytes(b'changed')
  t=time.perf_counter_ns(); cpu=time.process_time_ns()
  with closing(sqlite3.connect(pathlib.Path(db).as_uri()+'?mode=ro',uri=True)) as c:rows=c.execute('select g,digest,status from receipts').fetchall()
  actual=hashlib.sha256(p.read_bytes()).hexdigest(); reads+=2
  verdict='RECOVERED' if len(rows)==1 and rows[0]==(str(i),actual,'committed') else 'HOLD'
  timings.append(((time.perf_counter_ns()-t)/1e6,(time.process_time_ns()-cpu)/1e6))
  counts[mode][0]+=verdict==('RECOVERED' if mode=='available' else 'HOLD');counts[mode][1]+=1
print(json.dumps(dict(results=counts,logical_reads=reads,wall_total_ms=sum(x[0] for x in timings),cpu_total_ms=sum(x[1] for x in timings),median_ms=statistics.median(x[0] for x in timings),p99_ms=sorted(x[0] for x in timings)[98])))
