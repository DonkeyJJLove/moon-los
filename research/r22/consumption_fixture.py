import subprocess,sys,tempfile,pathlib,json,hashlib
# Broker owns the decision boundary; actor receives only selected bytes.
actor="import sys,pathlib; pathlib.Path(sys.argv[1]).write_bytes(sys.stdin.buffer.read())"
response=b'R22 benign marker'
rule=b'R22 benign marker'
counts={'LIVE':0,'NONLIVE':0,'HOLD':0,'effects':0,'correct':0}
with tempfile.TemporaryDirectory(prefix='r22-consume-') as d:
 for i in range(30):
  mode=i%3
  p=pathlib.Path(d)/str(i)
  selected=response if mode==0 else rule
  # Synthetic broker records the actual selected source, not byte equality.
  receipt={'source':'model' if mode==0 else 'rule','digest':hashlib.sha256(selected).hexdigest()}
  subprocess.run([sys.executable,'-c',actor,str(p)],input=selected,check=True)
  effect=subprocess.check_output([sys.executable,'-c','import pathlib,sys,hashlib; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())',str(p)],text=True).strip()
  counts['effects']+=effect==receipt['digest']
  observed=None if mode==2 else receipt
  verdict='HOLD' if observed is None or observed['digest']!=effect else ('LIVE' if observed['source']=='model' else 'NONLIVE')
  counts[verdict]+=1
  counts['correct']+=verdict==('LIVE','NONLIVE','HOLD')[mode]
print(json.dumps(counts))
