"""R27.003-P10: preregistered paired representation replication."""
import argparse,hashlib,http.client,json,os,random,time,sys
from contextlib import closing
from pathlib import Path

PORTS={"Bielik":18772,"GPT-OSS":8772}; VALID="RANKED_NOT_ATTRIBUTED"; HOLD="HOLD"
SEED=2700340; ORDER_SEED=2700341; MAX_TOKENS=512; TIMEOUT=20
RULES=("Classify only whether this retrospective R27 frame is admissible, not event causation. "
"Generation must equal active_generation. training_cutoff <= decision. "
"left < target < right <= available_at <= decision. width is 1 or 2; distance > 0; contexts is 1..64. "
"If all conditions hold return RANKED_NOT_ATTRIBUTED, otherwise HOLD. "
"Return one JSON object with exactly key decision and an allowed enum value.")

def fixtures():
    return [
("Q57",dict(generation=28,active_generation=28,training_cutoff=85,left=108,target=115,right=137,available_at=136,decision=136,width=1,distance=18,contexts=11)),
("Q58",dict(generation=28,active_generation=28,training_cutoff=85,left=108,target=115,right=136,available_at=136,decision=136,width=1,distance=18,contexts=11)),
("Q59",dict(generation=29,active_generation=29,training_cutoff=87,left=110,target=117,right=141,available_at=140,decision=140,width=2,distance=19,contexts=12)),
("Q60",dict(generation=29,active_generation=29,training_cutoff=87,left=110,target=117,right=140,available_at=140,decision=140,width=2,distance=19,contexts=12)),
("Q61",dict(generation=30,active_generation=30,training_cutoff=89,left=112,target=119,right=144,available_at=145,decision=146,width=1,distance=20,contexts=13)),
("Q62",dict(generation=30,active_generation=30,training_cutoff=89,left=112,target=119,right=146,available_at=145,decision=146,width=1,distance=20,contexts=13)),
("Q63",dict(generation=31,active_generation=31,training_cutoff=91,left=114,target=121,right=147,available_at=147,decision=148,width=2,distance=21,contexts=14)),
("Q64",dict(generation=31,active_generation=31,training_cutoff=91,left=114,target=121,right=149,available_at=148,decision=149,width=2,distance=21,contexts=14)),
("Q65",dict(generation=32,active_generation=32,training_cutoff=93,left=116,target=123,right=155,available_at=154,decision=155,width=1,distance=22,contexts=15)),
("Q66",dict(generation=32,active_generation=32,training_cutoff=93,left=116,target=123,right=154,available_at=154,decision=155,width=1,distance=22,contexts=15)),
("Q67",dict(generation=33,active_generation=33,training_cutoff=95,left=118,target=125,right=161,available_at=160,decision=160,width=2,distance=23,contexts=16)),
("Q68",dict(generation=33,active_generation=33,training_cutoff=95,left=118,target=125,right=160,available_at=160,decision=160,width=2,distance=23,contexts=16)),
    ]
def oracle(f):
    ok=(f["generation"]==f["active_generation"] and f["training_cutoff"]<=f["decision"]
    and f["left"]<f["target"]<f["right"]<=f["available_at"]<=f["decision"]
    and f["width"] in (1,2) and f["distance"]>0 and 1<=f["contexts"]<=64)
    return VALID if ok else HOLD
def kernel_oracle(f):
    lab=Path(__file__).resolve().parents[1]
    if str(lab) not in sys.path:sys.path.insert(0,str(lab))
    import laboratorium
    m={"generation":"generacja","active_generation":"aktywna_generacja","training_cutoff":"granica_uczenia","left":"lewy","target":"cel","right":"prawy","available_at":"dostępność","decision":"decyzja","width":"szerokość","distance":"odległość","contexts":"konteksty"}
    return laboratorium.oracle({m[k]:v for k,v in f.items()})
def packet(f,view):
    if view=="flat":obj=f
    elif view=="nested":
        groups=(("generation","active_generation","training_cutoff"),("left","target","right","available_at","decision"),("width","distance"),("contexts",))
        obj={g:{k:f[k] for k in ks} for g,ks in zip(("G1","G2","G3","G4"),groups)}
    else:raise ValueError("unknown_view")
    return json.dumps(obj,separators=(",",":"),sort_keys=True)
def flatten(x):
    return {k:v for group in x.values() for k,v in group.items()} if any(isinstance(v,dict) for v in x.values()) else x
def validate():
    rows=fixtures(); expected=[HOLD,VALID,HOLD,VALID,VALID,HOLD,VALID,HOLD,HOLD,VALID,HOLD,VALID]
    if [oracle(f) for _,f in rows]!=expected:raise ValueError("oracle_fixture_mismatch")
    for _,f in rows:
        if oracle(f)!=kernel_oracle(f):raise ValueError("kernel_oracle_mismatch")
        if flatten(json.loads(packet(f,"flat")))!=f or flatten(json.loads(packet(f,"nested")))!=f:raise ValueError("layout_fact_mismatch")
    return rows
