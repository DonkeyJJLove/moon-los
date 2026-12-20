"""R27.003-P9: paired flat/nested layout experiment; local models only."""
import argparse, hashlib, http.client, json, os, random, time
from contextlib import closing
from pathlib import Path

PORTS={"Bielik":18772,"GPT-OSS":8772}
VALID="RANKED_NOT_ATTRIBUTED"; HOLD="HOLD"
SEED=2700338; ORDER_SEED=2700339; MAX_TOKENS=512; TIMEOUT=20
RULES=("Classify only whether this retrospective R27 frame is admissible, not event causation. "
       "Generation must equal active_generation. training_cutoff <= decision. "
       "left < target < right <= available_at <= decision. width is 1 or 2; distance > 0; contexts is 1..64. "
       "If all conditions hold return RANKED_NOT_ATTRIBUTED, otherwise HOLD. "
       "Return one JSON object with exactly key decision and an allowed enum value.")

class ProtocolFailure(Exception):
    def __init__(self,kind,raw=None,status_code=None):
        super().__init__(kind); self.kind=kind; self.raw=raw; self.status_code=status_code

def fixtures():
    return [
      ("Q49",dict(generation=24,active_generation=24,training_cutoff=81,left=104,target=111,right=125,available_at=124,decision=124,width=1,distance=14,contexts=7)),
      ("Q50",dict(generation=24,active_generation=24,training_cutoff=81,left=104,target=111,right=124,available_at=124,decision=124,width=1,distance=14,contexts=7)),
      ("Q51",dict(generation=25,active_generation=25,training_cutoff=82,left=105,target=112,right=127,available_at=125,decision=125,width=2,distance=15,contexts=8)),
      ("Q52",dict(generation=25,active_generation=25,training_cutoff=82,left=105,target=112,right=125,available_at=125,decision=125,width=2,distance=15,contexts=8)),
      ("Q53",dict(generation=26,active_generation=26,training_cutoff=83,left=106,target=113,right=128,available_at=129,decision=130,width=1,distance=16,contexts=9)),
      ("Q54",dict(generation=26,active_generation=26,training_cutoff=83,left=106,target=113,right=130,available_at=129,decision=130,width=1,distance=16,contexts=9)),
      ("Q55",dict(generation=27,active_generation=27,training_cutoff=84,left=107,target=114,right=131,available_at=130,decision=130,width=2,distance=17,contexts=10)),
      ("Q56",dict(generation=27,active_generation=27,training_cutoff=84,left=107,target=114,right=130,available_at=130,decision=130,width=2,distance=17,contexts=10)),
    ]

def oracle(f):
    ok=(f["generation"]==f["active_generation"] and f["training_cutoff"]<=f["decision"]
        and f["left"]<f["target"]<f["right"]<=f["available_at"]<=f["decision"]
        and f["width"] in (1,2) and f["distance"]>0 and 1<=f["contexts"]<=64)
    return VALID if ok else HOLD

def kernel_oracle(f):
    import sys
    lab=Path(__file__).resolve().parents[1]
    if str(lab) not in sys.path: sys.path.insert(0,str(lab))
    import laboratorium
    mapping={"generation":"generacja","active_generation":"aktywna_generacja",
             "training_cutoff":"granica_uczenia","left":"lewy","target":"cel",
             "right":"prawy","available_at":"dostępność","decision":"decyzja",
             "width":"szerokość","distance":"odległość","contexts":"konteksty"}
    return laboratorium.oracle({mapping[k]:v for k,v in f.items()})

def packet(f,view):
    if view=="flat": obj=f
    elif view=="nested":
        groups=(("generation","active_generation","training_cutoff"),
                ("left","target","right","available_at","decision"),
                ("width","distance"),("contexts",))
        obj={g:{k:f[k] for k in ks} for g,ks in zip(("G1","G2","G3","G4"),groups)}
    else: raise ValueError("unknown_view")
    return json.dumps(obj,separators=(",",":"),sort_keys=True)

def digest(f):
    b=json.dumps(f,sort_keys=True,separators=(",",":")).encode()
    return hashlib.sha256(b).hexdigest()

