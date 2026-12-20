"""R27.003-P7: output-budget diagnostic; synthetic inputs only."""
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
BUDGETS = (256, 512)
SEED = 2700333
ORDER_SEED = 2700334
TIMEOUT = 20
RULES = (
    "Classify only whether this retrospective R27 frame is admissible, not event causation. "
    "Generation must equal active_generation. training_cutoff <= decision. "
    "left < target < right <= available_at <= decision. width is 1 or 2; distance > 0; contexts is 1..64. "
    "If all conditions hold return RANKED_NOT_ATTRIBUTED, otherwise HOLD. "
    "Return one JSON object with exactly key decision and an allowed enum value."
)
BASE = {"generation": 15, "active_generation": 15, "training_cutoff": 50,
        "left": 72, "target": 77, "right": 84, "available_at": 89,
        "decision": 89, "width": 1, "distance": 9, "contexts": 2}


class ProtocolFailure(Exception):
    def __init__(self, kind, message, raw=None, status_code=None):
        super().__init__(message)
        self.kind, self.raw, self.status_code = kind, raw, status_code


def fixtures():
    changes = [
        ("Q37", {"generation": 14}), ("Q38", {}),
        ("Q39", {"target": 72}), ("Q40", {"target": 75}),
        ("Q41", {"right": 90}), ("Q42", {}),
    ]
    result = []
    for case, update in changes:
        facts = dict(BASE)
        facts.update(update)
        result.append((case, facts))
    return result


def oracle(facts):
    valid = (
        facts["generation"] == facts["active_generation"]
        and facts["training_cutoff"] <= facts["decision"]
        and facts["left"] < facts["target"] < facts["right"]
        and facts["right"] <= facts["available_at"] <= facts["decision"]
        and facts["width"] in (1, 2) and facts["distance"] > 0
        and 1 <= facts["contexts"] <= 64
    )
    return VALID if valid else HOLD


def neutral_packet(facts):
    groups = (
        ("generation", "active_generation", "training_cutoff"),
        ("left", "target", "right", "available_at", "decision"),
        ("width", "distance"), ("contexts",),
    )
    names = ("G1", "G2", "G3", "G4")
    return json.dumps({name: {key: facts[key] for key in fields}
                       for name, fields in zip(names, groups)}, separators=(",", ":"))


def flatten(obj):
    if all(not isinstance(value, dict) for value in obj.values()):
        return obj
    return {key: value for group in obj.values() for key, value in group.items()}


def validate_fixtures():
    rows = fixtures()
    wanted = [HOLD, VALID, HOLD, VALID, HOLD, VALID]
    if [oracle(facts) for _, facts in rows] != wanted:
        raise ValueError("oracle_fixture_mismatch")
    for _, facts in rows:
        if flatten(json.loads(neutral_packet(facts))) != facts:
            raise ValueError("layout_fact_mismatch")
    return rows


