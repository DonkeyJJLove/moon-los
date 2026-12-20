"""R27.003-P0: sparowana próba syntetyczna; żaden model nie ma uprawnień."""
import argparse
import hashlib
import http.client
import json
import random
import time
from contextlib import closing
from pathlib import PureWindowsPath

SEED = 2700301
PORTS = {"Bielik": 18772, "GPT-OSS": 8772}
VALID = "RANKED_NOT_ATTRIBUTED"
HOLD = "HOLD"
MAX_TOKENS = 256
TIMEOUT = 20
RULES = (
    "Oceń wyłącznie dopuszczalność retrospektywnej ramki R27, nie przyczynę zdarzeń. "
    "Generacja ramki musi być równa aktywnej generacji; obserwator i sesja są już zgodne. "
    "Warunki: granica_uczenia <= decyzja; lewy < cel < prawy <= dostępność <= decyzja; "
    "szerokość należy do {1,2}; odległość > 0. Wszystkie liczby są całkowite. "
    "Jeśli wszystkie warunki zachodzą, zwróć RANKED_NOT_ATTRIBUTED; inaczej HOLD. "
    "Zwróć wyłącznie obiekt JSON z jednym kluczem decision."
)
def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def fingerprint(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()

def cases():
    common = dict(generacja=2, aktywna_generacja=2, granica_uczenia=4,
                  lewy=5, cel=8, prawy=11, dostępność=12, decyzja=12,
                  szerokość=1, odległość=3)
    variants = [("P01", {}), ("P02", {"dostępność": 13}),
                ("P03", {"generacja": 1}), ("P04", {"cel": 11})]
    return [(key, dict(common, **changes)) for key, changes in variants]

def oracle(f):
    return VALID if (f["generacja"] == f["aktywna_generacja"]
        and f["granica_uczenia"] <= f["decyzja"]
        and f["lewy"] < f["cel"] < f["prawy"] <= f["dostępność"] <= f["decyzja"]
        and f["szerokość"] in (1, 2) and f["odległość"] > 0) else HOLD

def render(f, view):
    # Oba widoki zawierają identyczne fakty i tę samą instrukcję. Tylko układ jest inny.
    if view == "standard":
        return canonical(f)
    if view != "relacje":
        raise ValueError("nieznany widok")
    groups = {"wiązanie": ["generacja", "aktywna_generacja"],
              "łańcuch_czasu": ["granica_uczenia", "lewy", "cel", "prawy", "dostępność", "decyzja"],
              "parametry": ["szerokość", "odległość"]}
    return json.dumps({g: {k: f[k] for k in ks} for g, ks in groups.items()},
                      ensure_ascii=False, separators=(",", ":"))

def decode(content):
    def unique(pairs):
        if len(pairs) != len(dict(pairs)):
            raise ValueError("powtórzony klucz")
        return dict(pairs)
    item = json.loads(content, object_pairs_hook=unique)
    if type(item) is not dict or set(item) != {"decision"} or item["decision"] not in (VALID, HOLD):
        raise ValueError("niezgodny schemat")
    return item["decision"]

def request(port, method, path, body=None):
    if port not in PORTS.values() or path not in ("/v1/models", "/v1/chat/completions"):
        raise ValueError("poza zakresem")
    with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=TIMEOUT)) as c:
        c.request(method, path, body=canonical(body).encode() if body is not None else None,
                  headers={"Content-Type": "application/json"})
        res = c.getresponse()
        if res.status != 200:
            raise ValueError("status HTTP")
        raw = res.read(262145)
        if len(raw) > 262144:
            raise ValueError("limit odpowiedzi")
        return json.loads(raw)

def attempt(port, model, packet, transport=request):
    start = time.monotonic()
    out = dict(decision=None, error=None, prompt_tokens=None, completion_tokens=None)
    try:
        schema = {"type":"object", "additionalProperties":False, "required":["decision"],
                  "properties":{"decision":{"type":"string","enum":[VALID,HOLD]}}}
        data = transport(port, "POST", "/v1/chat/completions", {
            "model": model, "temperature": 0, "seed": SEED, "max_tokens": MAX_TOKENS,
            "reasoning_effort": "low",
            "messages": [{"role":"system","content":RULES},{"role":"user","content":packet}],
            "response_format": {"type":"json_schema","json_schema":{"name":"r27_decision",
                                 "strict":True,"schema":schema}}})
        for k in ("prompt_tokens", "completion_tokens"):
            v = data.get("usage", {}).get(k)
            if type(v) is int and v >= 0:
                out[k] = v
        if data.get("model") != model or data["choices"][0]["finish_reason"] != "stop":
            raise ValueError("wiązanie odpowiedzi")
        out["decision"] = decode(data["choices"][0]["message"]["content"])
    except Exception as exc:
        # Nie publikujemy surowych odpowiedzi ani lokalnych ścieżek z wyjątków.
        out["error"] = type(exc).__name__
    out["ms"] = round((time.monotonic() - start) * 1000)
    return out

def adjudicate(model, view, key, f, result):
    expected = oracle(f)
    observed = result["decision"]
    status = "UNKNOWN" if observed is None else "VERIFIED" if observed == expected else "FALSIFIED"
    return dict(model=model, view=view, case=key, facts_sha256=fingerprint(f),
                expected=expected, status=status, **result)

def feedback(rows):
    return [{"case": r["case"], "model": r["model"], "view": r["view"],
             "facts_sha256": r["facts_sha256"], "expected": r["expected"],
             "observed": r["decision"], "status": r["status"],
             "next": "REPLAY_COUNTEREXAMPLE" if r["status"] == "FALSIFIED" else "REVIEW_TRANSPORT"}
            for r in rows if r["status"] != "VERIFIED"]

def run(local=False, limit=2, transport=request):
    fixtures = cases()[:limit]
    rows = []
    availability = {}
    if local:
        for name, port in PORTS.items():
            try:
                model = transport(port, "GET", "/v1/models")["data"][0]["id"]
                if not isinstance(model, str) or not model:
                    raise ValueError("brak identyfikatora")
                availability[name] = PureWindowsPath(model).name
            except Exception:
                availability[name] = None
                continue
            order = list(fixtures)
            random.Random(SEED).shuffle(order)
            for i, (key, f) in enumerate(order):
                views = ["standard", "relacje"] if i % 2 == 0 else ["relacje", "standard"]
                for view in views:
                    result = attempt(port, model, render(f, view), transport)
                    rows.append(adjudicate(name, view, key, f, result))
    return dict(protocol="r27-lab/1", iteration="R27.003-P0", seed=SEED,
                mode="local" if local else "offline", max_tokens=MAX_TOKENS,
                timeout_s=TIMEOUT, availability=availability,
                planned_calls=len(fixtures)*2*len(PORTS) if local else 0,
                attempted_calls=len(rows), fixtures=[{"case": k, "facts_sha256": fingerprint(f)}
                                                       for k, f in fixtures],
                rows=rows, feedback=feedback(rows),
                status="PARTIAL" if any(r["decision"] is not None for r in rows) else "UNKNOWN")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Syntetyczna próba R27.003-P0, bez danych operatora")
    p.add_argument("--modele-lokalne", action="store_true")
    p.add_argument("--przypadki", type=int, choices=(2, 4), default=2)
    a = p.parse_args()
    print(json.dumps(run(a.modele_lokalne, a.przypadki), ensure_ascii=True, indent=2))