def validate():
    rows=fixtures()
    if [oracle(f) for _,f in rows] != [HOLD,VALID,HOLD,VALID,VALID,HOLD,HOLD,VALID]:
        raise ValueError("preregistered_oracle_mismatch")
    for _,f in rows:
        if oracle(f)!=kernel_oracle(f): raise ValueError("kernel_oracle_mismatch")
        flat=json.loads(packet(f,"flat"))
        nested=json.loads(packet(f,"nested"))
        def flatten(x):
            return {k:v for group in x.values() for k,v in group.items()} if any(isinstance(v,dict) for v in x.values()) else x
        if flat!=f or flatten(nested)!=f: raise ValueError("layout_fact_mismatch")
    return rows

def atomic(path,obj):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_name(p.name+".tmp")
    t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    os.replace(t,p)

def request(port,path,body=None):
    if port not in PORTS.values() or path not in ("/v1/models","/v1/chat/completions"):
        raise ValueError("endpoint_out_of_scope")
    payload=None if body is None else json.dumps(body,separators=(",",":")).encode()
    try:
        with closing(http.client.HTTPConnection("127.0.0.1",port,timeout=TIMEOUT)) as c:
            c.request("GET" if body is None else "POST",path,body=payload,headers={"Content-Type":"application/json"})
            res=c.getresponse(); raw=res.read(262145)
            if len(raw)>262144: raise ProtocolFailure("response_too_large",raw[:1024],res.status)
            if res.status!=200: raise ProtocolFailure("http_status",raw[:2000],res.status)
    except ProtocolFailure: raise
    except Exception as e: raise ProtocolFailure(type(e).__name__) from None
    try: return json.loads(raw)
    except Exception: raise ProtocolFailure("invalid_json_envelope",raw[:2000],res.status) from None

def schema():
    return {"type":"object","additionalProperties":False,"required":["decision"],
            "properties":{"decision":{"type":"string","enum":[HOLD,VALID]}}}

def invoke(port,model,text):
    body={"model":model,"temperature":0,"seed":SEED,"max_tokens":MAX_TOKENS,
          "messages":[{"role":"system","content":RULES},{"role":"user","content":text}],
          "response_format":{"type":"json_schema","json_schema":{"name":"r27_decision","strict":True,"schema":schema()}}}
    start=time.perf_counter(); env=request(port,"/v1/chat/completions",body); ms=round((time.perf_counter()-start)*1000)
    choices=env.get("choices")
    if env.get("model")!=model or type(choices) is not list or len(choices)!=1:
        raise ProtocolFailure("response_binding",json.dumps(env,ensure_ascii=False)[:5000])
    ch=choices[0]; msg=ch.get("message") or {}; finish=ch.get("finish_reason"); content=msg.get("content")
    raw=json.dumps(env,ensure_ascii=False)
    out={"finish_reason":finish,"usage":env.get("usage"),"ms":ms,"raw_response":raw,"response_model":env.get("model")}
    if finish=="length": out.update(completion_status="INCOMPLETE",observed=None); return out
    if finish!="stop" or not isinstance(content,str): raise ProtocolFailure("response_finish",raw[:5000])
    try: obj=json.loads(content)
    except Exception: raise ProtocolFailure("schema_json",raw[:5000]) from None
    if type(obj) is not dict or set(obj)!={"decision"} or obj["decision"] not in (HOLD,VALID):
        raise ProtocolFailure("schema_decision",raw[:5000])
    out.update(completion_status="COMPLETE",observed=obj["decision"]); return out

def transport_check(outpath):
    a={"iteration":"R27.003-P9","mode":"transport-check","planned_calls":2,"rows":[],"status":"RUNNING"}
    atomic(outpath,a)
    for name,port in PORTS.items():
        row={"model":name,"status":"UNKNOWN"}; a["rows"].append(row)
        try:
            mdata=request(port,"/v1/models"); models=mdata.get("data")
            if type(models) is not list or not models or type(models[0].get("id")) is not str: raise ProtocolFailure("model_binding")
            model=models[0]["id"]
            r=invoke(port,model,'{"probe":"transport"}')
            if r["completion_status"]!="COMPLETE" or r["observed"]!=HOLD: raise ProtocolFailure("transport_contract",r.get("raw_response"))
            row.update(model_id=model,status="VERIFIED",finish_reason=r["finish_reason"],ms=r["ms"],usage=r.get("usage"))
        except ProtocolFailure as e:
            row.update(status="UNKNOWN",error_type=e.kind,status_code=e.status_code); a.update(status="UNKNOWN",stop_reason=e.kind); atomic(outpath,a); return a
        atomic(outpath,a)
    a["status"]="VERIFIED"; atomic(outpath,a); return a

