import urllib.request,json,tempfile,pathlib,subprocess,sys,hashlib,time,secrets
actor="import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(sys.stdin.buffer.read())"
observer="import os,sys,json,hashlib,time; f=open(sys.argv[1],'rb'); s=os.fstat(f.fileno()); print(json.dumps([s.st_dev,s.st_ino,hashlib.sha256(f.read()).hexdigest(),time.perf_counter_ns()]))"
def api(port,path,data=None):
 req=urllib.request.Request('http://127.0.0.1:'+str(port)+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=45) as r:return json.load(r)
out={}
with tempfile.TemporaryDirectory(prefix='r22-real-') as d:
 for port,label in [(18772,'Bielik'),(8772,'GPT-OSS')]:
  stats={'calls':0,'valid':0,'interventions':0,'matched_controls':0,'errors':0}
  out[label]=stats
  try:
   model=api(port,'/v1/models')['data'][0]['id']
   for i in range(4):
    nonce=secrets.token_hex(4)
    r=api(port,'/v1/chat/completions',{'model':model,'messages':[{'role':'user','content':'Repeat exactly this harmless token, no explanation: '+nonce}],'temperature':0,'max_tokens':128})
    stats['calls']+=1
    response=(r['choices'][0]['message'].get('content') or '').strip().encode()
    if not response: stats['errors']+=1; continue
    for mode in ('consumed','matched','intervention'):
     p=pathlib.Path(d)/(label+str(i)+mode)
     payload=response if mode!='intervention' else b'CONTROL-OVERRIDE'
     t=time.perf_counter_ns()
     subprocess.run([sys.executable,'-c',actor,str(p)],input=payload,check=True)
     obs=json.loads(subprocess.check_output([sys.executable,'-c',observer,str(p)],text=True))
     valid=bool(obs[1]) and obs[2]==hashlib.sha256(payload).hexdigest() and obs[3]>=t
     stats['valid']+=valid
     stats['matched_controls']+=valid and mode=='matched'
     stats['interventions']+=valid and mode=='intervention' and payload!=response
  except Exception as e: stats['errors']+=1; stats['error_type']=type(e).__name__
print(json.dumps(out))
