"""R27.003-P13: preregistered three-order replication."""
import argparse, importlib.util, json, os, random, time
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("r27_p12_base",HERE/"R27.003-P12-runner.py")
P12=importlib.util.module_from_spec(spec); spec.loader.exec_module(P12)
P11=P12.P11; PORTS=P12.PORTS; VALID=P12.VALID; HOLD=P12.HOLD
SEED=2700342; ORDER_SEED=2700345; MAX_TOKENS=512
ORDERS=("canonical","reverse","middle"); GROUPS=("flat","nested")
MIDDLE=("left","generation","target","active_generation","right","width","training_cutoff","available_at","contexts","decision","distance")
GROUP_MIDDLE=("G2","G1","G4","G3")
CONDITIONS=tuple((g,o) for g in GROUPS for o in ORDERS)

def fixtures():
    out=[]
    for j in range(10):
        g=74+j; left=550+2*j; avail=left+12
        common={"generation":g,"active_generation":g,"training_cutoff":300+j,
                "left":left,"target":left+5,"available_at":avail,"decision":avail+1,
                "width":1 if j%2==0 else 2,"distance":45+j,"contexts":37+j}
        out.append((f"Q{109+2*j}",dict(common,right=avail+1)))
        out.append((f"Q{110+2*j}",dict(common,right=avail)))
    return out

def oracle(f):
    ok=(f["generation"]==f["active_generation"] and f["training_cutoff"]<=f["decision"]
        and f["left"]<f["target"]<f["right"]<=f["available_at"]<=f["decision"]
        and f["width"] in (1,2) and f["distance"]>0 and 1<=f["contexts"]<=64)
    return VALID if ok else HOLD

def packet(f,grouping,order):
    if order=="canonical": keys=list(f)
    elif order=="reverse": keys=list(reversed(list(f)))
    elif order=="middle": keys=list(MIDDLE)
    else: raise ValueError("unknown_order")
    if grouping=="flat": obj={k:f[k] for k in keys}
    elif grouping=="nested":
        groups={"G1":{"generation","active_generation","training_cutoff"},
                "G2":{"left","target","right","available_at","decision"},
                "G3":{"width","distance"},"G4":{"contexts"}}
        gorder=list(groups)
        if order=="reverse": gorder.reverse()
        elif order=="middle": gorder=list(GROUP_MIDDLE)
        vals=[]
        for g in gorder:
            ordered=[k for k in keys if k in groups[g]]
            vals.append((g,{k:f[k] for k in ordered}))
        obj=dict(vals)
    else: raise ValueError("unknown_grouping")
    return json.dumps(obj,separators=(",",":"),sort_keys=False)

def flatten(obj):
    if any(isinstance(v,dict) for v in obj.values()):
        return {k:v for group in obj.values() for k,v in group.items()}
    return obj

def validate():
    fs=fixtures()
    if len(fs)!=20 or sum(oracle(f)==HOLD for _,f in fs)!=10: raise ValueError("fixture_counts")
    for _,f in fs:
        if oracle(f)!=P11.kernel_oracle(f): raise ValueError("kernel_oracle_mismatch")
        for g,o in CONDITIONS:
            if flatten(json.loads(packet(f,g,o)))!=f: raise ValueError("semantic_equivalence")
    return fs

def atomic(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+".tmp")
    t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");os.replace(t,p)

def preflight(out):
    a={"iteration":"R27.003-P13","mode":"transport-check","rows":[],"status":"RUNNING"};atomic(out,a)
    for model,port in PORTS.items():
        row={"model":model,"status":"UNKNOWN"};a["rows"].append(row)
        try:
            d=P11.request(port,"/v1/models");data=d.get("data")
            if type(data)is not list or not data or type(data[0].get("id"))is not str:raise P11.ProtocolFailure("model_binding")
            mid=data[0]["id"];r=P11.invoke(port,mid,'{"probe":"transport"}');n=P11.token_count(port,"{}")
            if r["completion_status"]!="COMPLETE" or r["observed"]!=HOLD or n<1:raise P11.ProtocolFailure("transport_contract")
            row.update(status="VERIFIED",model_id=mid,tokenizer_verified=True)
        except P11.ProtocolFailure as e:
            row.update(error_type=e.kind,status_code=e.status_code);a.update(status="UNKNOWN",stop_reason=e.kind);atomic(out,a);return a
        atomic(out,a)
    a["status"]="VERIFIED";atomic(out,a);return a

