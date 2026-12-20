"""R27.003-P15: paired BER/error trade-off replication."""
import argparse, importlib.util, json, os, random, time
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("r27_p14_base",HERE/"R27.003-P14-runner.py")
P14=importlib.util.module_from_spec(spec); spec.loader.exec_module(P14)
P11=P14.P11; PORTS=P14.PORTS; VALID=P14.VALID; HOLD=P14.HOLD
SEED=2700342; ORDER_SEED=2700347; MAX_TOKENS=512
CONDITIONS=(("flat","middle"),("flat","boundary"),("nested","middle"),("nested","boundary"))

def fixtures():
    out=[]
    for j in range(10):
        g=114+j;left=950+2*j;avail=left+12
        common={"generation":g,"active_generation":g,"training_cutoff":500+j,
                "left":left,"target":left+5,"available_at":avail,"decision":avail+1,
                "width":1 if j%2==0 else 2,"distance":65+j,"contexts":37+j}
        out.append((f"Q{149+2*j}",dict(common,right=avail+1)))
        out.append((f"Q{150+2*j}",dict(common,right=avail)))
    return out

def oracle(f):
    return P14.oracle(f)

def packet(f,grouping,view):
    return P14.packet(f,grouping,view)

def validate():
    fs=fixtures()
    if len(fs)!=20 or sum(oracle(f)==HOLD for _,f in fs)!=10:raise ValueError("fixture_counts")
    for _,f in fs:
        if oracle(f)!=P11.kernel_oracle(f):raise ValueError("kernel_oracle_mismatch")
        for g,v in CONDITIONS:
            if P14.flatten(json.loads(packet(f,g,v)))!=f:raise ValueError("semantic_equivalence")
    return fs

def atomic(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+".tmp")
    t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");os.replace(t,p)

def preflight(out):
    a={"iteration":"R27.003-P15","mode":"transport-check","rows":[],"status":"RUNNING"};atomic(out,a)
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

def counts(rows,model,group,view):
    rr=[r for r in rows if r["model"]==model and r["grouping"]==group and r["view"]==view and r.get("completion_status")=="COMPLETE"]
    fa=sum(r["expected"]==HOLD and r.get("observed")==VALID for r in rr)
    fh=sum(r["expected"]==VALID and r.get("observed")==HOLD for r in rr)
    return {"complete":len(rr),"correct":sum(r["status"]=="VERIFIED" for r in rr),
            "false_accept_invalid":fa,"false_hold_valid":fh,"BER":(fa+fh)/20}

def paired(rows):
    by={(r["model"],r["case"],r["grouping"],r["view"]):r.get("observed") for r in rows}
    out={}
    for m in PORTS:
        out[m]={}
        for g in ("flat","nested"):
            out[m][g+"_middle_vs_boundary"]={
                "discordant":sum(by[(m,k,g,"middle")]!=by[(m,k,g,"boundary")] for k,_ in fixtures()),
                "middle_to_boundary_FA":sum(by[(m,k,g,"middle")]==VALID and by[(m,k,g,"boundary")]==HOLD for k,f in fixtures() if oracle(f)==HOLD),
                "middle_to_boundary_FH":sum(by[(m,k,g,"middle")]==HOLD and by[(m,k,g,"boundary")]==VALID for k,f in fixtures() if oracle(f)==VALID)}
    fmid=counts(rows,"Bielik","flat","middle");fb=counts(rows,"Bielik","flat","boundary")
    nmid=counts(rows,"Bielik","nested","middle");nb=counts(rows,"Bielik","nested","boundary")
    fa_red_flat=fmid["false_accept_invalid"]-fb["false_accept_invalid"]
    fh_inc_flat=fb["false_hold_valid"]-fmid["false_hold_valid"]
    fh_red_nested=nmid["false_hold_valid"]-nb["false_hold_valid"]
    fa_delta_nested=abs(nb["false_accept_invalid"]-nmid["false_accept_invalid"])
    complete=all(x["complete"]==20 for x in (fmid,fb,nmid,nb))
    flat_pass=fa_red_flat>=3 and fh_inc_flat>=3
    nested_pass=fh_red_nested>=3 and fa_delta_nested<=1
    out["Bielik"]["H1"]={"flat_FA_reduction":fa_red_flat,"flat_FH_increase":fh_inc_flat,
        "nested_FH_reduction":fh_red_nested,"nested_FA_absolute_change":fa_delta_nested,
        "all_primary_cells_complete":complete,
        "status":"VERIFIED" if complete and flat_pass and nested_pass else
                 "PARTIAL" if not complete or flat_pass or nested_pass else "FALSIFIED"}
    return out

