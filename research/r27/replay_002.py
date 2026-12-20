"""Rewalidacja .003 na prywatnym archiwum .002, uruchamiana jako moduł."""
from pathlib import Path
import sys
import hashlib
import zipfile
import time
import json

from reconstruction27 import SparseKernel
from research.r27.legacy_r26043 import fit, masked, stream
from research.r27.exhaustive import Exhaustive


def replay(p):
    t = time.perf_counter(),time.process_time()
    domains = queries = diff = empty = 0
    if hashlib.sha256(p.read_bytes()).hexdigest() != "c5d2012b7ceeddd6306a2cb1a18c98de96f976213e9f2c5e21d22737fb6053d1":
        raise ValueError("archive")
    with zipfile.ZipFile(p) as z:
        manifest = z.read("SHA256SUMS").decode().splitlines()
        for row in manifest:
            expected,name = row.split(maxsplit=1)
            if hashlib.sha256(z.read(name.removeprefix("./"))).hexdigest()!=expected:
                raise ValueError("manifest")
        for prefix in ("","extra_","new_"):
            for entry in json.loads(z.read("inputs/"+prefix+"benchmark.json")).values():
                data = entry["seq"]
                c = fit(data)
                ref,model = Exhaustive(c),SparseKernel(c)
                domains += 1
                for w in (1,2):
                    for q in stream(masked(data,width=w),w):
                        queries += 1
                        empty += not q
                        diff += model.query(q,w)!=tuple(tuple(x) for x in ref.query(q,w))
    return dict(domains=domains,queries=queries,rankings=2*queries,empty=empty,
                manifest_entries=len(manifest),mismatches=diff,
                wall_s=time.perf_counter()-t[0],cpu_s=time.process_time()-t[1])


if __name__=="__main__":
    print(json.dumps(replay(Path(sys.argv[1]))))
