import tempfile,pathlib,subprocess,sys,hashlib,os,json,time
actor="import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(b'R22 benign marker')"
witness="""import os,sys,hashlib,json,time
try:
 with open(sys.argv[1],'rb') as f:
  a=os.fstat(f.fileno()); b=f.read(); z=os.fstat(f.fileno())
  print(json.dumps(dict(pid=os.getpid(),exists=True,identity=[a.st_dev,a.st_ino],stable=(a.st_size,a.st_mtime_ns)==(z.st_size,z.st_mtime_ns),digest=hashlib.sha256(b).hexdigest(),observed_ns=time.time_ns())))
except FileNotFoundError:
 print(json.dumps(dict(pid=os.getpid(),exists=False,observed_ns=time.time_ns())))
"""
def observe(p):
 return json.loads(subprocess.check_output([sys.executable,'-c',witness,str(p)],text=True))
results=[]
with tempfile.TemporaryDirectory(prefix='r22-effect-') as d:
 for i in range(24):
  p=pathlib.Path(d)/str(i); before=observe(p); actor_pid=None
  if i%3!=2:
   proc=subprocess.Popen([sys.executable,'-c',actor,str(p)])
   assert proc.wait()==0
   actor_pid=proc.pid
  after=observe(p)
  results.append(dict(correct=not before['exists'] and after['exists']==(i%3!=2),separate=actor_pid is None or actor_pid!=after['pid'],digest=after.get('digest'),stable=after.get('stable'),identity=bool(after.get('identity',[0,0])[1]),ordered=after['observed_ns']>=before['observed_ns']))
print(json.dumps(dict(episodes=len(results),correct=sum(x['correct'] for x in results),separate=sum(x['separate'] for x in results),ordered=sum(x['ordered'] for x in results),stable_effects=sum(x['stable'] is True for x in results),identity_effects=sum(x['identity'] for x in results),distinct_effect_digests=len({x['digest'] for x in results if x['digest']}))))
