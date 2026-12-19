import random,json
# Cost model; compare fixed baseline, unconditional selector, conservative gate.
def run(s,cases,b):
 spent=0; r=0; pending=[]
 if s=='priority':spent+=2*len(cases);cases=sorted(cases,key=lambda x:not x[0])
 for a,v,x,q in cases:
  if s=='two_pass' and not a:spent+=1;pending.append((a,v,x,q));continue
  cost=x if a else q+(x if v else 0)
  if spent+cost>b:break
  spent+=cost;r+=a or v
 for a,v,x,q in pending:
  cost=q+(x if v else 0)
  if spent+cost>b:break
  spent+=cost;r+=v
 return r
def generate(seed,n):
 rng=random.Random(seed)
 for i in range(n):
  f=rng.uniform(.15,.85);b=rng.choice([3000,6000,12000,24000])
  yield b,[(rng.random()<f,rng.random()<.65,rng.randint(10,80),rng.randint(5,40)) for _ in range(300)]
# Train budget-only gate on separate seeds; no paid feature scan if bypassed.
strategies=['two_pass','inline','priority']; train={}
for b,c in generate(221019,480):
 a=train.setdefault(b,{s:[] for s in strategies})
 for s in strategies:a[s].append(run(s,c,b-10))
gate={}
for b,a in train.items():
 base=a['two_pass']; best=max(strategies,key=lambda s:sum(a[s]))
 # Conservative empirical threshold, not a universal certificate.
 gain=sum(x-y for x,y in zip(a[best],base))/len(base)
 gate[b]=best if gain>2 else 'two_pass'
tot={s:0 for s in strategies+['gated','oracle']}; wins=loss=ties=0; picks={}
for b,c in generate(221020,480):
 scores={s:run(s,c,b) for s in strategies}
 s=gate[b];picks[s]=picks.get(s,0)+1
 g=run(s,c,b-10)
 for k,v in scores.items():tot[k]+=v
 tot['gated']+=g;tot['oracle']+=max(scores.values())
 wins+=g>scores['two_pass'];loss+=g<scores['two_pass'];ties+=g==scores['two_pass']
print(json.dumps(dict(train=480,test=480,gate=gate,totals=tot,wins=wins,losses=loss,ties=ties,picks=picks)))
