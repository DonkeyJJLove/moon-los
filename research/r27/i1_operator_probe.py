"""I1.06: isolated operator backend with live-acquired, frozen Windows evidence.

Raw records and model replies stay in the local process. No installation,
database, monitor, channel changes, or external endpoint. The alert envelope
has no active rules or historical operator sources; read scope is independently
qualified by the I1.05 acquisition probe.
"""
import ast
import copy
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys
import time
import types

CANDIDATE_SHA256 = "bfeb3846af8cd6ac26ab186cf0c04a120ae594e09b2110e6ce566955a3341a52"
EXPERIMENT_SHA256 = "4756fe99448f7bf219efa7ae814e6edae39f5354af8f22c45abafe02d1580fbc"
READINESS_SHA256 = "ae8ebc13bee0d0a85ff81a8a4f1feb9016ff79c3f8b59e1635198b8888f4b2a6"
NATIVE_SHA256 = "f1e7432251dde755b85a5597f46b9eb2e25c70ebd660954c6b33d9db26588c8d"
MAX_POSTS = 16
MAX_HTTP = 32
MAX_WALL_SECONDS = 100
CASE_SECONDS = 45
HORIZONS = (60, 300, 900)


def load_candidate(engine, source, *, candidate_only=False, native_bielik=False):
    if native_bielik and not candidate_only:
        raise ValueError("native mode requires candidate_only")
    expected = (NATIVE_SHA256,) if native_bielik else (EXPERIMENT_SHA256, READINESS_SHA256) if candidate_only else (CANDIDATE_SHA256,)
    if hashlib.sha256(source).hexdigest() not in expected:
        raise ValueError("candidate digest mismatch")
    sys.path.insert(0, str(pathlib.Path(engine).resolve(strict=True)))
    module = types.ModuleType("i1_pinned_candidate")
    exec(compile(source, "<pinned candidate>", "exec"), module.__dict__)
    return module


def frozen_windows(h, p, end):
    from observation_time_fix import observation_stamp
    from evidence_graph_fix import reference_connections
    production, reference, results = {}, {}, {}
    for seconds in HORIZONS:
        rows = h.event_slice(p.utc_string(end), seconds)
        raw = [p.xml_record(json.loads(line)) for line in
               p.powershell(p.RAW, end - dt.timedelta(seconds=seconds), end).splitlines() if line]
        result = p.compare(rows, raw, h.connections, reference_connections, observation_stamp)
        if result["edge_comparison"] != "MATCH" or result["state"] == "HOLD":
            return None, None, results | {seconds: result}
        production[seconds], reference[seconds], results[seconds] = rows, raw, result
    return production, reference, results


def expected_edges(actual, raw, reference_connections):
    # The report indexes records by first appearance across horizons.
    seen, ref = {}, {}
    for seconds in HORIZONS:
        for record in actual[seconds]:
            if "gap" not in record:
                seen[record["log"], record["record"]] = record
        for record in raw[seconds]:
            if "gap" not in record:
                ref[record["log"], record["record"]] = record
    keys = list(ref)
    indices = {k: i for i, k in enumerate(seen, 1)}
    if seen.keys() != ref.keys():
        raise ValueError("independent window union differs")
    return {(indices[keys[i-1]], indices[keys[j-1]])
            for i, j in reference_connections(list(ref.values()))}


def extract_report(report):
    """No free text or record IDs in the public output."""
    first = report.splitlines()[0]
    status = ("VERIFIED" if first.startswith("POTWIERDZONE RELACJE") else
              "NO_RELATION" if first.startswith("BRAK POTWIERDZONEJ RELACJI") else
              "NO_EVENTS" if first.startswith("BRAK ZDARZEŃ") else
              "HOLD" if first.startswith("HOLD") else "UNKNOWN")
    def pairs(prefix):
        line = next((x[len(prefix):] for x in report.splitlines() if x.startswith(prefix)), None)
        if line is None:
            return set()
        return {tuple(x) for x in ast.literal_eval(line)}
    structure = pairs("Relacje strukturalne: ")
    consensus = pairs("Verified consensus: ")
    graph = next((x for x in report.splitlines() if x.startswith("KRAWĘDZIE  ")), "")
    graph_pairs = {(int(a), int(b)) for a, b in re.findall(r"E(\d+) -> E(\d+)", graph)}
    return status, structure, consensus, graph_pairs


