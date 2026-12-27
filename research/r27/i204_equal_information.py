"""R27.010-I2.04.01: frozen read-only acquisition schedules."""
import hashlib
import json
import re

SCHEMA="R27.010-I2.04.01/1"
ARMS=("control_equal_information","deterministic_executor")
CHECKS=("coverage","object_identity","process_identity","source_independence")
FORBIDDEN={"correct","expected","label","outcome","resolved","truth"}
MODELS=("bielik","gpt-oss")
SHA256=re.compile(r"[0-9a-f]{64}")

class ContractError(ValueError): pass

def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def digest(value): return hashlib.sha256(canonical(value)).hexdigest()

def exact(value,keys,name):
    if type(value) is not dict or set(value)!=set(keys): raise ContractError(name+" schema")

def blind(value):
    if type(value) is dict:
        if set(value)&FORBIDDEN: raise ContractError("outcome leakage")
        for item in value.values(): blind(item)
    elif type(value) is list:
        for item in value: blind(item)

def freeze_record(*,trial_id,scenario_id,source_commit,snapshot_sha256,graph_sha256,
                  budget_units,candidates,proposals):
    if not all(type(x) is str and x for x in (trial_id,scenario_id,source_commit)):
        raise ContractError("identity")
    if SHA256.fullmatch(snapshot_sha256) is None or SHA256.fullmatch(graph_sha256) is None:
        raise ContractError("digest")
    if type(budget_units) is not int or type(budget_units) is bool or budget_units<=0:
        raise ContractError("budget")
    if type(candidates) is not list or not candidates: raise ContractError("candidates")
    ids=set()
    for c in candidates:
        exact(c,("candidate_id","check","source","cost_units","evidence_ids"),"candidate")
        cid,cost,evidence=c["candidate_id"],c["cost_units"],c["evidence_ids"]
        if (type(cid) is not str or re.fullmatch(r"C[1-9][0-9]{0,2}",cid) is None
            or cid in ids or c["check"] not in CHECKS or type(c["source"]) is not str
            or not c["source"] or type(cost) is not int or type(cost) is bool or cost<=0
            or type(evidence) is not list or not evidence or len(evidence)!=len(set(evidence))
            or any(type(x) is not str or re.fullmatch(r"E[1-9][0-9]{0,3}",x) is None for x in evidence)):
            raise ContractError("candidate value")
        ids.add(cid)
    if type(proposals) is not list or len(proposals)!=2: raise ContractError("proposals")
    seen=set()
    for p in proposals:
        exact(p,("model","candidate_id","evidence_ids","authority"),"proposal")
        model,cid=p["model"],p["candidate_id"]
        if (model not in MODELS or model in seen or cid not in ids or p["authority"]!="advisory_only"
            or type(p["evidence_ids"]) is not list or not p["evidence_ids"]
            or len(p["evidence_ids"])!=len(set(p["evidence_ids"]))):
            raise ContractError("proposal value")
        target=next(c for c in candidates if c["candidate_id"]==cid)
        if not set(p["evidence_ids"])<=set(target["evidence_ids"]): raise ContractError("proposal evidence")
        seen.add(model)
    core=dict(schema=SCHEMA,trial_id=trial_id,scenario_id=scenario_id,
              source_commit=source_commit,snapshot_sha256=snapshot_sha256,
              graph_sha256=graph_sha256,budget_units=budget_units,
              candidates=sorted(candidates,key=lambda x:x["candidate_id"]),
              proposals=sorted(proposals,key=lambda x:x["model"]))
    blind(core)
    return canonical(dict(core,record_sha256=digest(core)))

def load_record(blob):
    if type(blob) is not bytes: raise ContractError("record bytes")
    try: record=json.loads(blob)
    except (UnicodeDecodeError,json.JSONDecodeError): raise ContractError("record encoding")
    if canonical(record)!=blob: raise ContractError("record not canonical")
    exact(record,("schema","trial_id","scenario_id","source_commit","snapshot_sha256",
                  "graph_sha256","budget_units","candidates","proposals","record_sha256"),"record")
    core=dict(record); claimed=core.pop("record_sha256")
    if record["schema"]!=SCHEMA or type(claimed) is not str or digest(core)!=claimed:
        raise ContractError("record digest")
    rebuilt=freeze_record(trial_id=record["trial_id"],scenario_id=record["scenario_id"],
        source_commit=record["source_commit"],snapshot_sha256=record["snapshot_sha256"],
        graph_sha256=record["graph_sha256"],budget_units=record["budget_units"],
        candidates=record["candidates"],proposals=record["proposals"])
    if rebuilt!=blob: raise ContractError("record normalization")
    return record

def select_schedule(blob,arm):
    record=load_record(blob)
    if arm not in ARMS: raise ContractError("arm")
    ordered=sorted(record["candidates"],key=lambda x:(x["cost_units"],x["candidate_id"]))
    if arm=="deterministic_executor":
        chosen={p["candidate_id"] for p in record["proposals"]}
        if len(chosen)==1:
            cid=next(iter(chosen)); preferred=next(x for x in ordered if x["candidate_id"]==cid)
            ordered=[preferred]+[x for x in ordered if x is not preferred]
    selected=[]; spent=0
    for candidate in ordered:
        if spent+candidate["cost_units"]<=record["budget_units"]:
            selected.append(candidate["candidate_id"]); spent+=candidate["cost_units"]
    return dict(schema=SCHEMA,arm=arm,record_sha256=record["record_sha256"],
                scenario_id=record["scenario_id"],selected=selected,
                spent_units=spent,budget_units=record["budget_units"])

def execute_read_only(blob,arm,reader):
    if not callable(reader): raise ContractError("reader")
    schedule=select_schedule(blob,arm); record=load_record(blob)
    by_id={x["candidate_id"]:x for x in record["candidates"]}; observations=[]
    for cid in schedule["selected"]:
        try:
            value=reader(dict(by_id[cid]))
            exact(value,("status","evidence_sha256"),"observation")
            if value["status"] not in ("observed","unavailable"): raise ContractError("observation status")
            if value["status"]=="observed":
                if type(value["evidence_sha256"]) is not str or SHA256.fullmatch(value["evidence_sha256"]) is None:
                    raise ContractError("observation digest")
            elif value["evidence_sha256"] is not None: raise ContractError("unavailable evidence")
            observations.append(dict(candidate_id=cid,**value))
        except Exception as exc:
            observations.append(dict(candidate_id=cid,status="unavailable",evidence_sha256=None,error=type(exc).__name__))
    result=dict(schedule=schedule,observations=observations)
    result["result_sha256"]=digest(result)
    return result
