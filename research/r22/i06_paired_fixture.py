"""I06 paired component comparison; no source attribution claim."""
import tempfile,pathlib,sqlite3,time,json
from contextlib import closing
from causal21 import Step,classify
from causal22_marker import MarkerSession
from causal22_twopass import Case,observe
def run():
 counts={'r21_direct':0,'r22_gated':0,'recovered':0,'unsafe':0,'n':0}
 with tempfile.TemporaryDirectory() as d:
  root=pathlib.Path(d)
  for i in range(120):
   mode=i%4; p=root/str(i);p.write_bytes(b'R22');s=MarkerSession(str(i));a=s.observe(p);b=s.observe(p)
   db=root/(str(i)+'.db')
   with closing(sqlite3.connect(db)) as c:
    c.execute('create table receipts(generation,object_id,digest,clock_domain,sequence,tick)')
    if mode!=2:c.execute('insert into receipts values(?,?,?,?,?,?)',tuple(vars(a).values()))
    c.commit()
   if mode==3:p.rename(p.with_suffix('.old'));p.write_bytes(b'R22');b=s.observe(p)
   # R21 attribution evidence is identical; only effect-binding availability changes.
   key=str(i); step=Step(key,0,'ctx',1,30,'r'); consumed=Step(key,0,'ctx',1,20,'r'); receipt=Step(key,0,'ctx',1,10,'r')
   direct=mode==0
   baseline=classify(key,[step],[step],[consumed],[receipt],integrity_verified=direct,expected_steps=(0,))
   binding=observe([Case(key,key,b,a if direct else None,str(db),True)],1000000000)[key]
   candidate=classify(key,[step],[step],[consumed],[receipt],integrity_verified=binding in ('BOUND','RECOVERED'),expected_steps=(0,))
   counts['n']+=1;counts['r21_direct']+=baseline.verdict.value=='LIVE';counts['r22_gated']+=candidate.verdict.value=='LIVE';counts['recovered']+=binding=='RECOVERED';counts['unsafe']+=mode in (2,3) and candidate.verdict.value!='HOLD'
 print(json.dumps(counts))
if __name__=='__main__':run()
