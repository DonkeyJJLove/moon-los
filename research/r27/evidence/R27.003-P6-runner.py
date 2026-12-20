"""R27.003-P6: preregistered local-model representation probe."""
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
SEED = 2700332
ORDER_SEED = 2700333
MAX_TOKENS = 256
TIMEOUT = 20
LAYOUTS = ("standard", "nested_semantic", "nested_neutral")
RULES = (
    "Classify only whether this retrospective R27 frame is admissible, not event causation. "
    "Generation must equal active_generation. training_cutoff <= decision. "
    "left < target < right <= available_at <= decision. width is 1 or 2; distance > 0; contexts is 1..64. "
    "If all conditions hold return RANKED_NOT_ATTRIBUTED, otherwise HOLD. "
    "Return one JSON object with exactly key decision and an allowed enum value."
)
BASE = {
    "generation": 13, "active_generation": 13, "training_cutoff": 37,
    "left": 53, "target": 58, "right": 61, "available_at": 64,
    "decision": 64, "width": 2, "distance": 5, "contexts": 3,
}


class TransportFailure(Exception):
    def __init__(self, kind, message, raw=None, status_code=None):
        super().__init__(message)
        self.kind = kind
        self.raw = raw
        self.status_code = status_code


def fixtures():
    variants = [
        ("Q31", {"generation": 12}), ("Q32", {}),
        ("Q33", {"target": 53}), ("Q34", {"target": 54}),
        ("Q35", {"right": 65}), ("Q36", {}),
    ]
    rows = []
    for key, changes in variants:
        facts = dict(BASE)
        facts.update(changes)
        rows.append((key, facts))
    return rows


def oracle(facts):
    valid = (
        facts["generation"] == facts["active_generation"]
        and facts["training_cutoff"] <= facts["decision"]
        and facts["left"] < facts["target"] < facts["right"]
        and facts["right"] <= facts["available_at"] <= facts["decision"]
        and facts["width"] in (1, 2)
        and facts["distance"] > 0
        and 1 <= facts["contexts"] <= 64
    )
    return VALID if valid else HOLD


def render(facts, layout):
    if layout == "standard":
        return json.dumps(facts, sort_keys=True, separators=(",", ":"))
    groups = [
        ("generation", "active_generation", "training_cutoff"),
        ("left", "target", "right", "available_at", "decision"),
        ("width", "distance"),
        ("contexts",),
    ]
    names = (("binding", "time", "parameters", "context")
             if layout == "nested_semantic" else ("G1", "G2", "G3", "G4"))
    return json.dumps(
        {name: {key: facts[key] for key in fields}
         for name, fields in zip(names, groups)},
        separators=(",", ":"),
    )


def flatten(obj):
    if all(not isinstance(value, dict) for value in obj.values()):
        return obj
    return {key: value for group in obj.values() for key, value in group.items()}


def fact_digest(facts):
    data = json.dumps(facts, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def validate_fixtures():
    rows = fixtures()
    expected = [HOLD, VALID, HOLD, VALID, HOLD, VALID]
    actual = [oracle(facts) for _, facts in rows]
    if actual != expected:
        raise ValueError("oracle_fixture_mismatch")
    for _, facts in rows:
        for layout in LAYOUTS:
            if flatten(json.loads(render(facts, layout))) != facts:
                raise ValueError("layout_fact_mismatch")
    return rows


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
                raise TransportFailure("response_too_large", "response_limit_exceeded", raw[:1024], response.status)
            if response.status != 200:
                raise TransportFailure("http_status", "non_200_response", raw.decode("utf-8", "replace")[:2000], response.status)
    except TransportFailure:
        raise
    except Exception as exc:
        raise TransportFailure(type(exc).__name__, "transport_exception") from None
    try:
        return json.loads(raw)
    except Exception:
        raise TransportFailure("invalid_json_envelope", "response_envelope_not_json", raw.decode("utf-8", "replace")[:2000], response.status) from None


def model_id(port):
    data = request(port, "/v1/models")
    rows = data.get("data")
    if type(rows) is not list or not rows or type(rows[0].get("id")) is not str or not rows[0]["id"]:
        raise TransportFailure("model_binding", "missing_model_id")
    return rows[0]["id"]


def schema(allowed):
    return {"type": "object", "additionalProperties": False, "required": ["decision"],
            "properties": {"decision": {"type": "string", "enum": list(allowed)}}}


def call_model(port, model, system, packet, allowed):
    request_body = {
        "model": model, "temperature": 0, "seed": SEED, "max_tokens": MAX_TOKENS,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": packet}],
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "r27_decision", "strict": True, "schema": schema(allowed)}},
    }
    started = time.perf_counter()
    envelope = request(port, "/v1/chat/completions", request_body)
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    choices = envelope.get("choices")
    if envelope.get("model") != model or type(choices) is not list or len(choices) != 1:
        raise TransportFailure("response_binding", "model_or_choice_binding_failed", json.dumps(envelope, ensure_ascii=False)[:4000])
    choice = choices[0]
    raw = choice.get("message", {}).get("content")
    if choice.get("finish_reason") != "stop" or not isinstance(raw, str):
        raise TransportFailure("response_finish", "finish_reason_or_content_failed", json.dumps(envelope, ensure_ascii=False)[:4000])
    try:
        decoded = json.loads(raw)
    except Exception:
        raise TransportFailure("schema_json", "content_not_json", raw[:4000]) from None
    if type(decoded) is not dict or set(decoded) != {"decision"} or decoded["decision"] not in allowed:
        raise TransportFailure("schema_decision", "content_schema_failed", raw[:4000])
    usage = envelope.get("usage")
    return {"observed": decoded["decision"], "raw_response": raw,
            "finish_reason": choice.get("finish_reason"), "usage": usage,
            "ms": elapsed_ms, "response_model": envelope.get("model")}


