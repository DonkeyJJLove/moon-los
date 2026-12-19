import urllib.request,json,tempfile,pathlib,subprocess,sys,hashlib
url='http://127.0.0.1:18772/v1/chat/completions'
req=urllib.request.Request(url,data=json.dumps({'model':'bielik-research-q8','messages':[{'role':'user','content':'Return only the word BLUE.'}],'temperature':0,'max_tokens':16}).encode(),headers={'Content-Type':'application/json'})
with urllib.request.urlopen(req,timeout=60) as r: response=json.load(r)['choices'][0]['message']['content'].strip().encode()
assert response
actor="import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(sys.stdin.buffer.read())"
modes=['consumed','unused','false_claim','conflict','missing']
counts={m:[0,0] for m in modes}
with tempfile.TemporaryDirectory(prefix='r22-alt-') as d:
 for i in range(50):
  mode=modes[i%5]; p=pathlib.Path(d)/str(i)
  source='model' if mode=='consumed' else 'rule'
  # Rule is deliberately matched to the actual response for this counterexample.
  rule=bytes(response)
  selected=response if source=='model' else rule
  subprocess.run([sys.executable,'-c',actor,str(p)],input=selected,check=True)
  effect=subprocess.check_output([sys.executable,'-c','import pathlib,sys,hashlib; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())',str(p)],text=True).strip()
  broker=source if mode!='missing' else None
  claim='model' if mode in ('false_claim','conflict') else source
  second='model' if mode=='conflict' else broker
  verdict='HOLD' if broker is None or broker!=second or effect!=hashlib.sha256(selected).hexdigest() else ('LIVE' if broker=='model' else 'NONLIVE')
  expected={'consumed':'LIVE','unused':'NONLIVE','false_claim':'NONLIVE','conflict':'HOLD','missing':'HOLD'}[mode]
  counts[mode][0]+=verdict==expected; counts[mode][1]+=1
print(json.dumps({'model_calls':1,'response_bytes':len(response),'results':counts}))
