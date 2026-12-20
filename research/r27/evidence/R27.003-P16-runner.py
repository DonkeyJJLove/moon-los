"""R27.003-P16 preregistered paired middle/boundary replication."""
import argparse, importlib.util, json, os, random, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p15",HERE/"R27.003-P15-runner.py")
P=importlib.util.module_from_spec(S);S.loader.exec_module(P)
PORTS=P.PORTS; HOLD=P.HOLD; VALID=P.VALID
GROUPS=("flat","nested"); VIEWS=("middle","boundary")
CONDITIONS=tuple((g,v) for g in GROUPS for v in VIEWS)
ORDER_SEED=2700357; SEED=2700342; MAX_TOKENS=512

def fixtures():
 out=[]
 for j in range(50):
  g=154+j;left=1200+2*j;av=left+12
  c={"generation":g,"active_generation":g,"training_cutoff":600+j,"left":left,"target":left+5,
     "available_at":av,"decision":av+1,"width":1 if j%2==0 else 2,"distance":75+j,"contexts":10+j}
  out.extend([(f"Q{169+2*j}",dict(c,right=av+1)),(f"Q{170+2*j}",dict(c,right=av))])
 return out

def oracle(f): return P.oracle(f)
def packet(f,g,v): return P.packet(f,g,v)
def validate():
 fs=fixtures()
 if len(fs)!=100 or sum(oracle(f)==HOLD for _,f in fs)!=50 or sum(oracle(f)==VALID for _,f in fs)!=50:raise ValueError("fixture_counts")
 for _,f in fs:
  if oracle(f)!=P.P11.kernel_oracle(f):raise ValueError("kernel_oracle_mismatch")
  for g,v in CONDITIONS:
   if P.P14.flatten(json.loads(packet(f,g,v)))!=f:raise ValueError("semantic_equivalence")
 return fs

def atomic(path,obj):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+".tmp")
 t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");os.replace(t,p)

def transport():
 rows=[]
 for model,port in PORTS.items():
  d=P.P11.request(port,"/v1/models");data=d.get("data")
  if type(data)is not list or not data or type(data[0].get("id"))is not str:raise RuntimeError("model_binding:"+model)
  mid=data[0]["id"];r=P.P11.invoke(port,mid,'{"probe":"transport"}');n=P.P11.token_count(port,"{}")
  if r["completion_status"]!="COMPLETE" or r["observed"]!=HOLD or n<1:raise RuntimeError("transport_contract:"+model)
  rows.append({"model":model,"model_id":mid,"status":"VERIFIED"})
 return rows

def metrics(rows):
 out={}
 for model in PORTS:
  out[model]={}
  for g,v in CONDITIONS:
   rr=[r for r in rows if r["model"]==model and r["grouping"]==g and r["view"]==v]
   done=[r for r in rr if r["completion_status"]=="COMPLETE"]
   fa=sum(r["expected"]==HOLD and r.get("observed")!=HOLD for r in done)
   fh=sum(r["expected"]==VALID and r.get("observed")==HOLD for r in done)
   out[model][g+"_"+v]={"planned":50,"complete":len(done),"incomplete":len(rr)-len(done),
    "FA":fa,"FH":fh,"BER":((fa/50)+(fh/50))/2,
    "exact_oracle_correct":sum(r["status"]=="VERIFIED" for r in done),
    "prompt_tokens":sum((r.get("usage") or {}).get("prompt_tokens",0) for r in rr),
    "completion_tokens":sum((r.get("usage") or {}).get("completion_tokens",0) for r in rr),
    "packet_tokens":sum(r["packet_tokens"] for r in rr)}
 # Complete matched pairs only; report exact category transitions.
 pairs={}
 for model in PORTS:
  pairs[model]={}
  ix={(r["case"],r["grouping"],r["view"]):r for r in rows if r["model"]==model}
  for g in GROUPS:
   valid=invalid=discord=matched=0
   for k,f in fixtures():
    a=ix.get((k,g,"middle"));b=ix.get((k,g,"boundary"))
    if not a or not b or a["completion_status"]!="COMPLETE" or b["completion_status"]!="COMPLETE":continue
    matched+=1;discord+=a["observed"]!=b["observed"]
    if oracle(f)==HOLD:invalid+=a["observed"]!=HOLD and b["observed"]==HOLD
    else:valid+=a["observed"]==HOLD and b["observed"]!=HOLD
   pairs[model][g]={"matched_pairs":matched,"discordant":discord,"middle_to_boundary_FA_reduction":invalid,"middle_to_boundary_FH_reduction":valid}
 b=out["Bielik"]
 complete=all(b[g+"_"+v]["complete"]==50 for g,v in CONDITIONS)
 flat_fa=b["flat_middle"]["FA"]-b["flat_boundary"]["FA"]
 flat_fh=b["flat_boundary"]["FH"]-b["flat_middle"]["FH"]
 nested_fh=b["nested_middle"]["FH"]-b["nested_boundary"]["FH"]
 nested_fa=abs(b["nested_boundary"]["FA"]-b["nested_middle"]["FA"])
 p1=flat_fa>=8 and flat_fh>=8;p2=nested_fh>=8 and nested_fa<=5
 b["H1"]={"all_primary_cells_complete":complete,"flat_FA_reduction":flat_fa,"flat_FH_increase":flat_fh,
  "nested_FH_reduction":nested_fh,"nested_FA_absolute_change":nested_fa,
  "status":"UNKNOWN" if not complete else "VERIFIED" if p1 and p2 else "PARTIAL" if p1 or p2 else "FALSIFIED"}
 return out,pairs

