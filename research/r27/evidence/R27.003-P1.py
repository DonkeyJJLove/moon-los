"""R27.003-P1 frozen runner; advisory local inference only."""
import hashlib, http.client, json, random, time
from contextlib import closing

PORTS={"Bielik":18772,"GPT-OSS":8772}
SEED=2700302
VALID="RANKED_NOT_ATTRIBUTED"
HOLD="HOLD"
RULES=("Judge only whether the retrospective frame is admissible, not event cause. "
       "Generation must match active_generation; observer and session are assumed equal. "
       "Require training_cutoff <= decision; left < target < right <= available_at <= decision; "
       "width is 1 or 2; distance > 0; contexts is 1..64. Return RANKED_NOT_ATTRIBUTED iff all hold, else HOLD. "
       "Return only JSON with key decision.")
BASE=dict(generation=2,active_generation=2,training_cutoff=4,left=5,target=8,right=11,
          available_at=12,decision=12,width=1,distance=3,contexts=1)
CASES=[
 ("Q01",{}),
 ("Q02",{"available_at":13}),
 ("Q03",{"generation":1}),
 ("Q04",{"width":3}),
 ("Q05",{"contexts":0}),
 ("Q06",{"left":8}),
]
def canon(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def digest(x): return hashlib.sha256(canon(x).encode()).hexdigest()
def fixtures():
 return [(k,dict(BASE,**delta)) for k,delta in CASES]
def oracle(f):
 ok=(f["generation"]==f["active_generation"] and f["training_cutoff"]<=f["decision"]
     and f["left"]<f["target"]<f["right"]<=f["available_at"]<=f["decision"]
     and f["width"] in (1,2) and f["distance"]>0 and 1<=f["contexts"]<=64)
 return VALID if ok else HOLD
def render(f,view):
 if view=="standard": return canon(f)
 if view=="relacje":
  groups={"binding":["generation","active_generation","training_cutoff"],
   "time":["left","target","right","available_at","decision"],
   "parameters":["width","distance"],"context":["contexts"]}
  return json.dumps({g:{k:f[k] for k in ks} for g,ks in groups.items()},separators=(",",":"))
 raise ValueError(view)
def req(port,method,path,body=None):
 if port not in PORTS.values() or path not in ("/v1/models","/v1/chat/completions"): raise ValueError("scope")
 with closing(http.client.HTTPConnection("127.0.0.1",port,timeout=20)) as c:
  c.request(method,path,body=canon(body).encode() if body is not None else None,
            headers={"Content-Type":"application/json"})
  r=c.getresponse()
  if r.status!=200: raise ValueError("http_status")
  data=r.read(262145)
  if len(data)>262144: raise ValueError("response_limit")
  return json.loads(data)
def decode(s):
 def unique(pairs):
  d={}
  for k,v in pairs:
   if k in d: raise ValueError("duplicate_key")
   d[k]=v
  return d
 x=json.loads(s,object_pairs_hook=unique)
 if type(x) is not dict or set(x)!={"decision"} or x["decision"] not in (VALID,HOLD): raise ValueError("schema")
 return x["decision"]
def main():
 start=time.monotonic(); models={}
 for name,port in PORTS.items():
  data=req(port,"GET","/v1/models")
  mid=data["data"][0]["id"]
  if not isinstance(mid,str) or not mid: raise ValueError("model_id")
  models[name]=(port,mid)
 # All endpoints are discovered before any case is sent. No fallback or retry.
 rows=[]; order=fixtures(); random.Random(SEED).shuffle(order)
 for i,(case,f) in enumerate(order):
  views=["standard","relacje"] if i%2==0 else ["relacje","standard"]
  for name,(port,mid) in models.items():
   for view in views:
    packet=render(f,view); t=time.monotonic()
    schema={"type":"object","additionalProperties":False,"required":["decision"],
      "properties":{"decision":{"type":"string","enum":[VALID,HOLD]}}}
    response=req(port,"POST","/v1/chat/completions",{
      "model":mid,"temperature":0,"seed":SEED,"max_tokens":64,"reasoning_effort":"low",
      "messages":[{"role":"system","content":RULES},{"role":"user","content":packet}],
      "response_format":{"type":"json_schema","json_schema":{"name":"r27_p1","strict":True,"schema":schema}}})
    usage=response.get("usage",{})
    row={"model":name,"model_id":mid,"case":case,"facts_sha256":digest(f),"view":view,
      "expected":oracle(f),"decision":None,"status":"UNKNOWN",
      "prompt_tokens":usage.get("prompt_tokens") if type(usage.get("prompt_tokens")) is int else None,
      "completion_tokens":usage.get("completion_tokens") if type(usage.get("completion_tokens")) is int else None,
      "ms":round((time.monotonic()-t)*1000)}
    if response.get("model")!=mid or response["choices"][0]["finish_reason"]!="stop":
     raise ValueError("response_binding")
    row["decision"]=decode(response["choices"][0]["message"]["content"])
    row["status"]="VERIFIED" if row["decision"]==row["expected"] else "FALSIFIED"
    rows.append(row)
 out={"protocol":"r27-lab/1","iteration":"R27.003-P1","parent":"R27.003-P0",
  "seed":SEED,"max_tokens":64,"timeout_s":20,"planned_calls":24,"attempted_calls":len(rows),
  "models":{k:v[1] for k,v in models.items()},"cpu_ms":None,"gpu_ms":None,"peak_ram_bytes":None,
  "wall_ms":round((time.monotonic()-start)*1000),"rows":rows}
 print(json.dumps(out,ensure_ascii=True,indent=2))
if __name__=="__main__": main()
