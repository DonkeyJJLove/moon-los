"""R27.003-P25: exact token-matched relational neighborhood test."""
import argparse,importlib.util,json,hashlib,random,time,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p20",HERE/"R27.003-P20-runner.py")
R=importlib.util.module_from_spec(S);S.loader.exec_module(R)
P,L=R.P,R.L
GROUPS=R.GROUPS;HOLD,VALID=R.HOLD,R.VALID
BASE=R.BASE+" Ignore the padding field completely; it only equalizes packet token counts."
SEED=2700742;ORDER_SEED=2700781;MAX_TOKENS=1024
EDGES=[{"source":"left","operator":"<","target":"target"},{"source":"target","operator":"<","target":"right"},{"source":"right","operator":"<=","target":"available_at"}]
FILLERS=("x",)
MAX_CALIBRATION_PROBES=64
def fixtures():
 out=[]
 for j in range(25):
  g=554+j;left=7500+2*j;av=left+12
  c=dict(generation=g,active_generation=g,training_cutoff=1600+j,left=left,target=left+5,available_at=av,decision=av+1,width=1 if j%2==0 else 2,distance=375+j,contexts=30+j)
  out.extend([(f"Q{619+2*j}",dict(c,right=av+1)),(f"Q{620+2*j}",dict(c,right=av))])
 return out
def packet(f,group,edge,padding=""):
 facts=json.loads(P.packet(f,group,"middle"))
 obj={"facts":facts,"padding":padding}
 if edge:obj["relations"]=EDGES
 return json.dumps(obj,separators=(",",":"),sort_keys=True)
def flatten_packet(obj):
 return P.P.P14.flatten(obj["facts"])
def validate():
 fs=fixtures();assert len(fs)==50 and sum(P.oracle(f)==HOLD for _,f in fs)==25
 for _,f in fs:
  assert P.oracle(f)==L.kernel_oracle(f)
  for g in GROUPS:
   for e in (False,True):
    obj=json.loads(packet(f,g,e));assert flatten_packet(obj)==f
    assert (obj.get("relations")==EDGES) if e else ("relations" not in obj)
 return fs
def atomic(path,obj):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);q=p.with_suffix(p.suffix+".tmp");q.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");os.replace(q,p)
def fit_packet(port,f,group,edge,target):
 probes=0
 base=json.loads(packet(f,group,edge))
 if L.token_count(port,json.dumps(base,separators=(",",":"),sort_keys=True))==target:return packet(f,group,edge),1
 probes+=1
 for word in FILLERS:
  for n in range(1,MAX_CALIBRATION_PROBES):
   if probes>=MAX_CALIBRATION_PROBES:return None,probes
   pad=" ".join([word]*n);p=packet(f,group,edge,pad)
   probes+=1
   if L.token_count(port,p)==target:return p,probes
 return None,probes
def summarize(a):
 summary={}
 for m in L.PORTS:
  summary[m]={}
  for g in GROUPS:
   for edge in (False,True):
    rr=[r for r in a["rows"] if r["model"]==m and r["grouping"]==g and r["relation_edge"]==edge];cc=[r for r in rr if r.get("completion_status")=="COMPLETE"]
    fa=sum(r["expected"]==HOLD and r["observed"]!=HOLD for r in cc);fh=sum(r["expected"]==VALID and r["observed"]==HOLD for r in cc)
    key=g+("_edge" if edge else "_base")
    summary[m][key]={"planned":50,"complete":len(cc),"incomplete":len(rr)-len(cc),"FA":fa,"FH":fh,"exact":sum(r.get("status")=="VERIFIED" for r in cc),"BER":None if len(cc)!=50 else (fa/25+fh/25)/2,"prompt_tokens":sum((r.get("usage") or {}).get("prompt_tokens",0) for r in rr),"completion_tokens":sum((r.get("usage") or {}).get("completion_tokens",0) for r in rr),"packet_tokens":sum(r["packet_tokens"] for r in a["tokenization_rows"] if r["model"]==m and r["grouping"]==g and r["relation_edge"]==edge)}
 a["summary"]=summary;b=summary["Bielik"];panels=[]
 for g in GROUPS:
  c=b[g+"_base"];t=b[g+"_edge"];panels.append({"grouping":g,"complete_base":c["complete"],"complete_edge":t["complete"],"FA_reduction":c["FA"]-t["FA"],"FH_increase":t["FH"]-c["FH"],"matched_packet_pairs":sum(1 for x in a["tokenization_rows"] if x["model"]=="Bielik" and x["grouping"]==g and x["relation_edge"])})
 if any(x["complete_base"]<50 or x["complete_edge"]<50 for x in panels):hs="UNKNOWN"
 else:
  ok=[x["FA_reduction"]>=8 and x["FH_increase"]<=5 for x in panels];hs="VERIFIED" if all(ok) else ("PARTIAL" if any(ok) else "FALSIFIED")
 a["H1"]={"panels":panels,"status":hs};a["status"]="PARTIAL" if any(r.get("completion_status")!="COMPLETE" for r in a["rows"]) else hs
 return a
