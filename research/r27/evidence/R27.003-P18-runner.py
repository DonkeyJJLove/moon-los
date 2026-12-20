"""R27.003-P18 output-cap transfer to two formats."""
import argparse,importlib.util,json,os,random,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p16",HERE/"R27.003-P16-runner.py")
P=importlib.util.module_from_spec(S);S.loader.exec_module(P)
P11=P.P.P11; PORT=8772; MODEL="GPT-OSS"; SEED=2700342; ORDER_SEED=2700361
FORMATS=(("flat","middle"),("nested","boundary"));LIMITS=(512,1024)
def fixtures():
 out=[]
 for j in range(25):
  g=254+j;left=2200+2*j;av=left+12
  c={"generation":g,"active_generation":g,"training_cutoff":900+j,"left":left,"target":left+5,"available_at":av,
   "decision":av+1,"width":1 if j%2==0 else 2,"distance":105+j,"contexts":30+j}
  out.extend([(f"Q{319+2*j}",dict(c,right=av+1)),(f"Q{320+2*j}",dict(c,right=av))])
 return out
def atomic(path,obj):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+".tmp")
 t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");os.replace(t,p)
def validate():
 fs=fixtures()
 if len(fs)!=50 or sum(P.oracle(f)==P.HOLD for _,f in fs)!=25 or sum(P.oracle(f)==P.VALID for _,f in fs)!=25:raise ValueError("fixture_counts")
 for _,f in fs:
  if P.oracle(f)!=P11.kernel_oracle(f):raise ValueError("kernel_oracle_mismatch")
  for g,v in FORMATS:
   if P.P.P14.flatten(json.loads(P.P.packet(f,g,v)))!=f:raise ValueError("semantic_equivalence")
 return fs
def transport():
 d=P11.request(PORT,"/v1/models");data=d.get("data")
 if type(data)is not list or not data or type(data[0].get("id")) is not str:raise RuntimeError("model_binding")
 mid=data[0]["id"];old=P11.MAX_TOKENS;P11.MAX_TOKENS=512
 try:r=P11.invoke(PORT,mid,'{"probe":"transport"}')
 finally:P11.MAX_TOKENS=old
 if r["completion_status"]!="COMPLETE" or r["observed"]!=P.HOLD:raise RuntimeError("transport_contract")
 return mid
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--mode",choices=("oracle-only","transport-check","live"),required=True);ap.add_argument("--output",default="research/r27/evidence/R27.003-P18-live-local.json");x=ap.parse_args()
 if x.mode=="oracle-only":
  fs=validate();print(json.dumps({"fixtures":50,"labels":{"HOLD":25,"RANKED_NOT_ATTRIBUTED":25},"network_calls":0}));return
 mid=transport()
 if x.mode=="transport-check":print(json.dumps({"model":"GPT-OSS","status":"VERIFIED"}));return
 fs=validate();packets={(k,g,v):P.P.packet(f,g,v) for k,f in fs for g,v in FORMATS}
 toks={(k,g,v):P11.token_count(PORT,packets[(k,g,v)]) for k,f in fs for g,v in FORMATS}
 cells=[(k,f,g,v,lim) for k,f in fs for g,v in FORMATS for lim in LIMITS];random.Random(ORDER_SEED).shuffle(cells)
 a={"iteration":"R27.003-P18","planned_generations":200,"attempted_generations":0,"tokenizer_calls":100,
  "seed":SEED,"order_seed":ORDER_SEED,"temperature":0,"limits":list(LIMITS),"rows":[],"status":"RUNNING",
  "gpu":None,"peak_ram":None}
 atomic(x.output,a);c0=time.process_time();w0=time.perf_counter()
 for i,(k,f,g,v,lim) in enumerate(cells):
  packet=packets[(k,g,v)];P11.MAX_TOKENS=lim
  row={"index":i,"case":k,"grouping":g,"view":v,"limit":lim,"expected":P.oracle(f),
   "packet_tokens":toks[(k,g,v)],"packet_sha256":P11.sha(packet.encode())}
  try:r=P11.invoke(PORT,mid,packet)
  except P11.ProtocolFailure as e:
   row.update(status="UNKNOWN",error_type=e.kind);a["rows"].append(row);a["attempted_generations"]+=1;a.update(status="UNKNOWN",stop_reason=e.kind);atomic(x.output,a);return
  row.update(completion_status=r["completion_status"],observed=r["observed"],usage=r.get("usage"),ms=r.get("ms"))
  row["status"]="INCOMPLETE" if r["completion_status"]!="COMPLETE" else "VERIFIED" if r["observed"]==row["expected"] else "FALSIFIED"
  a["rows"].append(row);a["attempted_generations"]+=1;atomic(x.output,a)
 a["cpu_process_ms"]=round((time.process_time()-c0)*1000);a["wall_ms"]=round((time.perf_counter()-w0)*1000)
 stats={};pairs={}
 for g,v in FORMATS:
  name=g+"_"+v;stats[name]={}
  for lim in LIMITS:
   rr=[r for r in a["rows"] if r["grouping"]==g and r["view"]==v and r["limit"]==lim]
   stats[name][str(lim)]={"complete":sum(r["completion_status"]=="COMPLETE" for r in rr),"incomplete":sum(r["completion_status"]!="COMPLETE" for r in rr),
    "exact_correct":sum(r["status"]=="VERIFIED" for r in rr),"prompt_tokens":sum((r.get("usage") or {}).get("prompt_tokens",0) for r in rr),
    "completion_tokens":sum((r.get("usage") or {}).get("completion_tokens",0) for r in rr)}
  ix={(r["case"],r["limit"]):r for r in a["rows"] if r["grouping"]==g and r["view"]==v}
  pairs[name]={"both_complete":sum(ix[(k,512)]["completion_status"]=="COMPLETE" and ix[(k,1024)]["completion_status"]=="COMPLETE" for k,_ in fs),
   "incomplete_512_to_complete_1024":sum(ix[(k,512)]["completion_status"]!="COMPLETE" and ix[(k,1024)]["completion_status"]=="COMPLETE" for k,_ in fs),
   "complete_512_to_incomplete_1024":sum(ix[(k,512)]["completion_status"]=="COMPLETE" and ix[(k,1024)]["completion_status"]!="COMPLETE" for k,_ in fs)}
 results=[];unknown=False
 for name in stats:
  s=stats[name];rate=(s["512"]["incomplete"]-s["1024"]["incomplete"])/50
  if s["512"]["complete"]+s["512"]["incomplete"]!=50 or s["1024"]["complete"]+s["1024"]["incomplete"]!=50:unknown=True
  results.append(rate>=.10 and s["1024"]["incomplete"]<=3)
 a["summary"]=stats;a["paired"]=pairs
 a["H1"]={"format_effects_both":results,"status":"UNKNOWN" if unknown else "VERIFIED" if all(results) else "PARTIAL" if any(results) else "FALSIFIED"}
 a["status"]=a["H1"]["status"];atomic(x.output,a)
 print(json.dumps({"status":a["status"],"attempted":a["attempted_generations"],"summary":stats,"H1":a["H1"]}))
if __name__=="__main__":main()