def run_case(h, rows, end, expected, transport_counts, *, expected_status, require_silent, candidate_only=False, native_bielik=False):
    before = transport_counts.copy()
    start = time.monotonic()
    scopes = []
    def fetch(_utc, seconds):
        scopes.append(seconds)
        return copy.deepcopy(rows[seconds])
    options = {"candidate_only": True} if candidate_only else {}
    if native_bielik:
        options["native_bielik"] = True
    report = h.investigate({"utc": end, "rules": [], "sources": []},
                           fetch=fetch, max_seconds=CASE_SECONDS, **options)
    status, structural, consensus, graph = extract_report(report)
    delta = {k: transport_counts[k] - before[k] for k in before}
    result = {
        "status": status, "expected_status": expected_status,
        "expected_edges": len(expected), "structural_edges": len(structural),
        "consensus_edges": len(consensus), "graph_edges": len(graph),
        "exact_structural_and_graph_match": expected == structural == graph,
        "consensus_matches": consensus == expected,
        "requests": delta, "scopes": scopes,
        "elapsed_ms": round((time.monotonic()-start)*1000),
    }
    attempts = next((x[len("Próby modeli: "):] for x in report.splitlines()
                     if x.startswith("Próby modeli: ")), "[]")
    rejected = next((x[len("Odrzucone twierdzenia modeli: "):] for x in report.splitlines()
                     if x.startswith("Odrzucone twierdzenia modeli: ")), "[]")
    outcomes = ast.literal_eval(attempts)
    result["model_attempts"] = {name: {"reply": sum(x[0]==name and x[2]=="reply" for x in outcomes),
                                        "nonreply": sum(x[0]==name and x[2]!="reply" for x in outcomes)}
                                for name in ("Bielik", "GPT-OSS")}
    result["model_reply_attempts"] = sum(x[2] == "reply" for x in outcomes)
    result["model_nonreply_attempts"] = sum(x[2] != "reply" for x in outcomes)
    result["rejected_claims"] = len(ast.literal_eval(rejected))
    readiness = next((x[len("Gotowość modeli: "):] for x in report.splitlines()
                      if x.startswith("Gotowość modeli: ")), "[]")
    result["inventory_readiness"] = dict(ast.literal_eval(readiness))
    if result["inventory_readiness"] and any(v!="ready" for v in result["inventory_readiness"].values()):
        result["unavailable_inventory_gate_pass"] = (
            status=="HOLD" and delta["POST"]==0 and
            result["exact_structural_and_graph_match"] and not consensus)
    result["pass"] = (status == expected_status and result["exact_structural_and_graph_match"]
                      and (status != "VERIFIED" or result["consensus_matches"])
                      and (not require_silent or not any(delta.values()))
                      and scopes == list(HORIZONS))
    return result