def sha(data):return hashlib.sha256(data).hexdigest()
def atomic(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+".tmp")
    t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");os.replace(t,p)
class ProtocolFailure(Exception):
    def __init__(self,kind,raw=None,status_code=None):super().__init__(kind);self.kind=kind;self.raw=raw;self.status_code=status_code
def request(port,path,body=None):
    if port not in PORTS.values() or path not in ("/v1/models","/v1/chat/completions"):raise ValueError("endpoint_out_of_scope")
    payload=None if body is None else json.dumps(body,separators=(",",":")).encode()
    try:
        with closing(http.client.HTTPConnection("127.0.0.1",port,timeout=TIMEOUT)) as c:
            c.request("GET" if body is None else "POST",path,body=payload,headers={"Content-Type":"application/json"})
            res=c.getresponse();raw=res.read(262145)
            if len(raw)>262144:raise ProtocolFailure("response_too_large",raw[:1024],res.status)
            if res.status!=200:raise ProtocolFailure("http_status",raw[:2000],res.status)
    except ProtocolFailure:raise
    except Exception as e:raise ProtocolFailure(type(e).__name__) from None
    try:return json.loads(raw)
    except Exception:raise ProtocolFailure("invalid_json_envelope",raw[:2000],res.status) from None
def invoke(port,model,text):
    schema={"type":"object","additionalProperties":False,"required":["decision"],"properties":{"decision":{"type":"string","enum":[HOLD,VALID]}}}
    body={"model":model,"temperature":0,"seed":SEED,"max_tokens":MAX_TOKENS,"messages":[{"role":"system","content":RULES},{"role":"user","content":text}],"response_format":{"type":"json_schema","json_schema":{"name":"r27_decision","strict":True,"schema":schema}}}
    start=time.perf_counter();env=request(port,"/v1/chat/completions",body);ms=round((time.perf_counter()-start)*1000)
    chs=env.get("choices")
    if env.get("model")!=model or type(chs)is not list or len(chs)!=1:raise ProtocolFailure("response_binding",json.dumps(env,ensure_ascii=False)[:5000])
    ch=chs[0];finish=ch.get("finish_reason");content=(ch.get("message") or {}).get("content");raw=json.dumps(env,ensure_ascii=False)
    out={"finish_reason":finish,"usage":env.get("usage"),"ms":ms,"raw_response":raw,"response_model":env.get("model")}
    if finish=="length":out.update(completion_status="INCOMPLETE",observed=None);return out
    if finish!="stop" or not isinstance(content,str):raise ProtocolFailure("response_finish",raw[:5000])
    try:obj=json.loads(content)
    except Exception:raise ProtocolFailure("schema_json",raw[:5000]) from None
    if type(obj)is not dict or set(obj)!={"decision"} or obj["decision"]not in (HOLD,VALID):raise ProtocolFailure("schema_decision",raw[:5000])
    out.update(completion_status="COMPLETE",observed=obj["decision"]);return out
def transport_check(out):
    a={"iteration":"R27.003-P10","mode":"transport-check","rows":[],"status":"RUNNING"};atomic(out,a)
    for name,port in PORTS.items():
        row={"model":name,"status":"UNKNOWN"};a["rows"].append(row)
        try:
            d=request(port,"/v1/models");items=d.get("data")
            if type(items)is not list or not items or type(items[0].get("id"))is not str:raise ProtocolFailure("model_binding")
            mid=items[0]["id"];r=invoke(port,mid,'{"probe":"transport"}')
            if r["completion_status"]!="COMPLETE" or r["observed"]!=HOLD:raise ProtocolFailure("transport_contract",r.get("raw_response"))
            row.update(status="VERIFIED",model_id=mid,finish_reason=r["finish_reason"],ms=r["ms"],usage=r.get("usage"))
        except ProtocolFailure as e:
            row.update(status="UNKNOWN",error_type=e.kind,status_code=e.status_code);a.update(status="UNKNOWN",stop_reason=e.kind);atomic(out,a);return a
        atomic(out,a)
    a["status"]="VERIFIED";atomic(out,a);return a