def paired(rows):
    by={(r["model"],r["case"],r["grouping"],r["order"]):r.get("observed") for r in rows}
    out={}
    for m in PORTS:
        nested={}
        for order in ORDERS[1:]:
            nested[order]=sum(by[(m,k,"nested","canonical")]!=by[(m,k,"nested",order)] for k,_ in fixtures())
        flat={}
        for order in ORDERS[1:]:
            flat[order]=sum(by[(m,k,"flat","canonical")]!=by[(m,k,"flat",order)] for k,_ in fixtures())
        grouping={o:sum(by[(m,k,"flat",o)]!=by[(m,k,"nested",o)] for k,_ in fixtures()) for o in ORDERS}
        out[m]={"nested_canonical_vs_other_order":nested,"flat_canonical_vs_other_order":flat,"flat_vs_nested_by_order":grouping}
    b=out["Bielik"]
    b["H1"]={"nested_canonical_vs_reverse":b["nested_canonical_vs_other_order"]["reverse"],
             "nested_canonical_vs_middle":b["nested_canonical_vs_other_order"]["middle"],
             "flat_order_max":max(b["flat_canonical_vs_other_order"].values()),
             "status":"VERIFIED" if b["nested_canonical_vs_other_order"]["reverse"]>=3 and b["nested_canonical_vs_other_order"]["middle"]>=3 and max(b["flat_canonical_vs_other_order"].values())<3 else
                      "PARTIAL" if b["nested_canonical_vs_other_order"]["reverse"]>=3 or b["nested_canonical_vs_other_order"]["middle"]>=3 else "FALSIFIED"}
    return out