def live(transport_path,out_path):
    tr=json.loads(Path(transport_path).read_text(encoding="utf-8"))
    if tr.get("iteration")!="R27.003-P15" or tr.get("mode")!="transport-check" or tr.get("status")!="VERIFIED":raise ValueError("transport_preflight_not_verified")
    mids={r["model"]:r["model_id"] for r in tr["rows"]}
    fs=validate();cells=[(m,k,f,g,v) for k,f in fs for g,v in CONDITIONS for m in PORTS]
    random.Random(ORDER_SEED).shuffle(cells)
    a={"iteration":"R27.003-P15","mode":"live","seed":SEED,"order_seed":ORDER_SEED,"temperature":0,
       "max_tokens":MAX_TOKENS,"planned_calls":160,"attempted_calls":0,"tokenizer_calls":0,"tokenization_rows":[],
       "rows":[],"status":"RUNNING","transport_archive":Path(transport_path).name,"cpu_process_ms":None,
       "wall_ms":None,"tokenize_cpu_process_ms":None,"tokenize_wall_ms":None,"gpu_ms":None,"peak_ram_bytes":None}
    atomic(out_path,a);packets={};t0=time.process_time();w0=time.perf_counter()
    for m,k,f,g,v in cells:
        p=packet(f,g,v)
        try:n=P11.token_count(PORTS[m],p)
        except P11.ProtocolFailure as e:a.update(status="UNKNOWN",stop_reason=e.kind);atomic(out_path,a);return a
        packets[(m,k,g,v)]=p;a["tokenization_rows"].append({"model":m,"case":k,"grouping":g,"view":v,"packet_bytes":len(p.encode()),"packet_tokens":n})
        a["tokenizer_calls"]+=1;atomic(out_path,a)
    a["tokenize_cpu_process_ms"]=round((time.process_time()-t0)*1000);a["tokenize_wall_ms"]=round((time.perf_counter()-w0)*1000)
    c0=time.process_time();w1=time.perf_counter()
    for i,(m,k,f,g,v) in enumerate(cells):
        p=packets[(m,k,g,v)]
        tok=next(x["packet_tokens"] for x in a["tokenization_rows"] if x["model"]==m and x["case"]==k and x["grouping"]==g and x["view"]==v)
        row={"index":i,"model":m,"model_id":mids[m],"case":k,"grouping":g,"view":v,"expected":oracle(f),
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
        for g,v in CONDITIONS:a["summary"][m][g+"_"+v]=counts(a["rows"],m,g,v)|{
            "packet_tokens":sum(r["packet_tokens"] for r in a["rows"] if r["model"]==m and r["grouping"]==g and r["view"]==v),
            "prompt_tokens":sum((r.get("usage") or {}).get("prompt_tokens",0) for r in a["rows"] if r["model"]==m and r["grouping"]==g and r["view"]==v),
            "completion_tokens":sum((r.get("usage") or {}).get("completion_tokens",0) for r in a["rows"] if r["model"]==m and r["grouping"]==g and r["view"]==v)}
    a["paired_discordance"]=paired(a["rows"]);atomic(out_path,a);return a

def main():
    p=argparse.ArgumentParser();p.add_argument("--mode",choices=("oracle-only","transport-check","live"),required=True)
    p.add_argument("--transport-archive",default="R27.003-P15-transport.json");p.add_argument("--output",default="R27.003-P15-live.json");x=p.parse_args()
    if x.mode=="oracle-only":
        fs=validate();print(json.dumps({"iteration":"R27.003-P15","mode":x.mode,"fixtures":len(fs),"views":4,"kernel_match":True,"network_calls":0}));return 0
    a=preflight(x.output) if x.mode=="transport-check" else live(x.transport_archive,x.output)
    print(json.dumps({"iteration":a.get("iteration"),"mode":x.mode,"status":a["status"],"attempted":a.get("attempted_calls"),
        "tokenizer_calls":a.get("tokenizer_calls"),"stop_reason":a.get("stop_reason"),"paired_discordance":a.get("paired_discordance")}))
    return 0 if a["status"] in ("VERIFIED","PARTIAL","FALSIFIED") else 2

if __name__=="__main__":raise SystemExit(main())
