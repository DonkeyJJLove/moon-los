"""R27.003-P14: boundary-field adjacency test."""
import argparse, importlib.util, json, os, random, time
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("r27_p13_base",HERE/"R27.003-P13-runner.py")
P13=importlib.util.module_from_spec(spec); spec.loader.exec_module(P13)
P11=P13.P11; PORTS=P13.PORTS; VALID=P13.VALID; HOLD=P13.HOLD
SEED=2700342; ORDER_SEED=2700346; MAX_TOKENS=512
ORDERS=("canonical","reverse","middle","boundary")
GROUPS=("flat","nested")
CONDITIONS=tuple((g,o) for g in GROUPS for o in ORDERS)
BOUNDARY=("generation","active_generation","training_cutoff","left","target","right","available_at","decision","width","distance","contexts")
GROUPS_MAP={"G1":{"generation","active_generation","training_cutoff"},
            "G2":{"left","target","right","available_at","decision"},
            "G3":{"width","distance"},"G4":{"contexts"}}

def fixtures():
    out=[]
    for j in range(10):
        g=94+j;left=750+2*j;avail=left+12
        common={"generation":g,"active_generation":g,"training_cutoff":400+j,
                "left":left,"target":left+5,"available_at":avail,"decision":avail+1,
                "width":1 if j%2==0 else 2,"distance":55+j,"contexts":47+j}
        out.append((f"Q{129+2*j}",dict(common,right=avail+1)))
        out.append((f"Q{130+2*j}",dict(common,right=avail)))
    return out

def oracle(f):
    return P13.oracle(f)

def packet(f,grouping,order):
    if order in ("canonical","reverse","middle"):
        return P13.packet(f,grouping,order)
    if order!="boundary":raise ValueError("unknown_order")
    keys=list(BOUNDARY)
    if grouping=="flat":obj={k:f[k] for k in keys}
    elif grouping=="nested":
        obj={}
        for g in ("G1","G2","G3","G4"):
            obj[g]={k:f[k] for k in keys if k in GROUPS_MAP[g]}
    else:raise ValueError("unknown_grouping")
    return json.dumps(obj,separators=(",",":"),sort_keys=False)

def flatten(obj):
    return P13.flatten(obj)

def validate():
    fs=fixtures()
    if len(fs)!=20 or sum(oracle(f)==HOLD for _,f in fs)!=10:raise ValueError("fixture_counts")
    for _,f in fs:
        if oracle(f)!=P11.kernel_oracle(f):raise ValueError("kernel_oracle_mismatch")
        for g,o in CONDITIONS:
            if flatten(json.loads(packet(f,g,o)))!=f:raise ValueError("semantic_equivalence")
    return fs

def atomic(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+".tmp")
    t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");os.replace(t,p)

def preflight(out):
    a={"iteration":"R27.003-P14","mode":"transport-check","rows":[],"status":"RUNNING"};atomic(out,a)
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
        grouping={o:sum(by[(m,k,"flat",o)]!=by[(m,k,"nested",o)] for k,_ in fixtures()) for o in ORDERS}
        order={}
        for g in GROUPS:
            order[g]={}
            for o in ORDERS:
                if o!="boundary":
                    order[g][o]=sum(by[(m,k,g,o)]!=by[(m,k,g,"boundary")] for k,_ in fixtures())
        out[m]={"flat_vs_nested_by_order":grouping,"each_order_vs_boundary_by_grouping":order}
    b=out["Bielik"]
    sm=lambda g,o,field:sum(r["expected"]==HOLD and r.get("observed")==VALID if field=="FA" else r["expected"]==VALID and r.get("observed")==HOLD for r in rows if r["model"]=="Bielik" and r["grouping"]==g and r["order"]==o)
    red=sm("nested","middle","FA")-sm("nested","boundary","FA")
    fh=sm("nested","boundary","FH")-sm("nested","middle","FH")
    b["H1"]={"FA_reduction_boundary_vs_middle_nested":red,"FH_increase_boundary_vs_middle_nested":fh,
             "status":"VERIFIED" if red>=3 and fh<=1 else "PARTIAL" if red>=3 else "FALSIFIED"}
    return out

