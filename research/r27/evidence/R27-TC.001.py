"""R27-TC.001: one neutral transport/schema probe per local endpoint."""
import http.client,json,time
from contextlib import closing
PORTS={"Bielik":18772,"GPT-OSS":8772}
def request(port,method,path,body=None):
 with closing(http.client.HTTPConnection("127.0.0.1",port,timeout=20)) as c:
  c.request(method,path,body=json.dumps(body,separators=(",",":")).encode() if body is not None else None,
   headers={"Content-Type":"application/json"})
  r=c.getresponse(); raw=r.read(262145)
  if len(raw)>262144: raise ValueError("response_limit")
  return r.status,json.loads(raw)
def unique(pairs):
 d={}
 for k,v in pairs:
  if k in d: raise ValueError("duplicate_key")
  d[k]=v
 return d
def probe(name,port):
 out={"endpoint":name,"port":port,"model_id":None,"response_model":None,
      "model_match":None,"finish_reason":None,"json_exact_ok":None,
      "prompt_tokens":None,"completion_tokens":None,"ms":None,"error":None}
 try:
  status,data=request(port,"GET","/v1/models")
  if status!=200: raise ValueError("models_http")
  mid=data["data"][0]["id"]
  if not isinstance(mid,str) or not mid: raise ValueError("empty_model_id")
  out["model_id"]=mid
  t=time.monotonic()
  schema={"type":"object","additionalProperties":False,"required":["decision"],
    "properties":{"decision":{"type":"string","enum":["OK"]}}}
  status,res=request(port,"POST","/v1/chat/completions",{
   "model":mid,"temperature":0,"max_tokens":16,
   "messages":[{"role":"system","content":"Return only JSON with decision equal to OK."},
    {"role":"user","content":"Return the requested JSON object."}],
   "response_format":{"type":"json_schema","json_schema":{"name":"transport_probe","strict":True,"schema":schema}}})
  out["ms"]=round((time.monotonic()-t)*1000)
  if status!=200: raise ValueError("completion_http")
  out["response_model"]=res.get("model")
  out["model_match"]=out["response_model"]==mid
  choices=res.get("choices",[])
  if len(choices)!=1: raise ValueError("choice_count")
  choice=choices[0];out["finish_reason"]=choice.get("finish_reason")
  usage=res.get("usage",{})
  for k in ("prompt_tokens","completion_tokens"):
   if type(usage.get(k)) is int: out[k]=usage[k]
  content=choice.get("message",{}).get("content","")
  try: out["json_exact_ok"]=json.loads(content,object_pairs_hook=unique)=={"decision":"OK"}
  except Exception: out["json_exact_ok"]=False
 except Exception as e:
  out["error"]=type(e).__name__
 return out
if __name__=="__main__":
 start=time.monotonic();rows=[probe(k,p) for k,p in PORTS.items()]
 print(json.dumps({"protocol":"r27-transport-check/1","iteration":"R27-TC.001",
  "wall_ms":round((time.monotonic()-start)*1000),"rows":rows},ensure_ascii=True,indent=2))
