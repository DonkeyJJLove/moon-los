"""R27.003-P17 output-cap diagnostic on new fixtures."""
import importlib.util,json,os,random,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p16",HERE/"R27.003-P16-runner.py")
P=importlib.util.module_from_spec(S);S.loader.exec_module(P)
PORT=8772; MODEL="GPT-OSS"; SEED=2700342; ORDER_SEED=2700359

def fixtures():
 out=[]
 for j in range(25):
  g=204+j;left=1800+2*j;av=left+12
  c={"generation":g,"active_generation":g,"training_cutoff":800+j,"left":left,"target":left+5,
   "available_at":av,"decision":av+1,"width":1 if j%2==0 else 2,"distance":95+j,"contexts":20+j}
  out.extend([(f"Q{269+2*j}",dict(c,right=av+1)),(f"Q{270+2*j}",dict(c,right=av))])
 return out
def atomic(path,obj):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+".tmp")
 t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");os.replace(t,p)
def validate():
 fs=fixtures()
 if len(fs)!=50 or sum(P.oracle(f)==P.HOLD for _,f in fs)!=25 or sum(P.oracle(f)==P.VALID for _,f in fs)!=25:raise ValueError("fixture_counts")
 for _,f in fs:
  if P.oracle(f)!=P.P.P11.kernel_oracle(f):raise ValueError("kernel_oracle_mismatch")
  pkt=P.P.packet(f,"nested","middle")
  if P.P.P14.flatten(json.loads(pkt))!=f:raise ValueError("semantic_equivalence")
 return fs
def transport():
 d=P.P.P11.request(PORT,"/v1/models");data=d.get("data")
 if type(data)is not list or not data or type(data[0].get("id")) is not str:raise RuntimeError("model_binding")
 mid=data[0]["id"];old=P.P.P11.MAX_TOKENS;P.P.P11.MAX_TOKENS=512
 try:r=P.P.P11.invoke(PORT,mid,'{"probe":"transport"}')
 finally:P.P.P11.MAX_TOKENS=old
 if r["completion_status"]!="COMPLETE" or r["observed"]!=P.HOLD:raise RuntimeError("transport_contract")
 return mid
def main():
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument("--mode",choices=("oracle-only","transport-check","live"),required=True);ap.add_argument("--output",default="research/r27/evidence/R27.003-P17-live-local.json");x=ap.parse_args()
 if x.mode=="oracle-only":
  fs=validate();print(json.dumps({"fixtures":len(fs),"HOLD":25,"RANKED_NOT_ATTRIBUTED":25,"network_calls":0}));return
 mid=transport() if x.mode=="transport-check" else transport()
 if x.mode=="transport-check":print(json.dumps({"model":"GPT-OSS","status":"VERIFIED"}));return
 fs=validate();packets={k:P.packet(f,"nested","middle") for k,f in fs}
 # Assert paired packets are the same regardless of output budget.
 toks={k:P.P.P11.token_count(PORT,packet) for k,packet in packets.items()}
 cells=[(k,f,limit) for k,f in fs for limit in (512,1024)]
 random.Random(ORDER_SEED).shuffle(cells)
 a={"iteration":"R27.003-P17","mode":"live","planned_generations":100,"attempted_generations":0,"seed":SEED,"order_seed":ORDER_SEED,
    "temperature":0,"limits":[512,1024],"model":MODEL,"rows":[],"status":"RUNNING","tokenizer_calls":50,
    "packet_tokens_total":sum(toks.values()),"gpu":None,"peak_ram":None}
 atomic(x.output,a);c0=time.process_time();w0=time.perf_counter()
 for i,(k,f,limit) in enumerate(cells):
  P.P.P11.MAX_TOKENS=limit
  row={"index":i,"case":k,"limit":limit,"expected":P.oracle(f),"packet_tokens":toks[k],"packet_sha256":P.P.P11.sha(packets[k].encode())}
  try:r=P.P.P11.invoke(PORT,mid,packets[k])
  except P.P.P11.ProtocolFailure as e:
   row.update(status="UNKNOWN",error_type=e.kind);a["rows"].append(row);a["attempted_generations"]+=1;a.update(status="UNKNOWN",stop_reason=e.kind);atomic(x.output,a);return
  row.update(completion_status=r["completion_status"],observed=r["observed"],usage=r.get("usage"),ms=r.get("ms"))
  row["status"]="INCOMPLETE" if r["completion_status"]!="COMPLETE" else "VERIFIED" if r["observed"]==row["expected"] else "FALSIFIED"
  a["rows"].append(row);a["attempted_generations"]+=1;atomic(x.output,a)
 a["cpu_process_ms"]=round((time.process_time()-c0)*1000);a["wall_ms"]=round((time.perf_counter()-w0)*1000)
 stats={}
 for lim in (512,1024):
  rr=[r for r in a["rows"] if r["limit"]==lim]
  stats[str(lim)]={"complete":sum(r["completion_status"]=="COMPLETE" for r in rr),"incomplete":sum(r["completion_status"]!="COMPLETE" for r in rr),
   "exact_correct":sum(r["status"]=="VERIFIED" for r in rr),"completion_tokens":sum((r.get("usage") or {}).get("completion_tokens",0) for r in rr),
   "prompt_tokens":sum((r.get("usage") or {}).get("prompt_tokens",0) for r in rr),
   "exactly_at_limit":sum((r.get("usage") or {}).get("completion_tokens")==lim for r in rr)}
 a["summary"]=stats
 x512=stats["512"]["incomplete"];x1024=stats["1024"]["incomplete"]
 reduction=(x512-x1024)/50
 a["paired"]={"both_attempted":50,"incomplete_512_to_complete_1024":sum((r["case"],512) in {(z["case"],z["limit"]) for z in a["rows"] if z["completion_status"]!="COMPLETE"} and any(z["case"]==r["case"] and z["limit"]==1024 and z["completion_status"]=="COMPLETE" for z in a["rows"]) for r in a["rows"] if r["limit"]==512 and r["completion_status"]!="COMPLETE")}
 a["H1"]={"incomplete_rate_reduction":reduction,"incomplete_1024_max_3":x1024<=3,"status":"VERIFIED" if reduction>=0.10 and x1024<=3 else "PARTIAL" if reduction>=0.10 or x1024<=3 else "FALSIFIED"}
 a["status"]="PARTIAL" if a["H1"]["status"]=="UNKNOWN" else a["H1"]["status"];atomic(x.output,a)
 print(json.dumps({"status":a["status"],"attempted":a["attempted_generations"],"summary":stats,"H1":a["H1"]}))
if __name__=="__main__":main()
