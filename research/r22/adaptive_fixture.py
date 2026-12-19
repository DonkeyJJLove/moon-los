import tempfile,pathlib,json,time,random,hashlib,statistics
# Synthetic evidence channels; actual file reads on Windows.
rng=random.Random(22009)
def verdict(a,b,c):
 return 'HOLD' if not a or not b or c not in ('model','rule') else ('LIVE' if c=='model' else 'NONLIVE')
with tempfile.TemporaryDirectory(prefix='r22-adaptive-') as d:
 root=pathlib.Path(d); labels=[]
 for i in range(600):
  a=rng.random()>.25; b=rng.random()>.25; c=rng.choice(['model','rule','missing'])
  labels.append(verdict(a,b,c))
  for j,v in enumerate([a,b,c]): (root/f'{i}-{j}').write_text(json.dumps(v))
 def run(adaptive):
  reads=0; size=0; results=[]; start=time.perf_counter_ns(); cpu=time.process_time_ns()
  def read(i,j):
   nonlocal reads,size
   raw=(root/f'{i}-{j}').read_bytes(); reads+=1; size+=len(raw); return json.loads(raw)
  for i in range(600):
   a=read(i,0)
   if adaptive and not a: results.append('HOLD'); continue
   b=read(i,1)
   if adaptive and not b: results.append('HOLD'); continue
   c=read(i,2); results.append(verdict(a,b,c))
  return dict(reads=reads,bytes=size,wall_ms=(time.perf_counter_ns()-start)/1e6,cpu_ms=(time.process_time_ns()-cpu)/1e6,errors=sum(x!=y for x,y in zip(results,labels)))
 pairs=[]
 for i in range(8):
  order=[False,True] if i%2==0 else [True,False]
  r={str(a):run(a) for a in order}; pairs.append(r)
 print(json.dumps({'episodes':600,'pairs':8,'fixed':{k:statistics.median(p['False'][k] for p in pairs) for k in pairs[0]['False']},'adaptive':{k:statistics.median(p['True'][k] for p in pairs) for k in pairs[0]['True']},'total_errors':sum(p[a]['errors'] for p in pairs for a in p),'faster_pairs':sum(p['True']['wall_ms']<p['False']['wall_ms'] for p in pairs)}))
