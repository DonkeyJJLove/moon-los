import random,time,json,statistics
# Frozen policy; held-out workload parameters, labels not passed to policy.
def policy(budget,n,ready_fraction):
 return 'priority' if budget/n<35 and ready_fraction>.3 else ('two_pass' if budget/n<70 else 'inline')
def run(strategy,cases,budget):
 spent=0; resolved=0; pending=[]
 if strategy=='priority':
  spent+=len(cases)*2; cases=sorted(cases,key=lambda x:not x[0])
 for ready,available,read,query in cases:
  if strategy=='two_pass' and not ready:
   spent+=1;pending.append((ready,available,read,query));continue
  cost=read if ready else query+(read if available else 0)
  if spent+cost>budget:break
  spent+=cost;resolved+=ready or available
 for ready,available,read,query in pending:
  cost=query+(read if available else 0)
  if spent+cost>budget:break
  spent+=cost;resolved+=available
 return resolved
rng=random.Random(221018); totals={s:0 for s in ('priority','two_pass','inline','meta','oracle')}; wins=0; regret=0; picks={}
for i in range(240):
 n=300; fraction=rng.uniform(.15,.85); budget=rng.choice([3000,6000,12000,24000])
 cases=[(rng.random()<fraction,rng.random()<.65,rng.randint(10,80),rng.randint(5,40)) for _ in range(n)]
 # Policy observes only ready flags and budget, pays one unit per flag and 10 for selection.
 observed=sum(x[0] for x in cases)/n
 choice=policy(budget,n,observed);picks[choice]=picks.get(choice,0)+1
 scores={s:run(s,cases,budget) for s in ('priority','two_pass','inline')}
 meta=run(choice,cases,budget-n-10);oracle=max(scores.values())
 for s,v in scores.items():totals[s]+=v
 totals['meta']+=meta;totals['oracle']+=oracle;regret+=oracle-meta;wins+=meta>=oracle
print(json.dumps(dict(workloads=240,totals=totals,picks=picks,regret=regret,meta_matches_oracle=wins)))
