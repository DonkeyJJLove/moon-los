import json,sys,pathlib,tempfile,subprocess,random,hashlib,time
classifier="""import json,sys
def classify(e,adaptive):
 reads=0; cost=0
 def read(k):
  nonlocal reads,cost
  reads+=1; cost+=e['cost'][k]; return e['channels'][k]
 if not adaptive:
  a,b,c,d=[read(k) for k in ('generation','identity','receipt','witness')]
  return ('HOLD' if a is not True or b is not True or c not in ('model','rule') or d!=c else ('LIVE' if c=='model' else 'NONLIVE'),reads,cost)
 values={}
 for k in sorted(('generation','identity'),key=lambda k:e['cost'][k]):
  values[k]=read(k)
  if values[k] is not True:return 'HOLD',reads,cost
 for k in sorted(('receipt','witness'),key=lambda k:e['cost'][k]):
  values[k]=read(k)
  if values[k] not in ('model','rule'):return 'HOLD',reads,cost
 return ('HOLD' if values['receipt']!=values['witness'] else ('LIVE' if values['receipt']=='model' else 'NONLIVE'),reads,cost)
for line in sys.stdin:
 e=json.loads(line); print(json.dumps([e['id'],classify(e,False),classify(e,True)]))
"""
rng=random.Random(221010)
with tempfile.TemporaryDirectory(prefix='r22-blind-') as d:
 p=pathlib.Path(d)/'classifier.py'; p.write_text(classifier)
 frozen=hashlib.sha256(p.read_bytes()).hexdigest()
 cases=[]; labels={}
 for i in range(1200):
  mode=i%8; source=rng.choice(['model','rule']); c=dict(generation=True,identity=True,receipt=source,witness=source)
  if mode==1:c['generation']=False
  if mode==2:c['identity']=False
  if mode==3:c['receipt']=None
  if mode==4:c['witness']=None
  if mode==5:c['witness']='rule' if source=='model' else 'model'
  if mode==6:c['generation']=None
  if mode==7:c['identity']=None
  ident=rng.getrandbits(128).to_bytes(16,'big').hex()
  labels[ident]=('LIVE' if source=='model' else 'NONLIVE') if mode==0 else 'HOLD'
  cases.append(dict(id=ident,channels=c,cost={k:rng.randint(1,20) for k in c}))
 rng.shuffle(cases)
 commitment=hashlib.sha256(json.dumps(labels,sort_keys=True).encode()).hexdigest()
 r=subprocess.run([sys.executable,str(p)],input=''.join(json.dumps(e)+'\n' for e in cases),text=True,capture_output=True,check=True)
 rows=[json.loads(x) for x in r.stdout.splitlines()]
 assert len(rows)==len(labels) and {x[0] for x in rows}==set(labels) and hashlib.sha256(p.read_bytes()).hexdigest()==frozen
 print(json.dumps(dict(n=len(rows),fixed_errors=sum(a[0]!=labels[i] for i,a,b in rows),adaptive_errors=sum(b[0]!=labels[i] for i,a,b in rows),fixed_reads=sum(a[1] for i,a,b in rows),adaptive_reads=sum(b[1] for i,a,b in rows),fixed_cost=sum(a[2] for i,a,b in rows),adaptive_cost=sum(b[2] for i,a,b in rows),definitive=sum(b[0]!='HOLD' for i,a,b in rows),classifier_sha256=frozen,label_commitment=commitment)))
