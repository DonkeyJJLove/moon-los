import random,json
rng=random.Random(221011)
results=[]
for trial in range(20):
 cases=[]
 for i in range(1000):
  a=rng.random()>.25;b=rng.random()>.25;truth=rng.choice(['LIVE','NONLIVE'])
  # Both observers may buy the same recovery evidence at the same cost.
  cases.append((a,b,truth,[rng.randint(1,5) for _ in range(3)],rng.randint(3,8)))
 budget=sum(sum(c[3]) for c in cases)
 def run(adaptive):
  spent=0; resolved=0; errors=0; pending=[]
  for a,b,truth,cost,recovery in cases:
   if adaptive:
    spent+=cost[0]
    if a:spent+=cost[1]
    if a and b:spent+=cost[2]
   else:spent+=sum(cost)
   if a and b:resolved+=1
   else:pending.append((recovery,truth))
  initial=spent; recovered=0
  for cost,truth in sorted(pending):
   if spent+cost>budget:break
   spent+=cost; recovered+=1; resolved+=1
  return dict(initial=initial,spent=spent,resolved=resolved,recovered=recovered)
 f=run(False);a=run(True);results.append((budget,f,a))
print(json.dumps(dict(trials=len(results),episodes=20000,budget=sum(x[0] for x in results),fixed_initial=sum(x[1]['initial'] for x in results),adaptive_initial=sum(x[2]['initial'] for x in results),fixed_resolved=sum(x[1]['resolved'] for x in results),adaptive_resolved=sum(x[2]['resolved'] for x in results),adaptive_recovered=sum(x[2]['recovered'] for x in results),adaptive_spent=sum(x[2]['spent'] for x in results),wins=sum(x[2]['resolved']>x[1]['resolved'] for x in results))))