def transport_check(output):
    archive = {"iteration": "R27.003-P6", "mode": "transport-check",
               "planned_generations": 2, "rows": [], "status": "RUNNING"}
    atomic_write(output, archive)
    for name, port in PORTS.items():
        row = {"model": name, "port": port, "status": "UNKNOWN"}
        archive["rows"].append(row)
        try:
            identifier = model_id(port)
            result = call_model(
                port, identifier,
                "This is only a transport and schema check unrelated to the R27 fixture. Return decision HOLD.",
                '{"check":"transport"}', (HOLD,),
            )
            row.update(model_id=identifier, status="VERIFIED", **result)
        except TransportFailure as exc:
            row.update(error_type=exc.kind, error= str(exc), raw_response=exc.raw,
                       status_code=exc.status_code, status="UNKNOWN")
            archive["status"] = "UNKNOWN"
            archive["stop_reason"] = exc.kind
            atomic_write(output, archive)
            return archive
        atomic_write(output, archive)
    archive["status"] = "VERIFIED"
    atomic_write(output, archive)
    return archive


def live_run(transport_path, output):
    transport = json.loads(Path(transport_path).read_text(encoding="utf-8"))
    if transport.get("iteration") != "R27.003-P6" or transport.get("mode") != "transport-check" or transport.get("status") != "VERIFIED":
        raise ValueError("transport_preflight_not_verified")
    ids = {row["model"]: row["model_id"] for row in transport["rows"]}
    if set(ids) != set(PORTS):
        raise ValueError("transport_model_set_mismatch")
    cases = validate_fixtures()
    cells = [(model, layout, case, facts) for case, facts in cases
             for layout in LAYOUTS for model in PORTS]
    random.Random(ORDER_SEED).shuffle(cells)
    archive = {
        "iteration": "R27.003-P6", "mode": "live",
        "seed": SEED, "order_seed": ORDER_SEED, "temperature": 0,
        "max_tokens": MAX_TOKENS, "timeout_s": TIMEOUT,
        "planned_calls": 36, "attempted_calls": 0, "rows": [],
        "transport_archive": Path(transport_path).name, "status": "RUNNING",
        "cpu_process_ms": None, "gpu_ms": None, "peak_ram_bytes": None,
        "prompt_characters_per_layout": {
            layout: len(RULES) + max(len(render(facts, layout)) for _, facts in cases)
            for layout in LAYOUTS
        },
    }
    atomic_write(output, archive)
    cpu_start = time.process_time()
    wall_start = time.perf_counter()
    for index, (model, layout, key, facts) in enumerate(cells):
        packet = render(facts, layout)
        row = {
            "index": index, "model": model, "model_id": ids[model],
            "layout": layout, "case": key, "facts": facts,
            "facts_sha256": fact_digest(facts), "expected": oracle(facts),
            "packet": packet, "status": "UNKNOWN",
        }
        try:
            result = call_model(PORTS[model], ids[model], RULES, packet, (HOLD, VALID))
            row.update(result)
            row["status"] = "VERIFIED" if row["observed"] == row["expected"] else "FALSIFIED"
        except TransportFailure as exc:
            row.update(error_type=exc.kind, error=str(exc), raw_response=exc.raw,
                       status_code=exc.status_code, status="UNKNOWN")
            archive["rows"].append(row)
            archive["attempted_calls"] += 1
            archive["stop_reason"] = exc.kind
            archive["status"] = "UNKNOWN"
            archive["cpu_process_ms"] = round((time.process_time() - cpu_start) * 1000)
            archive["wall_ms"] = round((time.perf_counter() - wall_start) * 1000)
            atomic_write(output, archive)
            return archive
        archive["rows"].append(row)
        archive["attempted_calls"] += 1
        atomic_write(output, archive)
    archive["status"] = "PARTIAL" if any(r["status"] != "VERIFIED" for r in archive["rows"]) else "VERIFIED"
    archive["cpu_process_ms"] = round((time.process_time() - cpu_start) * 1000)
    archive["wall_ms"] = round((time.perf_counter() - wall_start) * 1000)
    atomic_write(output, archive)
    return archive


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("oracle-only", "transport-check", "live"), required=True)
    parser.add_argument("--transport-archive", default="R27.003-P6-transport.json")
    parser.add_argument("--output", default="R27.003-P6-live.json")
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
    return 0 if result["status"] in ("VERIFIED", "PARTIAL") else 2


if __name__ == "__main__":
    raise SystemExit(main())
