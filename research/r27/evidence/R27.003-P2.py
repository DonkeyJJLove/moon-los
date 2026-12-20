"""R27.003-P2 frozen model runner; local advisory inference only."""
import hashlib,http.client,json,random,time
from contextlib import closing
PORTS={"Bielik":18772,"GPT-OSS":8772};SEED=2700303;VALID="RANKED_NOT_ATTRIBUTED";HOLD="HOLD"
RULES=("Judge only admissibility of a retrospective frame. Generation equals active_generation; "
 "training_cutoff<=decision; left<target<right<=available_at<=decision; width is 1 or 2; distance>0; contexts 1..64. "
 "Return RANKED_NOT_ATTRIBUTED iff all conditions hold, otherwise HOLD. Return only JSON with key decision.")
BASE=dict(generation=2,active_generation=2,training_cutoff=4,left=5,target=8,right=11,available_at=12,decision=12,width=1,distance=3,contexts=1)
CASES=[("Q07",{"width":2}),("Q08",{"distance":0}),("Q09",{"training_cutoff":13}),("Q10",{"right":12}),("Q11",{"left":4}),("Q12",{"right":13})]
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
 start=time.monotonic();models={};rows=[];stopped=None
 for name,port in PORTS.items():
  try:
   mid=request(port,"GET","/v1/models")["data"][0]["id"]
   if not isinstance(mid,str) or not mid:raise ValueError("model_id")
   models[name]=(port,mid)
  except Exception as e:
   stopped="availability_"+name+"_"+type(e).__name__;break
 if stopped is None:
  order=fixtures();random.Random(SEED).shuffle(order)
  for i,(case,f) in enumerate(order):
   views=["standard","relacje"] if i%2==0 else ["relacje","standard"]
   for name,(port,mid) in models.items():
    for view in views:
     row={"model":name,"case":case,"facts_sha256":digest(f),"view":view,"expected":oracle(f),"decision":None,"status":"UNKNOWN","prompt_tokens":None,"completion_tokens":None,"ms":None,"error":None}
     t=time.monotonic()
     try:
      schema={"type":"object","additionalProperties":False,"required":["decision"],"properties":{"decision":{"type":"string","enum":[VALID,HOLD]}}}
      res=request(port,"POST","/v1/chat/completions",{"model":mid,"temperature":0,"seed":SEED,"max_tokens":256,"reasoning_effort":"low","messages":[{"role":"system","content":RULES},{"role":"user","content":render(f,view)}],"response_format":{"type":"json_schema","json_schema":{"name":"r27_p2","strict":True,"schema":schema}}})
      row["ms"]=round((time.monotonic()-t)*1000);u=res.get("usage",{})
      for k in ("prompt_tokens","completion_tokens"):
       if type(u.get(k)) is int:row[k]=u[k]
      if res.get("model")!=mid:raise ValueError("model_mismatch")
      ch=res["choices"][0]
      if ch.get("finish_reason")!="stop":raise ValueError("finish_reason_"+str(ch.get("finish_reason")))
      row["decision"]=decode(ch["message"]["content"]);row["status"]="VERIFIED" if row["decision"]==row["expected"] else "FALSIFIED"
     except Exception as e:
      row["ms"]=row["ms"] if row["ms"] is not None else round((time.monotonic()-t)*1000)
      row["error"]=type(e).__name__+":"+str(e)[:80];stopped=case+"_"+name+"_"+row["error"]
      rows.append(row);break
     rows.append(row)
    if stopped:break
   if stopped:break
 out={"protocol":"r27-lab/1","iteration":"R27.003-P2","parent":"R27.003-P0","seed":SEED,"max_tokens":256,"timeout_s":20,"planned_calls":24,"accepted_or_unknown_rows":len(rows),"models":{k:v[1] for k,v in models.items()},"wall_ms":round((time.monotonic()-start)*1000),"cpu_ms":None,"gpu_ms":None,"peak_ram_bytes":None,"stopped":stopped,"rows":rows}
 print(json.dumps(out,ensure_ascii=True,indent=2))
if __name__=="__main__":main()