def execute(engine, source, p, *, candidate_only=False, native_bielik=False):
    h = load_candidate(engine, source, candidate_only=candidate_only, native_bielik=native_bielik)
    from evidence_graph_fix import reference_connections
    end = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0)-dt.timedelta(minutes=1)
    results, acquisition = {}, {}
    budget = {"GET": 0, "POST": 0, "blocked": 0}
    routes = {}
    started = time.monotonic()
    transport = h.request
    from threading import Lock
    lock = Lock()
    allowed_ports = set(h.PORTS.values())
    def controlled(port, method, path, timeout, body=None):
        with lock:
            left = MAX_WALL_SECONDS-(time.monotonic()-started)
            ordinary = (method, path) in {("GET", "/v1/models"), ("POST", "/v1/chat/completions")}
            native = native_bielik and port == h.PORTS["Bielik"] and (method, path) in {
                ("POST", "/apply-template"), ("POST", "/completion")}
            if (port not in allowed_ports or not (ordinary or native)
                or budget["GET"] + budget["POST"] >= MAX_HTTP
                or (method == "POST" and budget["POST"] >= MAX_POSTS) or left <= 0):
                budget["blocked"] += 1
                raise ValueError("probe transport limit")
            budget[method] += 1
            route = next(n for n, value in h.PORTS.items() if value == port) + " " + method + " " + path
            routes[route] = routes.get(route, 0) + 1
        return transport(port, method, path, min(timeout, left), body)
    h.request = controlled

    recent, recent_raw, acquisition["recent"] = frozen_windows(h, p, end)
    if recent is not None:
        edges = expected_edges(recent, recent_raw, reference_connections)
        if not edges:
            expected = "NO_RELATION" if any("gap" not in r for r in recent[900]) else "NO_EVENTS"
            results["recent"] = run_case(h, recent, p.utc_string(end), edges, budget,
                                         expected_status=expected, require_silent=True, candidate_only=candidate_only, native_bielik=native_bielik)
        else:
            results["recent"] = {"status": "NOT_RUN", "reason": "recent anchor has relations"}
    anchor = p.powershell(p.ANCHOR, end-dt.timedelta(days=7), end).strip()
    if anchor and time.monotonic()-started < MAX_WALL_SECONDS:
        t = dt.datetime.fromisoformat(anchor.replace("Z", "+00:00")) + dt.timedelta(seconds=1)
        if t <= end:
            bits, raw, acquisition["bits_completion"] = frozen_windows(h, p, t)
            if bits is not None:
                edges = expected_edges(bits, raw, reference_connections)
                if edges:
                    results["relation"] = run_case(h, bits, p.utc_string(t), edges, budget,
                                                    expected_status="VERIFIED", require_silent=False, candidate_only=candidate_only, native_bielik=native_bielik)
                    lost = {s: [r for r in bits[s] if r.get("log") != p.BITS and r.get("gap") != p.BITS]
                            + [{"gap": p.BITS, "why": "inaccessible"}] for s in HORIZONS}
                    # This loss is injected only into the local copy. Don't
                    # make extra model requests if non-BITS relations remain.
                    union = {}
                    for s in HORIZONS:
                        for r in lost[s]:
                            if "gap" not in r:
                                union[r["log"], r["record"]] = r
                    if not h.connections(union):
                        results["loss"] = run_case(h, lost, p.utc_string(t), set(), budget,
                                                   expected_status="HOLD", require_silent=True, candidate_only=candidate_only, native_bielik=native_bielik)
                    if (time.monotonic()-started < MAX_WALL_SECONDS-CASE_SECONDS
                        and budget["POST"] <= MAX_POSTS//2):
                        results["recovery"] = run_case(h, bits, p.utc_string(t), edges, budget,
                                                        expected_status="VERIFIED", require_silent=False, candidate_only=candidate_only, native_bielik=native_bielik)
                    else:
                        results["recovery"] = {"status": "NOT_RUN", "reason": "probe budget"}
    return {"schema": "R27-I1-operator/1", "cases": results, "acquisition": acquisition,
            "transport": budget, "routes": routes, "native_bielik": native_bielik, "duration_ms": round((time.monotonic()-started)*1000),
            "candidate_sha256": hashlib.sha256(source).hexdigest(), "candidate_only": candidate_only, "raw_records_exported": False,
            "physical_source_modified": False, "actual_operator_envelope": False}


if __name__ == "__main__":
    try:
        import i1_live_probe
        args=sys.argv[1:]
        if args[2:] not in ([], ["--candidate-only"], ["--candidate-only", "--native-bielik"]) or len(args)<2:
            raise ValueError("engine, candidate, optional --candidate-only --native-bielik")
        engine, candidate = args[:2]
        print(json.dumps(execute(engine, pathlib.Path(candidate).read_bytes(), i1_live_probe, candidate_only=len(args)>=3, native_bielik=len(args)==4), sort_keys=True))
    except Exception as exc:
        print(json.dumps({"state": "HOLD", "error_type": type(exc).__name__}))
        sys.exit(1)
