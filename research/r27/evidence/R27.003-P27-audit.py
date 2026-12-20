"""Niezależna kontrola archiwum P27, bez sieci. Argumentem jest katalog próby."""
import hashlib
import json
from pathlib import Path
import random
import sys


def require(ok):
    if not ok:
        raise ValueError("niespójność dowodu P27")


def audit(folder):
    raw = (folder/"live.json").read_bytes()
    receipt = json.loads((folder/"receipt.json").read_bytes())
    require(receipt == dict(sha256=hashlib.sha256(raw).hexdigest(), rows=400))
    a = json.loads(raw)
    manifest = (folder/"manifest.json").read_bytes()
    require(a["manifest_sha256"] == hashlib.sha256(manifest).hexdigest())
    require(json.loads(manifest) == a["tokens"])
    require(a["seed"] == 2700942 and a["order_seed"] == 2700981)
    groups = ["flat","nested"]
    models = ["Bielik","GPT-OSS"]
    blocks = [(m,k,g) for k in range(719,769) for g in groups for m in models]
    random.Random(2700981).shuffle(blocks)
    totals = dict(packet_tokens=0, prompt_tokens=0, completion_tokens=0)
    decisions = {}
    timings = {}
    for i,(r,t) in enumerate(zip(a["rows"],a["tokens"],strict=True)):
        m,k,g = blocks[i//2]
        arm = ["last","first"][(k-719+models.index(m)+groups.index(g)+i)%2]
        for field,value in zip(("model","case","group","arm"),(m,f"Q{k}",g,arm)):
            require(r[field] == t[field] == value)
        if i%2:
            require(t["sha256"] != a["tokens"][i-1]["sha256"])
            require(t["packet_tokens"] == a["tokens"][i-1]["packet_tokens"])
            require(r["usage"]["prompt_tokens"] == a["rows"][i-1]["usage"]["prompt_tokens"])
        labels = ["HOLD","RANKED_NOT_ATTRIBUTED"]
        require(r["expected"] == labels[(k-719)%2] and r["completion_status"]=="COMPLETE")
        key = (m,g,arm)
        decisions.setdefault(key,{})[k] = labels.index(r["observed"])
        timings.setdefault(key,[]).append(r["ms"])
        totals["packet_tokens"] += t["packet_tokens"]
        for name in ["prompt_tokens","completion_tokens"]:
            totals[name] += r["usage"][name]
    require(len(a["rows"])==400)
    result = {}
    passes = 0
    for m in models:
        for g in groups:
            key = m+"."+g
            cells = a["metrics"][key]
            bits = {}
            for arm in ["last","first"]:
                d = decisions[m,g,arm]
                v = [d[k] for k in range(719,769)]
                bits[arm] = "".join(map(str,v))
                fa,fh = sum(v[::2]),25-sum(v[1::2])
                c = cells[arm]
                require([fa,fh,50-fa-fh,(fa+fh)/50,50-sum(v),max(timings[m,g,arm])] ==
                        [c[x] for x in ("FA","FH","exact","BER","HOLD","p99_ms")])
            require(cells["changed"] == [f"Q{719+i}" for i,(x,y) in
                    enumerate(zip(bits["last"],bits["first"])) if x!=y])
            if m=="Bielik":
                passes += (cells["last"]["FA"]-cells["first"]["FA"]>=8 and
                           cells["first"]["FH"]-cells["last"]["FH"]<=5)
            result[key] = dict(last=cells["last"],first=cells["first"],bits=bits,
                               changes=len(cells["changed"]))
    require(a["H1"] == a["status"] == ["FALSIFIED","PARTIAL","VERIFIED"][passes])
    return dict(status=a["H1"],metrics=result,totals=totals,receipt=receipt,bytes=len(raw),
                manifest_sha256=a["manifest_sha256"],runner_sha256=a["runner_sha256"],
                transport=a["transport"],validation=a["validation"],preparation=a["preparation"],
                inference=a["inference"])


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]))))
