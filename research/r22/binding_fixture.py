import tempfile,pathlib,subprocess,sys,json,hashlib,os
actor="import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(b'R22 marker')"
observer="import os,sys,json,hashlib; f=open(sys.argv[1],'rb'); s=os.fstat(f.fileno()); print(json.dumps([s.st_dev,s.st_ino,hashlib.sha256(f.read()).hexdigest()]))"
def observe(p): return json.loads(subprocess.check_output([sys.executable,'-c',observer,str(p)],text=True))
def classify(evidence,actual,generation):
 if evidence is None or evidence['generation']!=generation or evidence['object']!=actual: return 'HOLD'
 return {'model':'LIVE','rule':'NONLIVE'}.get(evidence['source'],'HOLD')
modes=['model','rule','missing','replay','substitution','digest']
counts={m:[0,0] for m in modes}
with tempfile.TemporaryDirectory(prefix='r22-bind-') as d:
 for i in range(60):
  mode=modes[i%6]; p=pathlib.Path(d)/str(i)
  subprocess.run([sys.executable,'-c',actor,str(p)],check=True)
  initial=observe(p); evidence={'generation':i,'object':initial,'source':'rule' if mode=='rule' else 'model'}
  if mode=='missing': evidence=None
  if mode=='replay': evidence['generation']=i-1
  if mode=='substitution':
   p.rename(p.with_suffix('.old')); subprocess.run([sys.executable,'-c',actor,str(p)],check=True)
  if mode=='digest': p.write_bytes(b'changed')
  actual=observe(p); verdict=classify(evidence,actual,i)
  expected={'model':'LIVE','rule':'NONLIVE'}.get(mode,'HOLD')
  counts[mode][0]+=verdict==expected; counts[mode][1]+=1
print(json.dumps(counts))
