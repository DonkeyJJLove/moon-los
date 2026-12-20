"""R27.003-P27. Kontrola kolejności krawędzi w niezmienionym pakiecie."""
import argparse
import hashlib
import json
import random
import runpy
import sys
import time
from pathlib import Path, PureWindowsPath

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from reconstruction27 import GuardedKernel, EdgeContext, Frame

P26 = runpy.run_path(str(HERE / "R27.003-P26-runner.py"))
L = P26["L"]
SEED, ORDER = 2700942, 2700981
ARMS = ("last", "first")
GROUPS = ("flat", "nested")
MODELS = ("Bielik", "GPT-OSS")
H, V = L.HOLD, L.VALID


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def fixtures():
    out = {}
    for j in range(25):
        left = 8500 + 2*j
        for offset in (0, 1):
            out[f"Q{719+2*j+offset}"] = dict(
                generation=854+j, active_generation=854+j, training_cutoff=2600+j,
                left=left, target=left+5, right=left+13-offset, available_at=left+12,
                decision=left+13, width=1+j%2, distance=475+j, contexts=30+j)
    return out


def packet(f, group, arm):
    check(arm in ARMS, "arm")
    base = P26["packet"](f, group, "true")
    if arm == "last":
        return base
    obj = json.loads(base)
    edges = obj["relations"]
    edges.insert(0, edges.pop())
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def validate():
    old = runpy.run_path(str(HERE / "R27.003-P25-runner.py"))["fixtures"]() + P26["fixtures"]()
    fs = fixtures()
    check(list(fs) == [f"Q{i}" for i in range(719, 769)], "ids")
    check(len({tuple(sorted(f.items())) for f in fs.values()}) == 50, "duplicates")
    for i, (k, f) in enumerate(fs.items()):
        check(all(k != name and f != prior for name, prior in old), "overlap")
        expected = V if i % 2 else H
        kernel = GuardedKernel({0:{1:2}, 1:{0:1}}, "lab", "P27", f["training_cutoff"])
        edge = EdgeContext(1, 0, 1, f["distance"], f["left"], f["right"], f["available_at"])
        frame = Frame(kernel.binding, f["target"], f["decision"], f["width"], (edge,))
        check(kernel.query(frame).status == L.oracle(f) == expected, "oracle")
        for group in GROUPS:
            a, b = [json.loads(packet(f, group, arm)) for arm in ARMS]
            check(P26["flatten_packet"](a) == f and a["facts"] == b["facts"], "facts")
            check(a["padding"] == b["padding"] == "", "padding")
            check(a != b and b["relations"] == a["relations"][2:] + a["relations"][:2], "order")
            check(b["relations"][0] == dict(source="right", operator="<=", target="available_at"), "edge")
    return fs


def schedule(fs):
    blocks = [(m, k, g, (i+j+t)%2) for i,k in enumerate(fs)
              for j,g in enumerate(GROUPS) for t,m in enumerate(MODELS)]
    random.Random(ORDER).shuffle(blocks)
    return [(m,k,g,arm) for m,k,g,start in blocks for arm in ARMS[::1-2*start]]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def elapsed(cpu, wall):
    return dict(cpu_ms=round((time.process_time()-cpu)*1000, 3),
                wall_ms=round((time.perf_counter()-wall)*1000, 3))


def stats(rows):
    fa = sum(r["expected"] == H and r["observed"] == V for r in rows)
    fh = sum(r["expected"] == V and r["observed"] == H for r in rows)
    return dict(FA=fa, FH=fh, exact=len(rows)-fa-fh, BER=(fa+fh)/50,
                HOLD=sum(r["observed"] == H for r in rows),
                p99_ms=max(r["ms"] for r in rows),
                **{t:sum(r["usage"][t] for r in rows) for t in ("prompt_tokens","completion_tokens")})


