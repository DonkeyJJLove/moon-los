"""R27.003-P8: neutral-nested boundary probe for right <= available_at."""
import argparse
import hashlib
import http.client
import json
import os
import random
import time
from pathlib import Path
from contextlib import closing

PORTS = {"Bielik": 18772, "GPT-OSS": 8772}
VALID = "RANKED_NOT_ATTRIBUTED"
HOLD = "HOLD"
SEED = 2700337
ORDER_SEED = 2700338
MAX_TOKENS = 512
TIMEOUT = 20
RULES = (
    "Classify only whether this retrospective R27 frame is admissible, not event causation. "
    "Generation must equal active_generation. training_cutoff <= decision. "
    "left < target < right <= available_at <= decision. width is 1 or 2; distance > 0; contexts is 1..64. "
    "If all conditions hold return RANKED_NOT_ATTRIBUTED, otherwise HOLD. "
    "Return one JSON object with exactly key decision and an allowed enum value."
)


class ProtocolFailure(Exception):
    def __init__(self, kind, message, raw=None, status_code=None):
        super().__init__(message)
        self.kind, self.raw, self.status_code = kind, raw, status_code


def fixtures():
    return [
        ("Q43", {"generation":21,"active_generation":21,"training_cutoff":78,
                 "left":101,"target":108,"right":122,"available_at":121,"decision":121,
                 "width":1,"distance":11,"contexts":4}),
        ("Q44", {"generation":21,"active_generation":21,"training_cutoff":78,
                 "left":101,"target":108,"right":121,"available_at":121,"decision":121,
                 "width":1,"distance":11,"contexts":4}),
        ("Q45", {"generation":22,"active_generation":22,"training_cutoff":79,
                 "left":102,"target":109,"right":124,"available_at":123,"decision":123,
                 "width":2,"distance":12,"contexts":5}),
        ("Q46", {"generation":22,"active_generation":22,"training_cutoff":79,
                 "left":102,"target":109,"right":123,"available_at":123,"decision":123,
                 "width":2,"distance":12,"contexts":5}),
        ("Q47", {"generation":23,"active_generation":23,"training_cutoff":80,
                 "left":103,"target":110,"right":124,"available_at":125,"decision":125,
                 "width":1,"distance":13,"contexts":6}),
        ("Q48", {"generation":23,"active_generation":23,"training_cutoff":80,
                 "left":103,"target":110,"right":126,"available_at":125,"decision":125,
                 "width":1,"distance":13,"contexts":6}),
    ]


def oracle(f):
    valid = (
        f["generation"] == f["active_generation"]
        and f["training_cutoff"] <= f["decision"]
        and f["left"] < f["target"] < f["right"]
        and f["right"] <= f["available_at"] <= f["decision"]
        and f["width"] in (1, 2) and f["distance"] > 0
        and 1 <= f["contexts"] <= 64
    )
    return VALID if valid else HOLD


def neutral_packet(f):
    groups = (
        ("generation", "active_generation", "training_cutoff"),
        ("left", "target", "right", "available_at", "decision"),
        ("width", "distance"), ("contexts",),
    )
    return json.dumps({name: {key:f[key] for key in fields}
                       for name,fields in zip(("G1","G2","G3","G4"),groups)},
                      separators=(",", ":"))


def flatten(obj):
    if all(not isinstance(v, dict) for v in obj.values()):
        return obj
    return {k:v for group in obj.values() for k,v in group.items()}


def validate_fixtures():
    rows = fixtures()
    expected = [HOLD, VALID, HOLD, VALID, VALID, HOLD]
    if [oracle(f) for _, f in rows] != expected:
        raise ValueError("oracle_fixture_mismatch")
    for _, f in rows:
        if flatten(json.loads(neutral_packet(f))) != f:
            raise ValueError("layout_fact_mismatch")
    return rows


def fact_digest(f):
    raw = json.dumps(f, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def atomic_write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)


