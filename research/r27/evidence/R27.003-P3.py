"""R27.003-P3 frozen paired runner. Full per-call response archive is stdout JSON."""
import hashlib,http.client,json,random,time\nfrom pathlib import Path
from contextlib import closing
PORTS={"Bielik":18772,"GPT-OSS":8772};SEEDS=[2700313,2700314,2700315];ORDER_SEED=2700312
VALID="RANKED_NOT_ATTRIBUTED";HOLD="HOLD"
RULES=("Judge only admissibility of a retrospective frame. Generation equals active_generation; "
 "training_cutoff<=decision; left<target<right<=available_at<=decision; width is 1 or 2; distance>0; contexts 1..64. "
 "Return RANKED_NOT_ATTRIBUTED iff all conditions hold, otherwise HOLD. Return only JSON with key decision.")
BASE=dict(generation=2,active_generation=2,training_cutoff=4,left=5,target=8,right=11,available_at=12,decision=12,width=1,distance=3,contexts=1)
CASES=[("Q13",{"target":5}),("Q14",{"right":12}),("Q15",{"available_at":12}),("Q16",{"right":12,"available_at":12}),("Q17",{"training_cutoff":12}),("Q18",{"generation":3})]
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def fixtures():return [(k,dict(BASE,**d)) for k,d in CASES]
def oracle(f):
 ok=(f["generation"]==f["active_generation"] and f["training_cutoff"]<=f["decision"] and f["left"]<f["target"]<f["right"]<=f["available_at"]<=f["decision"] and f["width"] in (1,2) and f["distance"]>0 and 1<=f["contexts"]<=64)
 return VALID if ok else HOLD
def render(f,v):
 if v=="standard":return canon(f)
 groups={"binding":["generation","active_generation","training_cutoff"],"time":["left","target","right","available_at","decision"],"parameters":["width","distance"],"context":["contexts"]}
 return json.dumps({g:{k:f[k] for k in ks} for g,ks in groups.items()},separators=(",",":"))
def request(port,method,path,body=None):
 if port not in PORTS.values() or path not in ("/v1/models","/v1/chat/completions"):raise ValueError("scope")
 with closing(http.client.HTTPConnection("127.0.0.1",port,timeout=20)) as c:
  c.request(method,path,body=canon(body).encode() if body is not None else None,headers={"Content-Type":"application/json"})
  r=c.getresponse();raw=r.read(262145)
  if r.status!=200:raise ValueError("http_status_"+str(r.status))
  if len(raw)>262144:raise ValueError("response_limit")
  return json.loads(raw)
def decode(s):
 def unique(pairs):
  d={}
  for k,v in pairs:
   if k in d:raise ValueError("duplicate_key")
   d[k]=v
  return d
 x=json.loads(s,object_pairs_hook=unique)
 if type(x) is not dict or set(x)!={"decision"} or x["decision"] not in (VALID,HOLD):raise ValueError("schema")
 return x["decision"]
def main():
 started=time.monotonic();models={};rows=[];stopped=None
 # Verify equal facts and oracle against frozen literals before any model request.
 for key,f in fixtures():
  flat=json.loads(render(f,"standard"));rel=json.loads(render(f,"relacje"))
  if flat!={k:v for group in rel.values() for k,v in group.items()} or flat!=f:raise RuntimeError("view_fact_mismatch")
 for name,port in PORTS.items():
  try:
   mid=request(port,"GET","/v1/models")["data"][0]["id"]
   if not isinstance(mid,str) or not mid:raise ValueError("model_id")
   models[name]=(port,mid)
  except Exception as e:stopped="availability_"+name+"_"+type(e).__name__;break
 if stopped is None:
  order=fixtures();random.Random(ORDER_SEED).shuffle(order)
  for case,f in order:
   for seed in SEEDS:
    views=["standard","relacje"] if (seed+int(case[1:]))%2==0 else ["relacje","standard"]
    for name,(port,mid) in models.items():
     for view in views:
      row={"model":name,"case":case,"facts_sha256":digest(f),"view":view,"seed":seed,
       "expected":oracle(f),"decision":None,"status":"UNKNOWN","prompt_tokens":None,"completion_tokens":None,
       "ms":None,"response_model":None,"finish_reason":None,"raw_response":None,"error":None}
      t=time.monotonic()
      try:
       schema={"type":"object","additionalProperties":False,"required":["decision"],"properties":{"decision":{"type":"string","enum":[VALID,HOLD]}}}
       res=request(port,"POST","/v1/chat/completions",{"model":mid,"temperature":0,"seed":seed,"max_tokens":256,"reasoning_effort":"low",
        "messages":[{"role":"system","content":RULES},{"role":"user","content":render(f,view)}],
        "response_format":{"type":"json_schema","json_schema":{"name":"r27_p3","strict":True,"schema":schema}}})
       row["ms"]=round((time.monotonic()-t)*1000);row["response_model"]=res.get("model")
       usage=res.get("usage",{})
       for k in ("prompt_tokens","completion_tokens"):
        if type(usage.get(k)) is int:row[k]=usage[k]
       choices=res.get("choices",[])
       if len(choices)!=1:raise ValueError("choice_count")
       ch=choices[0];row["finish_reason"]=ch.get("finish_reason")
       row["raw_response"]=ch.get("message",{}).get("content")
       if row["response_model"]!=mid:raise ValueError("model_mismatch")
       if row["finish_reason"]!="stop":raise ValueError("finish_reason_"+str(row["finish_reason"]))
       row["decision"]=decode(row["raw_response"]);row["status"]="VERIFIED" if row["decision"]==row["expected"] else "FALSIFIED"
      except Exception as e:
       row["ms"]=row["ms"] if row["ms"] is not None else round((time.monotonic()-t)*1000)
       row["error"]=type(e).__name__+":"+str(e)[:100];rows.append(row);stopped=case+"_"+name+"_"+row["error"];break
      rows.append(row)
     if stopped:break
    if stopped:break
   if stopped:break
 out={"protocol":"r27-lab/1","iteration":"R27.003-P3","parent":"R27.003-P2","order_seed":ORDER_SEED,
  "seeds":SEEDS,"max_tokens":256,"timeout_s":20,"planned_calls":72,"attempted_rows":len(rows),
  "models":{k:v[1] for k,v in models.items()},"wall_ms":round((time.monotonic()-started)*1000),
  "cpu_ms":None,"gpu_ms":None,"peak_ram_bytes":None,"stopped":stopped,"rows":rows}
 payload=json.dumps(out,ensure_ascii=True,indent=2)+"\\n"\n target=Path.cwd()/"R27.003-P3-live.json"\n tmp=target.with_suffix(".tmp")\n tmp.write_text(payload,encoding="utf-8")\n tmp.replace(target)\n print(json.dumps({"iteration":out["iteration"],"attempted_rows":len(rows),"stopped":stopped,"wall_ms":out["wall_ms"],"archive":str(target),"archive_sha256":hashlib.sha256(payload.encode()).hexdigest()},ensure_ascii=True))
if __name__=="__main__":main()
