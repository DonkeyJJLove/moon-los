import sqlite3,tempfile,pathlib,subprocess,sys,json,time,hashlib
from contextlib import closing
worker="""import sqlite3,sys,os,pathlib,time,hashlib
db,p,mode,g=sys.argv[1:]; g=int(g)
c=sqlite3.connect(db); c.execute('begin')
def stamp(seq,kind,identity,digest):
 c.execute('insert into receipt values(?,?,?,?,?,?,?)',(g,seq,time.perf_counter_ns(),time.monotonic_ns(),kind,identity,digest))
stamp(1,'selected','','')
if mode=='before': os._exit(7)
with open(p,'wb') as f: f.write(b'R22 temporal marker')
if mode=='after': os._exit(8)
with open(p,'rb') as f:
 s=os.fstat(f.fileno()); stamp(2,'effect',str((s.st_dev,s.st_ino)),hashlib.sha256(f.read()).hexdigest())
c.commit(); c.close()
"""
modes=['normal','before','after','replay','reverse','partial','sequence','substitution','equal']
counts={m:[0,0] for m in modes}; coarse_equal=0; deltas=[]
with tempfile.TemporaryDirectory(prefix='r22-time-b-') as d:
 for i in range(90):
  mode=modes[i%len(modes)]; p=pathlib.Path(d)/str(i); db=str(p)+'.db'
  with closing(sqlite3.connect(db)) as c:
   c.execute('create table receipt(g integer,seq integer,t integer,coarse integer,kind text,identity text,digest text)'); c.commit()
  rc=subprocess.run([sys.executable,'-c',worker,db,str(p),mode,str(i)]).returncode
  with closing(sqlite3.connect(db)) as c:
   if mode=='replay': c.execute('update receipt set g=g-1')
   if mode=='reverse': c.execute('update receipt set t=-t')
   if mode=='partial': c.execute("delete from receipt where kind='effect'")
   if mode=='sequence': c.execute('update receipt set seq=3-seq')
   if mode=='equal': c.execute('update receipt set t=(select min(t) from receipt)')
   c.commit(); rows=c.execute('select * from receipt order by rowid').fetchall()
  if mode=='substitution':
   p.rename(p.with_suffix('.old')); p.write_bytes(b'R22 temporal marker')
  actual=None
  if p.exists():
   with p.open('rb') as f:
    import os
    s=os.fstat(f.fileno()); actual=(str((s.st_dev,s.st_ino)),hashlib.sha256(f.read()).hexdigest())
  valid=(len(rows)==2 and all(r[0]==i for r in rows) and [r[1] for r in rows]==[1,2] and [r[4] for r in rows]==['selected','effect'] and rows[0][2]<=rows[1][2] and rows[1][5:7]==actual)
  expected=mode in ('normal','equal')
  counts[mode][0]+=valid==expected and rc==({'before':7,'after':8}.get(mode,0)); counts[mode][1]+=1
  if mode=='normal':
   coarse_equal+=rows[0][3]==rows[1][3]; deltas.append(rows[1][2]-rows[0][2])
print(json.dumps(dict(results=counts,coarse_equal=coarse_equal,qpc_delta_ns=deltas,clock=str(time.get_clock_info('perf_counter')))))
