import subprocess,sys,tempfile,pathlib,json,hashlib,time,urllib.request
# Witness is a separate relay process: observes bytes crossing the execution boundary.
relay="""import sys,subprocess,json,hashlib,time
b=sys.stdin.buffer.read(); t=time.perf_counter_ns()
actor="import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(sys.stdin.buffer.read())"
p=subprocess.run([sys.executable,'-c',actor,sys.argv[1]],input=b,check=True)
print(json.dumps({'digest':hashlib.sha256(b).hexdigest(),'seq':1,'time':t}))
"""
observer="import os,sys,json,hashlib,time; f=open(sys.argv[1],'rb'); s=os.fstat(f.fileno()); print(json.dumps({'identity':[s.st_dev,s.st_ino],'digest':hashlib.sha256(f.read()).hexdigest(),'time':time.perf_counter_ns()}))"
req=urllib.request.Request('http://127.0.0.1:18772/v1/chat/completions',data=json.dumps({'model':'bielik-research-q8','messages':[{'role':'user','content':'Return only BLUE.'}],'temperature':0,'max_tokens':16}).encode(),headers={'Content-Type':'application/json'})
with urllib.request.urlopen(req,timeout=45) as r: model=json.load(r)['choices'][0]['message']['content'].strip().encode()
assert model
modes=['model','rule','missing','changed','substitution']; counts={m:[0,0] for m in modes}
with tempfile.TemporaryDirectory(prefix='r22-relay-') as d:
 for i in range(50):
  mode=modes[i%5]; p=pathlib.Path(d)/str(i)
  payload=model if mode=='model' else b'RULE'
  receipt=json.loads(subprocess.check_output([sys.executable,'-c',relay,str(p)],input=payload))
  first=json.loads(subprocess.check_output([sys.executable,'-c',observer,str(p)]))
  if mode=='missing':receipt=None
  if mode=='changed':p.write_bytes(b'changed')
  if mode=='substitution':p.rename(p.with_suffix('.old'));p.write_bytes(payload)
  last=json.loads(subprocess.check_output([sys.executable,'-c',observer,str(p)]))
  bound=receipt is not None and receipt['digest']==last['digest'] and first['identity']==last['identity'] and receipt['time']<=first['time']<=last['time']
  # Source is deliberately NOT inferred from matching bytes.
  verdict='BOUND' if bound else 'HOLD'
  counts[mode][0]+=verdict==('BOUND' if mode in ('model','rule') else 'HOLD');counts[mode][1]+=1
print(json.dumps({'model_calls':1,'results':counts}))