def live(path):
 mids=transport();mid={x["model"]:x["model_id"] for x in mids};fs=validate()
 cells=[(m,k,f,g,v) for k,f in fs for g,v in CONDITIONS for m in PORTS]
 random.Random(ORDER_SEED).shuffle(cells)
 a={"iteration":"R27.003-P16","mode":"live","seed":SEED,"order_seed":ORDER_SEED,"temperature":0,
  "max_tokens":MAX_TOKENS,"planned_calls":800,"attempted_calls":0,"tokenizer_calls":0,"rows":[],
  "tokenization_rows":[],"transport":mids,"status":"RUNNING","gpu_ms":None,"peak_ram_bytes":None}
 atomic(path,a);packets={};c0=time.process_time();w0=time.perf_counter()
 for m,k,f,g,v in cells:
  p=packet(f,g,v);n=P.P11.token_count(PORTS[m],p);packets[(m,k,g,v)]=p
  a["tokenization_rows"].append({"model":m,"case":k,"grouping":g,"view":v,"packet_bytes":len(p.encode()),"packet_tokens":n})
  a["tokenizer_calls"]+=1;atomic(path,a)
 a["tokenize_cpu_process_ms"]=round((time.process_time()-c0)*1000);a["tokenize_wall_ms"]=round((time.perf_counter()-w0)*1000)
 c0=time.process_time();w0=time.perf_counter()
 for i,(m,k,f,g,v) in enumerate(cells):
  p=packets[(m,k,g,v)];tok=a["tokenization_rows"][i]["packet_tokens"]
  row={"index":i,"model":m,"model_id":mid[m],"case":k,"grouping":g,"view":v,"expected":oracle(f),
   "packet_tokens":tok,"packet_bytes":len(p.encode()),"packet_sha256":P.P11.sha(p.encode()),"status":"UNKNOWN"}
  try:r=P.P11.invoke(PORTS[m],mid[m],p)
  except P.P11.ProtocolFailure as e:
   row.update(error_type=e.kind,status_code=e.status_code);a["rows"].append(row);a["attempted_calls"]+=1
   a.update(status="UNKNOWN",stop_reason=e.kind);atomic(path,a);return a
  row.update(observed=r["observed"],completion_status=r["completion_status"],usage=r.get("usage"),ms=r.get("ms"))
  row["status"]="PARTIAL" if r["completion_status"]!="COMPLETE" else "VERIFIED" if r["observed"]==row["expected"] else "FALSIFIED"
  a["rows"].append(row);a["attempted_calls"]+=1;atomic(path,a)
 a["cpu_process_ms"]=round((time.process_time()-c0)*1000);a["wall_ms"]=round((time.perf_counter()-w0)*1000)
 a["summary"],a["paired"]=metrics(a["rows"])
 a["status"]="PARTIAL" if any(r["completion_status"]!="COMPLETE" for r in a["rows"]) else "FALSIFIED" if any(r["status"]=="FALSIFIED" for r in a["rows"]) else "VERIFIED"
 atomic(path,a);return a

def main():
 ap=argparse.ArgumentParser();ap.add_argument("--mode",choices=("oracle-only","transport-check","live"),required=True)
 ap.add_argument("--output",default="R27.003-P16-live.json");x=ap.parse_args()
 if x.mode=="oracle-only":
  f=validate();print(json.dumps({"fixtures":len(f),"labels":{"HOLD":50,"RANKED_NOT_ATTRIBUTED":50},"network_calls":0}));return 0
 if x.mode=="transport-check": print(json.dumps({"transport":transport()}));return 0
 a=live(x.output);print(json.dumps({"status":a["status"],"attempted":a["attempted_calls"],"tokenizer_calls":a["tokenizer_calls"],"H1":a.get("summary",{}).get("Bielik",{}).get("H1")}));return 0
if __name__=="__main__": raise SystemExit(main())