def fact_digest(facts):
    data = json.dumps(facts, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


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
                         headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            raw = response.read(262145)
            if len(raw) > 262144:
                raise ProtocolFailure("response_too_large", "response_limit_exceeded", raw[:1024], response.status)
            if response.status != 200:
                raise ProtocolFailure("http_status", "non_200_response",
                                      raw.decode("utf-8", "replace")[:2000], response.status)
    except ProtocolFailure:
        raise
    except Exception as exc:
        raise ProtocolFailure(type(exc).__name__, "transport_exception") from None
    try:
        return json.loads(raw)
    except Exception:
        raise ProtocolFailure("invalid_json_envelope", "response_envelope_not_json",
                              raw.decode("utf-8", "replace")[:2000], response.status) from None


def get_model_id(port):
    data = request(port, "/v1/models")
    rows = data.get("data")
    if type(rows) is not list or not rows or type(rows[0].get("id")) is not str or not rows[0]["id"]:
        raise ProtocolFailure("model_binding", "missing_model_id")
    return rows[0]["id"]


def decision_schema(allowed):
    return {"type": "object", "additionalProperties": False, "required": ["decision"],
            "properties": {"decision": {"type": "string", "enum": list(allowed)}}}


def invoke(port, model_id, packet, max_tokens, system=RULES, allowed=(HOLD, VALID)):
    payload = {
        "model": model_id, "temperature": 0, "seed": SEED, "max_tokens": max_tokens,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": packet}],
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "r27_decision", "strict": True,
            "schema": decision_schema(allowed)}},
    }
    started = time.perf_counter()
    envelope = request(port, "/v1/chat/completions", payload)
    elapsed = round((time.perf_counter() - started) * 1000)
    choices = envelope.get("choices")
    if envelope.get("model") != model_id or type(choices) is not list or len(choices) != 1:
        raise ProtocolFailure("response_binding", "model_or_choice_binding_failed",
                              json.dumps(envelope, ensure_ascii=False)[:5000])
    choice = choices[0]
    message = choice.get("message") or {}
    content = message.get("content")
    finish = choice.get("finish_reason")
    result = {"finish_reason": finish, "content": content,
              "usage": envelope.get("usage"), "ms": elapsed,
              "response_model": envelope.get("model"),
              "raw_response": json.dumps(envelope, ensure_ascii=False)}
    if finish == "length":
        result.update(completion_status="INCOMPLETE", observed=None)
        return result
    if finish != "stop" or not isinstance(content, str):
        raise ProtocolFailure("response_finish", "unexpected_finish_or_content",
                              result["raw_response"])
    try:
        decision = json.loads(content)
    except Exception:
        raise ProtocolFailure("schema_json", "content_not_json", result["raw_response"]) from None
    if type(decision) is not dict or set(decision) != {"decision"} or decision["decision"] not in allowed:
        raise ProtocolFailure("schema_decision", "content_schema_failed", result["raw_response"])
    result.update(completion_status="COMPLETE", observed=decision["decision"])
    return result


def transport_check(output):
    archive = {"iteration": "R27.003-P7", "mode": "transport-check",
               "planned_generations": 2, "rows": [], "status": "RUNNING"}
    atomic_write(output, archive)
    for name, port in PORTS.items():
        row = {"model": name, "port": port, "status": "UNKNOWN"}
        archive["rows"].append(row)
        try:
            identifier = get_model_id(port)
            result = invoke(port, identifier, '{"check":"transport"}', 512,
                            system="Return exactly one JSON object with decision HOLD.",
                            allowed=(HOLD,))
            if result["completion_status"] != "COMPLETE" or result["observed"] != HOLD:
                raise ProtocolFailure("transport_contract", "transport_probe_incomplete", result["raw_response"])
            row.update(model_id=identifier, status="VERIFIED", **result)
        except ProtocolFailure as exc:
            row.update(error_type=exc.kind, error=str(exc), raw_response=exc.raw,
                       status_code=exc.status_code, status="UNKNOWN")
            archive.update(status="UNKNOWN", stop_reason=exc.kind)
            atomic_write(output, archive)
            return archive
        atomic_write(output, archive)
    archive["status"] = "VERIFIED"
    atomic_write(output, archive)
    return archive