def live(transport_path,out_path):
    tr=json.loads(Path(transport_path).read_text(encoding="utf-8"))
    if tr.get("iteration")!="R27.003-P13" or tr.get("mode")!="transport-check" or tr.get("status")!="VERIFIED":raise ValueError("transport_preflight_not_verified")
    mids={r["model"]:r["model_id"] for r in tr["rows"]}
    fs=validate();cells=[(m,k,f,g,o) for k,f in fs for g,o in CONDITIONS for m in PORTS]
    random.Random(ORDER_SEED).shuffle(cells)
    a={"iteration":"R27.003-P13","mode":"live","seed":SEED,"order_seed":ORDER_SEED,
       "temperature":0,"max_tokens":MAX_TOKENS,"planned_calls":240,"attempted_calls":0,"tokenizer_calls":0,
       "tokenization_rows":[],"rows":[],"status":"RUNNING","transport_archive":Path(transport_path).name,
       "cpu_process_ms":None,"wall_ms":None,"tokenize_cpu_process_ms":None,"tokenize_wall_ms":None,
       "gpu_ms":None,"peak_ram_bytes":None}
    atomic(out_path,a);packets={};t0=time.process_time();w0=time.perf_counter()
    for m,k,f,g,o in cells:
        p=packet(f,g,o)
        try:n=P11.token_count(PORTS[m],p)
        except P11.ProtocolFailure as e:a.update(status="UNKNOWN",stop_reason=e.kind);atomic(out_path,a);return a
        packets[(m,k,g,o)]=p;a["tokenization_rows"].append({"model":m,"case":k,"grouping":g,"order":o,
            "packet_bytes":len(p.encode()),"packet_tokens":n});a["tokenizer_calls"]+=1;atomic(out_path,a)
    a["tokenize_cpu_process_ms"]=round((time.process_time()-t0)*1000);a["tokenize_wall_ms"]=round((time.perf_counter()-w0)*1000)
    c0=time.process_time();w1=time.perf_counter()
    for i,(m,k,f,g,o) in enumerate(cells):
        p=packets[(m,k,g,o)]
        tok=next(x["packet_tokens"] for x in a["tokenization_rows"] if x["model"]==m and x["case"]==k and x["grouping"]==g and x["order"]==o)
        row={"index":i,"model":m,"model_id":mids[m],"case":k,"grouping":g,"order":o,
             "expected":oracle(f),"packet_bytes":len(p.encode()),"packet_tokens":tok,
             "packet_sha256":P11.sha(p.encode()),"status":"UNKNOWN"}
        try:r=P11.invoke(PORTS[m],mids[m],p)
        except P11.ProtocolFailure as e:
            row.update(status="UNKNOWN",error_type=e.kind,status_code=e.status_code)
            a["rows"].append(row);a["attempted_calls"]+=1;a.update(status="UNKNOWN",stop_reason=e.kind);atomic(out_path,a);return a
        row.update(observed=r["observed"],completion_status=r["completion_status"],usage=r.get("usage"),ms=r.get("ms"))
        row["status"]="PARTIAL" if r["completion_status"]=="INCOMPLETE" else ("VERIFIED" if r["observed"]==row["expected"] else "FALSIFIED")
        a["rows"].append(row);a["attempted_calls"]+=1;atomic(out_path,a)
    a["status"]="PARTIAL" if any(r["status"]=="PARTIAL" for r in a["rows"]) else ("FALSIFIED" if any(r["status"]=="FALSIFIED" for r in a["rows"]) else "VERIFIED")
    a["cpu_process_ms"]=round((time.process_time()-c0)*1000);a["wall_ms"]=round((time.perf_counter()-w1)*1000)
    a["summary"]={}
    for m in PORTS:
        a["summary"][m]={}
        for g,o in CONDITIONS:
            rr=[r for r in a["rows"] if r["model"]==m and r["grouping"]==g and r["order"]==o]
            a["summary"][m][g+"_"+o]={"complete":sum(r["completion_status"]=="COMPLETE" for r in rr),
                "correct":sum(r["status"]=="VERIFIED" for r in rr),
                "false_accept_invalid":sum(r["expected"]==HOLD and r.get("observed")==VALID for r in rr),
                "false_hold_valid":sum(r["expected"]==VALID and r.get("observed")==HOLD for r in rr),
                "packet_tokens":sum(r["packet_tokens"] for r in rr),
                "prompt_tokens":sum((r.get("usage") or {}).get("prompt_tokens",0) for r in rr),
                "completion_tokens":sum((r.get("usage") or {}).get("completion_tokens",0) for r in rr)}
    a["paired_discordance"]=paired(a["rows"]);atomic(out_path,a);return a

def main():
    p=argparse.ArgumentParser();p.add_argument("--mode",choices=("oracle-only","transport-check","live"),required=True)
    p.add_argument("--transport-archive",default="R27.003-P13-transport.json");p.add_argument("--output",default="R27.003-P13-live.json");x=p.parse_args()
    if x.mode=="oracle-only":
        fs=validate();print(json.dumps({"iteration":"R27.003-P13","mode":x.mode,"fixtures":len(fs),"views":6,"kernel_match":True,"network_calls":0}));return 0
    a=preflight(x.output) if x.mode=="transport-check" else live(x.transport_archive,x.output)
    print(json.dumps({"iteration":a.get("iteration"),"mode":x.mode,"status":a["status"],"attempted":a.get("attempted_calls"),
        "tokenizer_calls":a.get("tokenizer_calls"),"stop_reason":a.get("stop_reason"),"paired_discordance":a.get("paired_discordance")}))
    return 0 if a["status"] in ("VERIFIED","PARTIAL","FALSIFIED") else 2

if __name__=="__main__":raise SystemExit(main())