def live_run(transport_path,outpath):
    t=json.loads(Path(transport_path).read_text(encoding="utf-8"))
    if t.get("iteration")!="R27.003-P9" or t.get("mode")!="transport-check" or t.get("status")!="VERIFIED":
        raise ValueError("transport_preflight_not_verified")
    ids={r["model"]:r["model_id"] for r in t["rows"]}
    if set(ids)!=set(PORTS): raise ValueError("transport_model_set_mismatch")
    fs=validate(); cells=[(m,k,f,v) for k,f in fs for v in ("flat","nested") for m in PORTS]
    random.Random(ORDER_SEED).shuffle(cells)
    a={"iteration":"R27.003-P9","mode":"live","seed":SEED,"order_seed":ORDER_SEED,
       "max_tokens":MAX_TOKENS,"temperature":0,"planned_calls":32,"attempted_calls":0,"rows":[],
       "status":"RUNNING","transport_archive":Path(transport_path).name,
       "cpu_process_ms":None,"wall_ms":None,"gpu_ms":None,"peak_ram_bytes":None}
    atomic(outpath,a); c0=time.process_time(); w0=time.perf_counter()
    for i,(m,k,f,v) in enumerate(cells):
        row={"index":i,"model":m,"model_id":ids[m],"case":k,"view":v,"facts":f,
             "facts_sha256":digest(f),"expected":oracle(f),"packet":packet(f,v),"status":"UNKNOWN"}
        try: r=invoke(PORTS[m],ids[m],row["packet"])
        except ProtocolFailure as e:
            row.update(status="UNKNOWN",error_type=e.kind,status_code=e.status_code,raw_response=e.raw)
            a["rows"].append(row); a["attempted_calls"]+=1
            a.update(status="UNKNOWN",stop_reason=e.kind,cpu_process_ms=round((time.process_time()-c0)*1000),wall_ms=round((time.perf_counter()-w0)*1000))
            atomic(outpath,a); return a
        row.update(r)
        row["status"]="PARTIAL" if r["completion_status"]=="INCOMPLETE" else ("VERIFIED" if r["observed"]==row["expected"] else "FALSIFIED")
        a["rows"].append(row); a["attempted_calls"]+=1; atomic(outpath,a)
    a["status"]="PARTIAL" if any(r["status"]=="PARTIAL" for r in a["rows"]) else ("FALSIFIED" if any(r["status"]=="FALSIFIED" for r in a["rows"]) else "VERIFIED")
    a["cpu_process_ms"]=round((time.process_time()-c0)*1000); a["wall_ms"]=round((time.perf_counter()-w0)*1000)
    summary={}
    for m in PORTS:
        group=[r for r in a["rows"] if r["model"]==m]
        summary[m]={}
        for v in ("flat","nested"):
            rr=[r for r in group if r["view"]==v]; complete=[r for r in rr if r.get("completion_status")=="COMPLETE"]
            invalid=[r for r in complete if r["expected"]==HOLD]; valid=[r for r in complete if r["expected"]==VALID]
            summary[m][v]={"planned":len(rr),"complete":len(complete),"correct":sum(r["status"]=="VERIFIED" for r in complete),
              "false_accept_invalid":sum(r["expected"]==HOLD and r.get("observed")==VALID for r in invalid),
              "false_hold_valid":sum(r["expected"]==VALID and r.get("observed")==HOLD for r in valid)}
    a["summary"]=summary; atomic(outpath,a); return a

def main():
    p=argparse.ArgumentParser(); p.add_argument("--mode",choices=("oracle-only","transport-check","live"),required=True)
    p.add_argument("--transport-archive",default="R27.003-P9-transport.json"); p.add_argument("--output",default="R27.003-P9-live.json")
    x=p.parse_args()
    if x.mode=="oracle-only":
        fs=validate(); print(json.dumps({"mode":x.mode,"fixtures":len(fs),"kernel_match":True,"network_calls":0})); return 0
    a=transport_check(x.output) if x.mode=="transport-check" else live_run(x.transport_archive,x.output)
    print(json.dumps({"mode":x.mode,"status":a["status"],"attempted":a.get("attempted_calls",len(a.get("rows",[]))),"stop_reason":a.get("stop_reason")}))
    return 0 if a["status"] in ("VERIFIED","PARTIAL","FALSIFIED") else 2
if __name__=="__main__": raise SystemExit(main())
