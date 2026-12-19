import sqlite3,tempfile,pathlib,subprocess,sys,json,time,os
from contextlib import closing
worker="""import sqlite3,sys,os,pathlib,time
db,p,mode,g=sys.argv[1:]; g=int(g)
c=sqlite3.connect(db)
c.execute('begin')
c.execute('insert into receipt values(?,?,?)',(g,time.monotonic_ns(),'selected'))
if mode=='before': os._exit(7)
pathlib.Path(p).write_bytes(b'R22 temporal marker')
if mode=='after': os._exit(8)
c.execute('insert into receipt values(?,?,?)',(g,time.monotonic_ns(),'effect'))
c.commit(); c.close()
"""
modes=['normal','before','after','replay','reverse','partial']
counts={m:[0,0] for m in modes}
with tempfile.TemporaryDirectory(prefix='r22-time-') as d:
 for i in range(60):
  mode=modes[i%6]; p=pathlib.Path(d)/str(i); db=str(p)+'.db'
  with closing(sqlite3.connect(db)) as c:
   c.execute('create table receipt(g integer,t integer,kind text)'); c.commit()
  rc=subprocess.run([sys.executable,'-c',worker,db,str(p),mode,str(i)]).returncode
  with closing(sqlite3.connect(db)) as c:
   if mode=='replay': c.execute('update receipt set g=g-1')
   if mode=='reverse': c.execute('update receipt set t=-t')
   if mode=='partial': c.execute("delete from receipt where kind='effect'")
   c.commit()
   rows=c.execute('select g,t,kind from receipt order by rowid').fetchall()
  effect=p.exists()
  valid=(len(rows)==2 and all(r[0]==i for r in rows) and [r[2] for r in rows]==['selected','effect'] and rows[0][1]<rows[1][1] and effect)
  verdict='BOUND' if valid else 'HOLD'
  expected='BOUND' if mode=='normal' else 'HOLD'
  counts[mode][0]+=verdict==expected and (effect==(mode!='before')) and (rc==({'before':7,'after':8}.get(mode,0))); counts[mode][1]+=1
print(json.dumps(counts))