def finalize(a,out):
 a=summarize(a);atomic(out,a);return a
def run(out):
 fs=validate();ids={};transport=[];L.MAX_TOKENS=MAX_TOKENS
 for m,port in L.PORTS.items():
  mid=L.request(port,"/v1/models")["data"][0]["id"];ids[m]=mid;L.RULES=BASE;r=L.invoke(port,mid,'{"probe":"transport"}')
  assert r["completion_status"]=="COMPLETE" and r["observed"]==HOLD and L.token_count(port,"{}")>=1
  transport.append({"model":m,"status":"VERIFIED"})
 a={"iteration":"R27.003-P25","mode":"live","seed":SEED,"order_seed":ORDER_SEED,"temperature":0,"max_tokens":MAX_TOKENS,"planned_generations":400,"attempted_generations":0,"tokenizer_calls":0,"calibration_calls":0,"transport":transport,"rows":[],"tokenization_rows":[],"status":"RUNNING","gpu_ms":None,"peak_ram_bytes":None}
 atomic(out,a);tc=time.process_time();tw=time.perf_counter();pairs={}
 for m,port in L.PORTS.items():
  for k,f in fs:
   for g in GROUPS:
    raw={e:packet(f,g,e) for e in (False,True)};counts={}
    for e in (False,True):
     counts[e]=L.token_count(port,raw[e]);a["tokenizer_calls"]+=1
    target=max(counts.values());final={}
    for e in (False,True):
     if counts[e]==target:final[e]=raw[e]
     else:
      final[e],probes=fit_packet(port,f,g,e,target);a["calibration_calls"]+=probes;a["tokenizer_calls"]+=probes
      if final[e] is None:
       a.update(status="UNKNOWN",stop_reason="exact_token_match_unavailable",failed_pair={"model":m,"case":k,"grouping":g,"target":target,"counts":counts[e],"probes":probes});atomic(out,a);return a
     actual=L.token_count(port,final[e]);a["tokenizer_calls"]+=1
     if actual!=target:
      a.update(status="UNKNOWN",stop_reason="token_match_verification_failed");atomic(out,a);return a
     a["tokenization_rows"].append({"model":m,"case":k,"grouping":g,"relation_edge":e,"packet_sha256":hashlib.sha256(final[e].encode()).hexdigest(),"packet_bytes":len(final[e].encode()),"packet_tokens":actual,"matched_target":target})
    pairs[m,k,g]=final
    a["tokenization_calls_recorded"]=a["tokenizer_calls"];atomic(out,a)
 a["tokenize_cpu_process_ms"]=round((time.process_time()-tc)*1000);a["tokenize_wall_ms"]=round((time.perf_counter()-tw)*1000)
 cells=[(m,k,f,g,e) for k,f in fs for g in GROUPS for e in (False,True) for m in L.PORTS];random.Random(ORDER_SEED).shuffle(cells)
 cpu=time.process_time();wall=time.perf_counter();L.RULES=BASE
 for i,(m,k,f,g,e) in enumerate(cells):
  try:r=L.invoke(L.PORTS[m],ids[m],pairs[m,k,g][e])
  except L.ProtocolFailure as x:
   a["rows"].append({"index":i,"model":m,"case":k,"grouping":g,"relation_edge":e,"status":"UNKNOWN","error_type":x.kind,"status_code":x.status_code});a["attempted_generations"]+=1;a["status"]="UNKNOWN";a["stop_reason"]=x.kind;atomic(out,a);return a
  row={"index":i,"model":m,"case":k,"grouping":g,"relation_edge":e,"expected":P.oracle(f),"completion_status":r["completion_status"],"observed":r["observed"],"usage":r.get("usage"),"ms":r.get("ms")}
  row["status"]="PARTIAL" if r["completion_status"]!="COMPLETE" else ("VERIFIED" if r["observed"]==row["expected"] else "FALSIFIED")
  a["rows"].append(row);a["attempted_generations"]+=1;atomic(out,a)
 L.RULES=BASE;a["cpu_process_ms"]=round((time.process_time()-cpu)*1000);a["wall_ms"]=round((time.perf_counter()-wall)*1000)
 return finalize(a,out)
if __name__=="__main__":
 q=argparse.ArgumentParser();q.add_argument("--mode",choices=("oracle-only","live"),required=True);q.add_argument("--output",default="R27.003-P25-live.json");x=q.parse_args()
 if x.mode=="oracle-only":print(json.dumps({"fixtures":len(validate()),"network_calls":0}))
 else:
  z=run(x.output);print(json.dumps({"status":z["status"],"attempted":z["attempted_generations"],"H1":z.get("H1"),"stop_reason":z.get("stop_reason")}))
