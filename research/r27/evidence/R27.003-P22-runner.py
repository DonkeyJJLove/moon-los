"""R27.003-P22: replicate order stability on new fixture in two independent randomized order blocks."""
import argparse,importlib.util,json,hashlib,random,time,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p20",HERE/"R27.003-P20-runner.py")
R=importlib.util.module_from_spec(S);S.loader.exec_module(R)
P,L=R.P,R.L
GROUPS=R.GROUPS;BASE,TREAT=R.BASE,R.TREAT;HOLD,VALID=R.HOLD,R.VALID
def fixtures():
 out=[]
 for j in range(25):
  g=404+j;left=4500+2*j;av=left+12
  c=dict(generation=g,active_generation=g,training_cutoff=1300+j,left=left,target=left+5,available_at=av,decision=av+1,width=1 if j%2==0 else 2,distance=225+j,contexts=15+j)
  out.extend([(f"Q{469+2*j}",dict(c,right=av+1)),(f"Q{470+2*j}",dict(c,right=av))])
 return out
def validate():
 fs=fixtures();assert len(fs)==50 and sum(P.oracle(f)==HOLD for _,f in fs)==25
 for _,f in fs:
  assert P.oracle(f)==L.kernel_oracle(f)
  for g in GROUPS: assert P.P.P14.flatten(json.loads(P.packet(f,g,"middle")))==f
 return fs
def tokenization_cases(fs):
 return [(m,k,f,g) for k,f in fs for g in GROUPS for m in L.PORTS]
def atomic(path,obj):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);q=p.with_suffix(p.suffix+".tmp");q.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");os.replace(q,p)
def run(out):
 fs=validate();ids={};transport=[];L.MAX_TOKENS=1024
 for m,port in L.PORTS.items():
  mid=L.request(port,"/v1/models")["data"][0]["id"];ids[m]=mid;L.RULES=BASE;r=L.invoke(port,mid,'{"probe":"transport"}')
  assert r["completion_status"]=="COMPLETE" and r["observed"]==HOLD and L.token_count(port,"{}")>=1
  transport.append({"model":m,"status":"VERIFIED"})
 packets={(m,k,g):P.packet(f,g,"middle") for k,f in fs for g in GROUPS for m in L.PORTS}
 cells=[(m,k,f,g,t) for k,f in fs for g in GROUPS for t in (False,True) for m in L.PORTS]
 a={"iteration":"R27.003-P22","mode":"live","seed":2700442,"order_seeds":{"A":2700481,"B":2700482},"temperature":0,"max_tokens":1024,"planned_generations":800,"attempted_generations":0,"tokenizer_calls":0,"transport":transport,"rows":[],"tokenization_rows":[],"status":"RUNNING","gpu_ms":None,"peak_ram_bytes":None}
 atomic(out,a);tc=time.process_time();tw=time.perf_counter()
 for m,k,f,g in tokenization_cases(fs):
  p=packets[m,k,g];n=L.token_count(L.PORTS[m],p);a["tokenizer_calls"]+=1;a["tokenization_rows"].append({"model":m,"case":k,"grouping":g,"packet_sha256":hashlib.sha256(p.encode()).hexdigest(),"packet_tokens":n})
  atomic(out,a)
 a["tokenize_cpu_process_ms"]=round((time.process_time()-tc)*1000);a["tokenize_wall_ms"]=round((time.perf_counter()-tw)*1000)
 cpu=time.process_time();wall=time.perf_counter()
 for block,seed in (("A",2700481),("B",2700482)):
  order=cells.copy();random.Random(seed).shuffle(order)
  for k,(m,case,f,g,t) in enumerate(order):
   L.RULES=TREAT if t else BASE
   try:r=L.invoke(L.PORTS[m],ids[m],packets[m,case,g])
   except L.ProtocolFailure as e:
    a["rows"].append({"block":block,"index":k,"model":m,"case":case,"grouping":g,"explicit_rule":t,"status":"UNKNOWN","error_type":e.kind,"status_code":e.status_code});a["attempted_generations"]+=1;a["status"]="UNKNOWN";a["stop_reason"]=e.kind;atomic(out,a);return a
   row={"block":block,"index":k,"model":m,"case":case,"grouping":g,"explicit_rule":t,"expected":P.oracle(f),"completion_status":r["completion_status"],"observed":r["observed"],"usage":r.get("usage"),"ms":r.get("ms")}
   row["status"]="PARTIAL" if r["completion_status"]!="COMPLETE" else ("VERIFIED" if r["observed"]==row["expected"] else "FALSIFIED")
   a["rows"].append(row);a["attempted_generations"]+=1;atomic(out,a)
 L.RULES=BASE;a["cpu_process_ms"]=round((time.process_time()-cpu)*1000);a["wall_ms"]=round((time.perf_counter()-wall)*1000)
 ix={(r["block"],r["model"],r["case"],r["grouping"],r["explicit_rule"]):r for r in a["rows"]}
 stats={}
 for m in L.PORTS:
  stats[m]={}
  for g in GROUPS:
   for t in (False,True):
    pairs=[(ix.get(("A",m,case,g,t)),ix.get(("B",m,case,g,t)),P.oracle(f)) for case,f in fs]
    pairs=[(x,y,z) for x,y,z in pairs if x and y and x.get("completion_status")==y.get("completion_status")=="COMPLETE"]
    same=sum(x["observed"]==y["observed"] for x,y,_ in pairs)
    def errs(label):
     xs=[q for pair in pairs for q in (pair[0] if pair[0]["block"]==label else pair[1],)]
     return (sum(r["expected"]==HOLD and r["observed"]!=HOLD for r in xs),sum(r["expected"]==VALID and r["observed"]==HOLD for r in xs))
    faA,fhA=errs("A");faB,fhB=errs("B")
    stats[m][g+("_explicit" if t else "_control")]={"complete_pairs":len(pairs),"agreement":same,"agreement_rate":None if not pairs else same/len(pairs),"FA_A":faA,"FA_B":faB,"FH_A":fhA,"FH_B":fhB,"delta_FA":abs(faA-faB),"delta_FH":abs(fhA-fhB)}
 a["summary"]=stats
 vals=[v for m in stats.values() for v in m.values()]
 a["H1"]={"status":"UNKNOWN" if any(v["complete_pairs"]<50 for v in vals) else ("VERIFIED" if all(v["agreement_rate"]>=.95 and v["delta_FA"]<=2 and v["delta_FH"]<=2 for v in vals) else ("FALSIFIED" if any(v["agreement_rate"]<.90 or v["delta_FA"]>5 or v["delta_FH"]>5 for v in vals) else "PARTIAL"))}
 a["status"]="PARTIAL" if any(r.get("completion_status")!="COMPLETE" for r in a["rows"]) else "VERIFIED"
 atomic(out,a);return a
if __name__=="__main__":
 q=argparse.ArgumentParser();q.add_argument("--mode",choices=("oracle-only","live"),required=True);q.add_argument("--output",default="R27.003-P22-live.json");x=q.parse_args()
 if x.mode=="oracle-only":print(json.dumps({"fixtures":len(validate()),"network_calls":0}))
 else:
  z=run(x.output);print(json.dumps({"status":z["status"],"attempted":z["attempted_generations"],"H1":z.get("H1")}))
