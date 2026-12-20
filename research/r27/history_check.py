"""Kontrola R26.045. Wyłącznie lokalny odczyt danych, bez importu kodu ZIP."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time
import tracemalloc
import zipfile

SOURCE = "63d2217d982ab8feefc6e790598ff4e855e39763cf3a312f75d06db001e0d8a8"


def verify(seq, rows):
    counts = Counter()
    seen = set()
    accepted = {m:{} for m in "FTD"}
    for i,m,z,y,good,bad,selected in rows:
        if (i,m) in seen or m not in tuple("PFTD") or i not in range(1402,1998,5):
            raise ValueError("identity")
        seen.add((i,m))
        if y != seq[i:i+2] or len(y)!=2 or len(z)!=2:
            raise ValueError("reference")
        if any(type(n) is not int or n<0 for n in (good,bad)) or selected is not (good>=3 and bad==0):
            raise ValueError("selection")
        matches = [a[0] for a in z] == [b[0] for b in y]
        counts[m] += 1
        counts[m+"_ok"] += z==y
        counts[m+"_types"] += matches
        counts["type_only"] += matches and z!=y
        if selected:
            counts[m+"sel"] += 1
            counts[m+"sel_ok"] += z==y
            if m in accepted:
                accepted[m][i] = z
    if not accepted["F"] == accepted["T"] == accepted["D"]:
        raise ValueError("different_votes")
    counts["shared_errors"] = sum(z!=seq[i:i+2] for i,z in accepted["D"].items())
    return counts


def audit(path):
    start = time.perf_counter(),time.process_time()
    tracemalloc.start()
    if hashlib.sha256(path.read_bytes()).hexdigest()!=SOURCE:
        raise ValueError("source")
    with zipfile.ZipFile(path) as archive:
        def read(name):
            return json.loads(archive.read(name+".json"))
        saved = read("results45")
        result = {}
        for name,prefixes,n in [("six",("extra_","new_"),6),("eight",("",),8)]:
            data = {k:v["seq"] for p in prefixes for k,v in read(p+"benchmark").items()}
            part = saved[name]["2"]
            if len(data)!=n or set(part["trace"])!=set(data):
                raise ValueError("domains")
            counts = Counter()
            for domain,seq in data.items():
                values = verify(seq, part["trace"][domain])
                for k,v in values.items():
                    if k not in ("type_only","shared_errors") and part["domains"][domain].get(k,0)!=v:
                        raise ValueError("domain totals")
                counts.update(values)
            for m in "PFTD":
                for suffix in ("","_ok","_types","sel","sel_ok"):
                    if counts[m+suffix]!=part["total"].get(m+suffix,0):
                        raise ValueError("totals")
            result[name] = dict(domains=n,proposals=sum(counts[m] for m in "PFTD"),**counts)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return dict(panels=result,source=SOURCE,peak_python_bytes=peak,
                wall_ms=1000*(time.perf_counter()-start[0]),cpu_ms=1000*(time.process_time()-start[1]))


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]))))