def live_run(transport_path, output):
    transport = json.loads(Path(transport_path).read_text(encoding="utf-8"))
    if (transport.get("iteration") != "R27.003-P7"
            or transport.get("mode") != "transport-check"
            or transport.get("status") != "VERIFIED"):
        raise ValueError("transport_preflight_not_verified")
    ids = {row["model"]: row["model_id"] for row in transport["rows"]}
    if set(ids) != set(PORTS):
        raise ValueError("transport_model_set_mismatch")
    cases = validate_fixtures()
    cells = [(model, budget, case, facts) for case, facts in cases
             for budget in BUDGETS for model in PORTS]
    random.Random(ORDER_SEED).shuffle(cells)
    archive = {"iteration": "R27.003-P7", "mode": "live",
               "seed": SEED, "order_seed": ORDER_SEED, "temperature": 0,
               "budgets": list(BUDGETS), "timeout_s": TIMEOUT,
               "planned_calls": 24, "attempted_calls": 0, "rows": [],
               "transport_archive": Path(transport_path).name, "status": "RUNNING",
               "cpu_process_ms": None, "gpu_ms": None, "peak_ram_bytes": None}
    atomic_write(output, archive)
    cpu_start, wall_start = time.process_time(), time.perf_counter()
    for index, (model, budget, case, facts) in enumerate(cells):
        row = {"index": index, "model": model, "model_id": ids[model],
               "case": case, "budget": budget, "layout": "nested_neutral",
               "facts": facts, "facts_sha256": fact_digest(facts),
               "expected": oracle(facts), "packet": neutral_packet(facts),
               "status": "UNKNOWN"}
        try:
            result = invoke(PORTS[model], ids[model], row["packet"], budget)
        except ProtocolFailure as exc:
            row.update(status="UNKNOWN", error_type=exc.kind, error=str(exc),
                       raw_response=exc.raw, status_code=exc.status_code)
            archive["rows"].append(row)
            archive["attempted_calls"] += 1
            archive.update(status="UNKNOWN", stop_reason=exc.kind)
            archive["cpu_process_ms"] = round((time.process_time() - cpu_start) * 1000)
            archive["wall_ms"] = round((time.perf_counter() - wall_start) * 1000)
            atomic_write(output, archive)
            return archive
        row.update(result)
        if result["completion_status"] == "INCOMPLETE":
            row["status"] = "PARTIAL"
        else:
            row["status"] = "VERIFIED" if result["observed"] == row["expected"] else "FALSIFIED"
        archive["rows"].append(row)
        archive["attempted_calls"] += 1
        atomic_write(output, archive)
    any_bad = any(row["status"] == "FALSIFIED" for row in archive["rows"])
    any_incomplete = any(row["status"] == "PARTIAL" for row in archive["rows"])
    archive["status"] = "FALSIFIED" if any_bad else "PARTIAL" if any_incomplete else "VERIFIED"
    archive["cpu_process_ms"] = round((time.process_time() - cpu_start) * 1000)
    archive["wall_ms"] = round((time.perf_counter() - wall_start) * 1000)
    summary = {}
    for model in PORTS:
        for budget in BUDGETS:
            group = [r for r in archive["rows"] if r["model"] == model and r["budget"] == budget]
            complete = [r for r in group if r["completion_status"] == "COMPLETE"]
            summary[f"{model}/{budget}"] = {
                "complete": len(complete), "planned": len(group),
                "correct": sum(r["status"] == "VERIFIED" for r in complete),
            }
    archive["summary"] = summary
    atomic_write(output, archive)
    return archive


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("oracle-only", "transport-check", "live"), required=True)
    parser.add_argument("--transport-archive", default="R27.003-P7-transport.json")
    parser.add_argument("--output", default="R27.003-P7-live.json")
    args = parser.parse_args()
    if args.mode == "oracle-only":
        rows = validate_fixtures()
        print(json.dumps({"mode": args.mode, "fixtures": len(rows),
                          "expected": [oracle(facts) for _, facts in rows],
                          "network_calls": 0}, ensure_ascii=False))
        return 0
    if args.mode == "transport-check":
        result = transport_check(args.transport_archive)
    else:
        result = live_run(args.transport_archive, args.output)
    print(json.dumps({"mode": args.mode, "status": result["status"],
                      "attempted": result.get("attempted_calls", len(result.get("rows", []))),
                      "stop_reason": result.get("stop_reason")}, ensure_ascii=False))
    return 0 if result["status"] in ("VERIFIED", "PARTIAL", "FALSIFIED") else 2


if __name__ == "__main__":
    raise SystemExit(main())
