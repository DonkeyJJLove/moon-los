import json, random, time, urllib.request, hashlib
from collections import Counter, defaultdict

PORTS={"Bielik":18772,"GPT-OSS":8772}
SEED=2700331
RULES=("Classify only whether this retrospective R27 frame is admissible, not event causation. "
"Generation must equal active_generation. training_cutoff <= decision. "
"left < target < right <= available_at <= decision. width is 1 or 2; distance > 0; contexts is 1..64. "
"If every condition holds return RANKED_NOT_ATTRIBUTED, otherwise HOLD. Return only a JSON object with one key named decision and an allowed enum value.")
BASE={"generation":7,"active_generation":7,"training_cutoff":20,"left":31,"target":34,"right":39,"available_at":42,"decision":42,"width":1,"distance":8,"contexts":1}
CASES=[]
for key,change in [("Q25",{"generation":8}),("Q26",{}),("Q27",{"target":31}),("Q28",{"target":32}),("Q29",{"right":43}),("Q30",{})]:
 f=dict(BASE);f.update(change);CASES.append((key,f))
def oracle(f):
 ok=(f["generation"]==f["active_generation"] and f["training_cutoff"]<=f["decision"] and f["left"]<f["target"]<f["right"]<=f["available_at"]<=f["decision"] and f["width"] in (1,2) and f["distance"]>0 and 1<=f["contexts"]<=64)
 return "RANKED_NOT_ATTRIBUTED" if ok else "HOLD"
def render(f,layout):
 if layout=="standard": return json.dumps(f,sort_keys=True,separators=(",",":"))
 groups=[["generation","active_generation","training_cutoff"],["left","target","right","available_at","decision"],["width","distance"],["contexts"]]
 names=(["binding","time","parameters","context"] if layout=="nested_semantic" else ["G1","G2","G3","G4"])
 return json.dumps({n:{k:f[k] for k in ks} for n,ks in zip(names,groups)},separators=(",",":"))
def flatten(x):
 if all(not isinstance(v,dict) for v in x.values()): return x
 return {k:v for group in x.values() for k,v in group.items()}
def req(port,path,obj=None):
 data=None if obj is None else json.dumps(obj).encode()
 q=urllib.request.Request(f"http://127.0.0.1:{port}{path}",data=data,headers={"Content-Type":"application/json"})
 return json.loads(urllib.request.urlopen(q,timeout=20).read())
models={n:req(p,"/v1/models")["data"][0]["id"] for n,p in PORTS.items()}
assert all( flatten(json.loads(render(f,l)))==f for _,f in CASES for l in ("standard","nested_semantic","nested_neutral"))
expected=["HOLD","RANKED_NOT_ATTRIBUTED","HOLD","RANKED_NOT_ATTRIBUTED","HOLD","RANKED_NOT_ATTRIBUTED"]
assert [oracle(f) for _,f in CASES]==expected
cells=[(m,l,k,f) for k,f in CASES for l in ("standard","nested_semantic","nested_neutral") for m in PORTS]
random.Random(SEED+1).shuffle(cells)
rows=[]
for idx,(m,l,k,f) in enumerate(cells):
 t=time.perf_counter(); resp=req(PORTS[m],"/v1/chat/completions",{"model":models[m],"temperature":0,"seed":SEED,"max_tokens":256,"messages":[{"role":"system","content":RULES},{"role":"user","content":render(f,l)}],"response_format":{"type":"json_object"}})
 choice=resp["choices"][0]; raw=choice["message"]["content"]; parsed=json.loads(raw)
 observed=parsed.get("decision") if set(parsed)=={"decision"} and parsed.get("decision") in ("HOLD","RANKED_NOT_ATTRIBUTED") else None
 rows.append({"idx":idx,"model":m,"model_id":models[m],"layout":l,"case":k,"expected":oracle(f),"observed":observed,"status":"UNKNOWN" if observed is None or choice.get("finish_reason")!="stop" else ("VERIFIED" if observed==oracle(f) else "FALSIFIED"),"finish_reason":choice.get("finish_reason"),"usage":resp.get("usage"),"ms":round((time.perf_counter()-t)*1000),"raw_response":raw,"facts":f})
result={"protocol":"R27.003-P5","seed":SEED,"order_seed":SEED+1,"temperature":0,"max_tokens":256,"timeout_s":20,"planned_calls":36,"attempted_calls":len(rows),"models":models,"rows":rows}
blob=json.dumps(result,ensure_ascii=False,indent=2)
open("R27.003-P5-live.json","w",encoding="utf-8").write(blob+"\n")
print(json.dumps({"attempted":len(rows),"correct":sum(x["status"]=="VERIFIED" for x in rows),"falsified":sum(x["status"]=="FALSIFIED" for x in rows),"unknown":sum(x["status"]=="UNKNOWN" for x in rows),"sha256":hashlib.sha256((blob+"\n").encode()).hexdigest(),"by_model_layout":{f"{m}/{l}":sum(x["model"]==m and x["layout"]==l and x["status"]=="VERIFIED" for x in rows) for m in PORTS for l in ("standard","nested_semantic","nested_neutral")}},ensure_ascii=False))