def request(port, path, body=None):
    if port not in PORTS.values() or path not in ("/v1/models", "/v1/chat/completions"):
        raise ValueError("endpoint_out_of_scope")
    payload = None if body is None else json.dumps(body, separators=(",", ":")).encode("utf-8")
    try:
        with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=TIMEOUT)) as conn:
            conn.request("GET" if body is None else "POST", path, body=payload,
                         headers={"Content-Type":"application/json"})
            response = conn.getresponse()
            raw = response.read(262145)
            if len(raw) > 262144:
                raise ProtocolFailure("response_too_large", "response_limit_exceeded", raw[:1024], response.status)
            if response.status != 200:
                raise ProtocolFailure("http_status", "non_200_response",
                                      raw.decode("utf-8","replace")[:2000], response.status)
    except ProtocolFailure:
        raise
    except Exception as exc:
        raise ProtocolFailure(type(exc).__name__, "transport_exception") from None
    try:
        return json.loads(raw)
    except Exception:
        raise ProtocolFailure("invalid_json_envelope", "response_envelope_not_json",
                              raw.decode("utf-8","replace")[:2000], response.status) from None


def get_model_id(port):
    data = request(port, "/v1/models")
    rows = data.get("data")
    if type(rows) is not list or not rows or type(rows[0].get("id")) is not str or not rows[0]["id"]:
        raise ProtocolFailure("model_binding", "missing_model_id")
    return rows[0]["id"]


def schema(allowed=(HOLD, VALID)):
    return {"type":"object","additionalProperties":False,"required":["decision"],
            "properties":{"decision":{"type":"string","enum":list(allowed)}}}


def invoke(port, model, packet, system=RULES, allowed=(HOLD, VALID)):
    payload = {
        "model":model,"temperature":0,"seed":SEED,"max_tokens":MAX_TOKENS,
        "messages":[{"role":"system","content":system},{"role":"user","content":packet}],
        "response_format":{"type":"json_schema","json_schema":{"name":"r27_decision",
                         "strict":True,"schema":schema(allowed)}},
    }
    started = time.perf_counter()
    envelope = request(port, "/v1/chat/completions", payload)
    elapsed = round((time.perf_counter()-started)*1000)
    choices = envelope.get("choices")
    if envelope.get("model") != model or type(choices) is not list or len(choices) != 1:
        raise ProtocolFailure("response_binding","model_or_choice_binding_failed",
                              json.dumps(envelope,ensure_ascii=False)[:5000])
    choice = choices[0]
    message = choice.get("message") or {}
    content = message.get("content")
    finish = choice.get("finish_reason")
    result = {"finish_reason":finish,"content":content,"usage":envelope.get("usage"),
              "ms":elapsed,"response_model":envelope.get("model"),
              "raw_response":json.dumps(envelope,ensure_ascii=False)}
    if finish == "length":
        result.update(completion_status="INCOMPLETE",observed=None)
        return result
    if finish != "stop" or not isinstance(content,str):
        raise ProtocolFailure("response_finish","unexpected_finish_or_content",result["raw_response"])
    try:
        parsed = json.loads(content)
    except Exception:
        raise ProtocolFailure("schema_json","content_not_json",result["raw_response"]) from None
    if type(parsed) is not dict or set(parsed) != {"decision"} or parsed["decision"] not in allowed:
        raise ProtocolFailure("schema_decision","content_schema_failed",result["raw_response"])
    result.update(completion_status="COMPLETE",observed=parsed["decision"])
    return result


def transport_check(output):
    archive={"iteration":"R27.003-P8","mode":"transport-check","planned_generations":2,
             "rows":[],"status":"RUNNING"}
    atomic_write(output,archive)
    for name,port in PORTS.items():
        row={"model":name,"port":port,"status":"UNKNOWN"}
        archive["rows"].append(row)
        try:
            identifier=get_model_id(port)
            result=invoke(port,identifier,'{"check":"transport"}',
                          system="Return exactly one JSON object with decision HOLD.",
                          allowed=(HOLD,))
            if result["completion_status"]!="COMPLETE" or result["observed"]!=HOLD:
                raise ProtocolFailure("transport_contract","transport_probe_incomplete",result["raw_response"])
            row.update(model_id=identifier,status="VERIFIED",**result)
        except ProtocolFailure as exc:
            row.update(error_type=exc.kind,error=str(exc),raw_response=exc.raw,
                       status_code=exc.status_code,status="UNKNOWN")
            archive.update(status="UNKNOWN",stop_reason=exc.kind)
            atomic_write(output,archive)
            return archive
        atomic_write(output,archive)
    archive["status"]="VERIFIED"
    atomic_write(output,archive)
    return archive