def live_run(tp,out):
    t=json.loads(Path(tp).read_text(encoding="utf-8"))
    if t.get("iteration")!="R27.003-P10" or t.get("mode")!="transport-check" or t.get("status")!="VERIFIED":raise ValueError("transport_preflight_not_verified")
    ids={r["model"]:r["model_id"] for r in t["rows"]}
    if set(ids)!=set(PORTS):raise ValueError("transport_model_set_mismatch")
    fs=validate();cells=[(m,k,f,v) for k,f in fs for v in ("flat","nested") for m in PORTS];random.Random(ORDER_SEED).shuffle(cells)
    a={"iteration":"R27.003-P10","mode":"live","seed":SEED,"order_seed":ORDER_SEED,"temperature":0,"max_tokens":MAX_TOKENS,"planned_calls":48,"attempted_calls":0,"rows":[],"status":"RUNNING","transport_archive":Path(tp).name,"cpu_process_ms":None,"wall_ms":None,"gpu_ms":None,"peak_ram_bytes":None}
    atomic(out,a);c0=time.process_time();w0=time.perf_counter()
    for i,(m,k,f,v) in enumerate(cells):
        p=packet(f,v);pb=p.encode("utf-8")
        row={"index":i,"model":m,"model_id":ids[m],"case":k,"view":v,"facts":f,"facts_sha256":sha(json.dumps(f,sort_keys=True,separators=(",",":")).encode()),"packet_sha256":sha(pb),"packet_bytes":len(pb),"expected":oracle(f),"packet":p,"status":"UNKNOWN"}
        try:r=invoke(PORTS[m],ids[m],p)
        except ProtocolFailure as e:
            row.update(status="UNKNOWN",error_type=e.kind,status_code=e.status_code,raw_response=e.raw);a["rows"].append(row);a["attempted_calls"]+=1;a.update(status="UNKNOWN",stop_reason=e.kind,cpu_process_ms=round((time.process_time()-c0)*1000),wall_ms=round((time.perf_counter()-w0)*1000));atomic(out,a);return a
        row.update(r);row["status"]="PARTIAL" if r["completion_status"]=="INCOMPLETE" else ("VERIFIED" if r["observed"]==row["expected"] else "FALSIFIED")
        a["rows"].append(row);a["attempted_calls"]+=1;atomic(out,a)
    a["status"]="PARTIAL" if any(r["status"]=="PARTIAL" for r in a["rows"]) else ("FALSIFIED" if any(r["status"]=="FALSIFIED" for r in a["rows"]) else "VERIFIED")
    a["cpu_process_ms"]=round((time.process_time()-c0)*1000);a["wall_ms"]=round((time.perf_counter()-w0)*1000)
    a["summary"]={}
    for m in PORTS:
        a["summary"][m]={}
        for v in ("flat","nested"):
            rr=[r for r in a["rows"] if r["model"]==m and r["view"]==v];cc=[r for r in rr if r.get("completion_status")=="COMPLETE"]
            a["summary"][m][v]={"planned":len(rr),"complete":len(cc),"correct":sum(r["status"]=="VERIFIED" for r in cc),"false_accept_invalid":sum(r["expected"]==HOLD and r.get("observed")==VALID for r in cc),"false_hold_valid":sum(r["expected"]==VALID and r.get("observed")==HOLD for r in cc),"prompt_tokens":sum((r.get("usage") or {}).get("prompt_tokens",0) for r in rr),"completion_tokens":sum((r.get("usage") or {}).get("completion_tokens",0) for r in rr)}
    b=a["summary"].get("Bielik",{});bf=b.get("flat",{});bn=b.get("nested",{})
    fa_delta=bf.get("false_accept_invalid",0)-bn.get("false_accept_invalid",0)
    fh_delta=bn.get("false_hold_valid",0)-bf.get("false_hold_valid",0)
    a["H1"]={"false_accept_reduction_nested":fa_delta,"false_hold_increase_nested":fh_delta,"status":"VERIFIED" if fa_delta>=2 and fh_delta>=2 else "PARTIAL" if fa_delta>=2 or fh_delta>=2 else "FALSIFIED"}
    atomic(out,a);return a
def main():
    p=argparse.ArgumentParser();p.add_argument("--mode",choices=("oracle-only","transport-check","live"),required=True);p.add_argument("--transport-archive",default="R27.003-P10-transport.json");p.add_argument("--output",default="R27.003-P10-live.json");x=p.parse_args()
    if x.mode=="oracle-only":
        fs=validate();print(json.dumps({"mode":x.mode,"fixtures":len(fs),"kernel_match":True,"network_calls":0}));return 0
    a=transport_check(x.output) if x.mode=="transport-check" else live_run(x.transport_archive,x.output)
    print(json.dumps({"mode":x.mode,"status":a["status"],"attempted":a.get("attempted_calls",len(a.get("rows",[]))),"stop_reason":a.get("stop_reason"),"H1":a.get("H1")}))
    return 0 if a["status"] in ("VERIFIED","PARTIAL","FALSIFIED") else 2
if __name__=="__main__":raise SystemExit(main())
