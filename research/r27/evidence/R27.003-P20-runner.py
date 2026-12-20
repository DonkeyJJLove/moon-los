"""R27.003-P20 live runner; depends on the frozen P16/P14/P11 harness."""
import argparse, importlib.util, json, hashlib, random, time, os
from pathlib import Path

HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p16",HERE/"R27.003-P16-runner.py")
P=importlib.util.module_from_spec(S);S.loader.exec_module(P)
L=P.P.P11
HOLD,VALID=L.HOLD,L.VALID
GROUPS=("flat","nested")
BASE=L.RULES
TREAT=BASE+" Additional invariant: accept only if right <= available_at; if this relation fails, return HOLD."
SEED=2700342;ORDER_SEED=2700371;MAX_TOKENS=1024

def fixtures():
 rows=[]
 for j in range(25):
  g=304+j;left=2500+2*j;av=left+12
  c=dict(generation=g,active_generation=g,training_cutoff=1100+j,left=left,target=left+5,available_at=av,decision=av+1,width=1 if j%2==0 else 2,distance=125+j,contexts=40+j)
  rows.extend([(f"Q{369+2*j}",dict(c,right=av+1)),(f"Q{370+2*j}",dict(c,right=av))])
 return rows

def validate():
 fs=fixtures()
 assert len(fs)==50 and sum(P.oracle(f)==HOLD for _,f in fs)==25
 for _,f in fs:
  assert P.oracle(f)==L.kernel_oracle(f)
  for g in GROUPS: assert P.P.P14.flatten(json.loads(P.packet(f,g,"middle")))==f
 return fs

def atomic(path,obj):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+".tmp")
 tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");os.replace(tmp,p)

def run(output):
 fs=validate(); ids={}; transport=[]
 L.MAX_TOKENS=MAX_TOKENS
 for model,port in L.PORTS.items():
  mid=L.request(port,"/v1/models")["data"][0]["id"];ids[model]=mid;L.RULES=BASE
  r=L.invoke(port,mid,'{"probe":"transport"}')
  assert r["completion_status"]=="COMPLETE" and r["observed"]==HOLD and L.token_count(port,"{}")>=1
  transport.append({"model":model,"status":"VERIFIED"})
 cells=[(m,k,f,g,t) for k,f in fs for g in GROUPS for t in (False,True) for m in L.PORTS]
 random.Random(ORDER_SEED).shuffle(cells)
 packets={(k,g):P.packet(f,g,"middle") for k,f in fs for g in GROUPS}
 a={"iteration":"R27.003-P20","seed":SEED,"order_seed":ORDER_SEED,"temperature":0,"max_tokens":MAX_TOKENS,"planned_generations":400,"attempted_generations":0,"tokenizer_calls":0,"transport":transport,"rows":[],"tokenization_rows":[],"status":"RUNNING","gpu_ms":None,"peak_ram_bytes":None}
 atomic(output,a);tc=time.process_time();tw=time.perf_counter()
 for m,k,f,g,t in cells:
  p=packets[k,g];n=L.token_count(L.PORTS[m],p);a["tokenizer_calls"]+=1
  a["tokenization_rows"].append({"model":m,"case":k,"grouping":g,"packet_sha256":hashlib.sha256(p.encode()).hexdigest(),"packet_bytes":len(p.encode()),"packet_tokens":n});atomic(output,a)
 a["tokenize_cpu_process_ms"]=round((time.process_time()-tc)*1000);a["tokenize_wall_ms"]=round((time.perf_counter()-tw)*1000)
 cpu=time.process_time();wall=time.perf_counter()
 for i,(m,k,f,g,t) in enumerate(cells):
  L.RULES=TREAT if t else BASE
  try:r=L.invoke(L.PORTS[m],ids[m],packets[k,g])
  except L.ProtocolFailure as e:
   a["rows"].append({"index":i,"model":m,"case":k,"grouping":g,"explicit_rule":t,"status":"UNKNOWN","error_type":e.kind,"status_code":e.status_code});a["attempted_generations"]+=1;a["status"]="UNKNOWN";a["stop_reason"]=e.kind;atomic(output,a);break
  row={"index":i,"model":m,"case":k,"grouping":g,"explicit_rule":t,"expected":P.oracle(f),"completion_status":r["completion_status"],"observed":r["observed"],"usage":r.get("usage"),"ms":r.get("ms"),"packet_sha256":hashlib.sha256(packets[k,g].encode()).hexdigest()}
  row["status"]="PARTIAL" if r["completion_status"]!="COMPLETE" else ("VERIFIED" if r["observed"]==row["expected"] else "FALSIFIED")
  a["rows"].append(row);a["attempted_generations"]+=1;atomic(output,a)
 L.RULES=BASE;a["cpu_process_ms"]=round((time.process_time()-cpu)*1000);a["wall_ms"]=round((time.perf_counter()-wall)*1000)
 a["summary"]={}
 for m in L.PORTS:
  a["summary"][m]={}
  for g in GROUPS:
   for t in (False,True):
    rr=[r for r in a["rows"] if r["model"]==m and r["grouping"]==g and r["explicit_rule"]==t];cc=[r for r in rr if r.get("completion_status")=="COMPLETE"]
    fa=sum(r["expected"]==HOLD and r["observed"]!=HOLD for r in cc);fh=sum(r["expected"]==VALID and r["observed"]==HOLD for r in cc)
    a["summary"][m][g+("_explicit" if t else "_control")]={"complete":len(cc),"FA":fa,"FH":fh,"BER":None if len(cc)!=50 else (fa/25+fh/25)/2}
 a["status"]="PARTIAL" if any(r.get("completion_status")!="COMPLETE" for r in a["rows"]) else ("VERIFIED" if all(r["status"]=="VERIFIED" for r in a["rows"]) else "FALSIFIED")
 atomic(output,a);return a

if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--mode",choices=("oracle-only","live"),required=True);ap.add_argument("--output",default="R27.003-P20-live.json");x=ap.parse_args()
 if x.mode=="oracle-only":print(json.dumps({"fixtures":len(validate()),"network_calls":0}))
 else:
  a=run(x.output);print(json.dumps({"status":a["status"],"attempted":a["attempted_generations"],"summary":a["summary"]}))