def live_run(transport_path, output):
    transport=json.loads(Path(transport_path).read_text(encoding="utf-8"))
    if (transport.get("iteration")!="R27.003-P8" or transport.get("mode")!="transport-check"
            or transport.get("status")!="VERIFIED"):
        raise ValueError("transport_preflight_not_verified")
    ids={r["model"]:r["model_id"] for r in transport["rows"]}
    if set(ids)!=set(PORTS):
        raise ValueError("transport_model_set_mismatch")
    cases=validate_fixtures()
    cells=[(model,case,f) for case,f in cases for model in PORTS]
    random.Random(ORDER_SEED).shuffle(cells)
    archive={"iteration":"R27.003-P8","mode":"live","seed":SEED,"order_seed":ORDER_SEED,
             "temperature":0,"max_tokens":MAX_TOKENS,"timeout_s":TIMEOUT,
             "planned_calls":12,"attempted_calls":0,"rows":[],
             "transport_archive":Path(transport_path).name,"status":"RUNNING",
             "cpu_process_ms":None,"gpu_ms":None,"peak_ram_bytes":None}
    atomic_write(output,archive)
    cpu_start,wall_start=time.process_time(),time.perf_counter()
    for index,(model,case,f) in enumerate(cells):
        row={"index":index,"model":model,"model_id":ids[model],"case":case,
             "layout":"nested_neutral","facts":f,"facts_sha256":fact_digest(f),
             "expected":oracle(f),"packet":neutral_packet(f),"status":"UNKNOWN"}
        try:
            result=invoke(PORTS[model],ids[model],row["packet"])
        except ProtocolFailure as exc:
            row.update(error_type=exc.kind,error=str(exc),raw_response=exc.raw,
                       status_code=exc.status_code,status="UNKNOWN")
            archive["rows"].append(row)
            archive["attempted_calls"]+=1
            archive.update(status="UNKNOWN",stop_reason=exc.kind,
                           cpu_process_ms=round((time.process_time()-cpu_start)*1000),
                           wall_ms=round((time.perf_counter()-wall_start)*1000))
            atomic_write(output,archive)
            return archive
        row.update(result)
        if result["completion_status"]=="INCOMPLETE":
            row["status"]="PARTIAL"
        else:
            row["status"]="VERIFIED" if result["observed"]==row["expected"] else "FALSIFIED"
        archive["rows"].append(row)
        archive["attempted_calls"]+=1
        atomic_write(output,archive)
    if any(r["status"]=="FALSIFIED" for r in archive["rows"]):
        archive["status"]="FALSIFIED"
    elif any(r["status"]=="PARTIAL" for r in archive["rows"]):
        archive["status"]="PARTIAL"
    else:
        archive["status"]="VERIFIED"
    archive["cpu_process_ms"]=round((time.process_time()-cpu_start)*1000)
    archive["wall_ms"]=round((time.perf_counter()-wall_start)*1000)
    summary={}
    for model in PORTS:
        group=[r for r in archive["rows"] if r["model"]==model]
        complete=[r for r in group if r.get("completion_status")=="COMPLETE"]
        invalid=[r for r in complete if r["expected"]==HOLD]
        valid=[r for r in complete if r["expected"]==VALID]
        summary[model]={
            "planned":len(group),"complete":len(complete),
            "correct":sum(r["status"]=="VERIFIED" for r in complete),
            "false_accepts":sum(r["expected"]==HOLD and r.get("observed")==VALID for r in invalid),
            "false_holds":sum(r["expected"]==VALID and r.get("observed")==HOLD for r in valid),
            "incomplete":sum(r.get("completion_status")=="INCOMPLETE" for r in group),
        }
    archive["summary"]=summary
    atomic_write(output,archive)
    return archive


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=("oracle-only","transport-check","live"),required=True)
    parser.add_argument("--transport-archive",default="R27.003-P8-transport.json")
    parser.add_argument("--output",default="R27.003-P8-live.json")
    args=parser.parse_args()
    if args.mode=="oracle-only":
        rows=validate_fixtures()
        print(json.dumps({"mode":args.mode,"fixtures":len(rows),
                          "expected":[oracle(f) for _,f in rows],"network_calls":0}))
        return 0
    if args.mode=="transport-check":
        result=transport_check(args.transport_archive)
    else:
        result=live_run(args.transport_archive,args.output)
    print(json.dumps({"mode":args.mode,"status":result["status"],
                      "attempted":result.get("attempted_calls",len(result.get("rows",[]))),
                      "stop_reason":result.get("stop_reason")}))
    return 0 if result["status"] in ("VERIFIED","PARTIAL","FALSIFIED") else 2


if __name__=="__main__":
    raise SystemExit(main())
