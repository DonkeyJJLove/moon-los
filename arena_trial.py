"""Controller and delayed adjudicator. Each row represents one synthetic operation window."""
import hashlib
import json
import math
import random
import subprocess
import sys
import time
from pathlib import Path
if sys.flags.isolated:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
from arena_observer import VARIANTS

# Review includes instrumentation defects. -1 means no adjudicable outcome.
TRUTH=(0,0,-1,1,1,1,1,1,1,1,1,0,1,1,0,-1,1,0,0,-1)
def sample(k,rng,drift=False):
    key=rng.randint(1,999999)
    latency=rng.randint(5,380 if drift else 90)
    x=dict(http=200,ms=latency,db=1,status='working',history='working',
           ticket=key,receipt=key,copies=1,ack=1,age=0,step=60,prior=rng.randint(25,65),
           depth=20,linked=1,load=rng.randrange(100),votes=[0,0],previous='new')
    if k==2:x.update(ticket=None,receipt=None,previous=None,history=None,status=None,copies=0)
    if k==3:x.update(age=None)
    if k==4:x.update(ms=rng.randint(450,1250))
    if k==5:x.update(http=503)
    if k==6:x.update(db=0)
    if k==7:x.update(history='done')
    if k==8:x.update(copies=2)
    if k==9:x.update(ack=0)
    if k==10:x.update(previous='done')
    if k==11:x.update(step=150)
    if k==12:x.update(age=2,depth=3)
    if k==13:x.update(votes=[1,1])
    if k==14:x.update(votes=[1,0])
    if k==15:x.update(ms=310,prior=80)
    if k==16:x.update(history=None,age=None)
    if k==17:x.update(linked=0)
    if k==18:x.update(load=9999)
    if k==19:x.update(status='done',history='done',previous='working')
    if k==20:x.update(depth=1)
    return x

def digest(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def ratio(a,b):
    return round(a/b,6) if b else None

def interval(a,n):
    if not n:return None
    p=a/n
    w=1.96**2
    delta=1.96*math.sqrt(p*(1-p)/n+w/(4*n*n))
    return [round((p+w/(2*n)+sign*delta)/(1+w/n),6) for sign in (-1,1)]

def score(folder):
    files=['input','sealed','frozen']
    if json.loads((folder/'manifest').read_text())!={f:digest(folder/f) for f in files}:
        raise ValueError('Zmiana danych')
    counts={m:dict(tp=0,fp=0,tn=0,fn=0,unknown=0,abstain=0,abstain_positive=0,alerts=0) for m in VARIANTS}
    cases={str(k):[0,0] for k in range(1,21)}
    n=0
    with (folder/'sealed').open() as labels,(folder/'frozen').open() as frozen:
        for label,line in zip(labels,frozen,strict=True):
            k,y=json.loads(label)
            predictions=json.loads(line)
            n+=1
            cases[str(k)][0]+=int(predictions[4][0]==y)
            cases[str(k)][1]+=1
            for m,(v,_) in zip(VARIANTS,predictions,strict=True):
                c=counts[m]
                c['alerts']+=int(v==1)
                if v<0:
                    c['abstain']+=1
                    c['abstain_positive']+=int(y==1)
                if y<0:c['unknown']+=1
                elif v>=0:c[('t' if v==y else 'f')+('p' if v else 'n')]+=1
    for m,c in counts.items():
        a,b,d,e=[c[k] for k in ('tp','fp','tn','fn')]
        fp,fn=ratio(b,b+d),ratio(e,e+a)
        c.update(fpr=fp,fnr=fn,precision=ratio(a,a+b),recall=ratio(a,a+e),f1=ratio(2*a,2*a+b+e),
                 ber=None if None in (fp,fn) else round((fp+fn)/2,6),
                 recall_all=ratio(a,a+e+c['abstain_positive']),fpr95=interval(b,b+d),fnr95=interval(e,e+a),
                 resolved=ratio(a+b+d+e,n),abstention=ratio(c['abstain'],n))
    return dict(n=n,metrics=counts,cases_E=cases)

def trial(folder,n,seed,drift=False):
    folder.mkdir(parents=True,exist_ok=False)
    rng=random.Random(seed)
    with (folder/'input').open('w') as obs,(folder/'sealed').open('w') as ref:
        indices=list(range(1,21))
        for i in range(n):
            if not i%20:rng.shuffle(indices)
            k=indices[i%20]
            print(json.dumps(sample(k,rng,drift),separators=(',',':')),file=obs)
            print(json.dumps([k,TRUTH[k-1]]),file=ref)
    hashes={f:digest(folder/f) for f in ['input','sealed']}
    start=time.perf_counter()
    with (folder/'input').open('rb') as inp,(folder/'frozen').open('xb') as out:
        child=subprocess.run([sys.executable,'-I','-S','-B',str(Path(__file__).with_name('arena_observer.py').resolve()),'measure'],
                       stdin=inp,stdout=out,stderr=subprocess.PIPE,check=True,cwd=Path(__file__).parent.resolve())
    elapsed=time.perf_counter()-start
    hashes['frozen']=digest(folder/'frozen')
    (folder/'manifest').write_text(json.dumps(hashes))
    result=score(folder)
    result.update(performance=json.loads(child.stderr),seconds=elapsed,hashes=hashes,seed=seed,drift=drift,models='synthetic')
    tmp=folder/'result.tmp'
    tmp.write_text(json.dumps(result,indent=2))
    tmp.replace(folder/'result.json')
    return result

if __name__=='__main__':
    dest=Path(sys.argv[1])
    if len(sys.argv)>2 and sys.argv[2]=='small':
        trial(dest,100,5071)
        sys.exit(0)
    for i,n in enumerate([100,1000,10000,100000,500000]):
        r=trial(dest/str(n),n,5071+i,i==4)
        print(n,r['seconds'],r['metrics']['E'],flush=True)