def summarize(rows):
    fs = fixtures()
    idx = {}
    for r in rows:
        key = (r["model"], r["case"], r["group"], r["arm"])
        check(key not in idx and r["expected"] == L.oracle(fs[key[1]]), "identity")
        idx[key] = r
    check(set(idx) <= set(schedule(fs)), "foreign")
    metrics, panels = {}, {}
    for m in MODELS:
        for g in GROUPS:
            pairs = [[idx.get((m,k,g,a)) for a in ARMS] for k in fs]
            if any(not r or r["completion_status"] != "COMPLETE" or r["observed"] not in (H,V)
                   for pair in pairs for r in pair):
                continue
            if any(x["usage"].get("prompt_tokens") != y["usage"].get("prompt_tokens")
                   or not x["usage"].get("prompt_tokens") for x,y in pairs):
                continue
            base, new = [stats(col) for col in zip(*pairs)]
            metrics[m+"."+g] = dict(last=base, first=new,
                changed=[x["case"] for x,y in pairs if x["observed"] != y["observed"]])
            if m == "Bielik":
                panels[g] = base["FA"]-new["FA"] >= 8 and new["FH"]-base["FH"] <= 5
    status = ("FALSIFIED","PARTIAL","VERIFIED")[sum(panels.values())] if len(panels)==2 else "UNKNOWN"
    return dict(H1=status, panels=panels, metrics=metrics)

def generate(port, model, text):
    L.SEED, L.MAX_TOKENS, L.RULES = SEED, 1024, P26["BASE"]
    result = L.invoke(port, model, text)
    if result["completion_status"] == "COMPLETE":
        from research.r27.laboratorium import decode
        content = json.loads(result["raw_response"])["choices"][0]["message"]["content"]
        check(decode(content) == result["observed"], "schema")
    return {k:result[k] for k in ("observed","completion_status","usage","ms")}


def run(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    out = folder / "live.json"
    a = dict(iteration="R27.003-P27", seed=SEED, order_seed=ORDER, status="RUNNING",
             transport={}, tokens=[], rows=[], gpu=None, ram=None,
             runner_sha256=sha(Path(__file__).read_bytes()))
    try:
        start = time.process_time(), time.perf_counter()
        fs = validate()
        cells = schedule(fs)
        a["validation"] = elapsed(*start)
        ids = {}
        for m in MODELS:
            port = L.PORTS[m]
            ids[m] = L.request(port, "/v1/models")["data"][0]["id"]
            name = PureWindowsPath(ids[m]).name
            check(("bielik" if m == "Bielik" else "gpt-oss") in name.lower(), "model")
            probe = generate(port, ids[m], '{"probe":"transport"}')
            a["transport"][m] = dict(name=name, **probe)
            check(probe["observed"] == H, "transport")
        start = time.process_time(), time.perf_counter()
        texts = []
        for i,(m,k,g,arm) in enumerate(cells):
            text = packet(fs[k],g,arm)
            n = L.token_count(L.PORTS[m],text)
            texts.append(text)
            a["tokens"].append(dict(model=m, case=k, group=g, arm=arm,
                                    packet_tokens=n, sha256=sha(text.encode())))
            check(n > 0 and (i%2 == 0 or a["tokens"][-2]["packet_tokens"] == n), "match")
        check(len(set(cells)) == len(cells) == 400, "matrix")
        a["preparation"] = elapsed(*start)
        L.atomic(folder / "manifest.json", a["tokens"])
        a["manifest_sha256"] = sha((folder / "manifest.json").read_bytes())
        L.atomic(out, a)
        start = time.process_time(), time.perf_counter()
        for i,(m,k,g,arm) in enumerate(cells):
            a["attempted"] = i+1
            r = generate(L.PORTS[m], ids[m], texts[i])
            a["rows"].append(dict(model=m,case=k,group=g,arm=arm,expected=L.oracle(fs[k]),**r))
            L.atomic(out, a)
        a["inference"] = elapsed(*start)
        a.update(summarize(a["rows"]))
        a["status"] = a["H1"] if len(a["metrics"]) == 4 else "PARTIAL"
    except Exception as exc:
        a.update(status="UNKNOWN", error=getattr(exc,"kind",type(exc).__name__),
                 reason=str(exc)[:80] if type(exc) is ValueError else None)
        raise
    finally:
        L.atomic(out, a)
        L.atomic(folder / "receipt.json", dict(sha256=sha(out.read_bytes()), rows=len(a["rows"])))
    return a


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--live", type=Path)
    opt = cli.parse_args()
    if opt.live:
        data = run(opt.live)
        print(data["status"], len(data["rows"]))
    else:
        print(len(validate()), "przypadków bez sieci")