def live(transport_path,out_path):
    tr=json.loads(Path(transport_path).read_text(encoding="utf-8"))
    if tr.get("iteration")!="R27.003-P14" or tr.get("mode")!="transport-check" or tr.get("status")!="VERIFIED":raise ValueError("transport_preflight_not_verified")
    mids={r["model"]:r["model_id"] for r in tr["rows"]}
    fs=validate();cells=[(m,k,f,g,o) for k,f in fs for g,o in CONDITIONS for m in PORTS]
    random.Random(ORDER_SEED).shuffle(cells)
    a={"iteration":"R27.003-P14","mode":"live","seed":SEED,"order_seed":ORDER_SEED,"temperature":0,
       "max_tokens":MAX_TOKENS,"planned_calls":320,"attempted_calls":0,"tokenizer_calls":0,"tokenization_rows":[],
       "rows":[],"status":"RUNNING","transport_archive":Path(transport_path).name,"cpu_process_ms":None,
       "wall_ms":None,"tokenize_cpu_process_ms":None,"tokenize_wall_ms":None,"gpu_ms":None,"peak_ram_bytes":None}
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
        p=packets[(m,k,g,o)];tok=next(x["packet_tokens"] for x in a["tokenization_rows"] if x["model"]==m and x["case"]==k and x["grouping"]==g and x["order"]==o)
        row={"index":i,"model":m,"model_id":mids[m],"case":k,"grouping":g,"order":o,"expected":oracle(f),
             "packet_bytes":len(p.encode()),"packet_tokens":tok,"packet_sha256":P11.sha(p.encode()),"status":"UNKNOWN"}
        try:r=P11.invoke(PORTS[m],mids[m],p)
        except P11.ProtocolFailure as e:
            row.update(status="UNKNOWN",error_type=e.kind,status_code=e.status_code);a["rows"].append(row)
            a["attempted_calls"]+=1;a.update(status="UNKNOWN",stop_reason=e.kind);atomic(out_path,a);return a
        row.update(observed=r["observed"],completion_status=r["completion_status"],usage=r.get("usage"),ms=r.get("ms"))
        row["status"]="PARTIAL" if r["completion_status"]=="INCOMPLETE" else ("VERIFIED" if r["observed"]==row["expected"] else "FALSIFIED")
        a["rows"].append(row);a["attempted_calls"]+=1;atomic(out_path,a)
    a["status"]="PARTIAL" if any(r["status"]=="PARTIAL" for r in a["rows"]) else ("FALSIFIED" if any(r["status"]=="FALSIFIED" for r in a["rows"]) else "VERIFIED")
    a["cpu_process_ms"]=round((time.process_time()-c0)*1000);a["wall_ms"]=round((time.perf_counter()-w1)*1000);a["summary"]={}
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
    p.add_argument("--transport-archive",default="R27.003-P14-transport.json");p.add_argument("--output",default="R27.003-P14-live.json");x=p.parse_args()
    if x.mode=="oracle-only":
        fs=validate();print(json.dumps({"iteration":"R27.003-P14","mode":x.mode,"fixtures":len(fs),"views":8,"kernel_match":True,"network_calls":0}));return 0
    a=preflight(x.output) if x.mode=="transport-check" else live(x.transport_archive,x.output)
    print(json.dumps({"iteration":a.get("iteration"),"mode":x.mode,"status":a["status"],"attempted":a.get("attempted_calls"),
        "tokenizer_calls":a.get("tokenizer_calls"),"stop_reason":a.get("stop_reason"),"paired_discordance":a.get("paired_discordance")}))
    return 0 if a["status"] in ("VERIFIED","PARTIAL","FALSIFIED") else 2

if __name__=="__main__":raise SystemExit(main())
