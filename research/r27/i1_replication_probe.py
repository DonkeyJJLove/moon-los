"""I1.10: bounded read-only independent replication of I1.09.

Preregistered selection: reconstruct the previously used window from its
cutoff and match its published counts; select the first earlier complete BITS
window with one or two relations and disjoint endpoint record identities.
Selection is made before inference; no retries of a different window based on
model answers. Search full empty windows at fixed offsets; no simulated empty
window may count as LIVE. Identities, timestamps of records, and prompts stay
on MOON. Do not run against production databases or change services.
"""
import datetime as dt
import hashlib
import json
import pathlib
import sys
import time
from threading import Lock

if __package__:
    from . import i1_operator_probe as op
    from . import i1_live_probe as p
else:
    sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
    import i1_operator_probe as op
    import i1_live_probe as p

PRIOR_CUTOFF = dt.datetime(2026, 12, 26, 13, 8, tzinfo=dt.timezone.utc)
PRIOR_COUNTS = (8, 11, 13)
PRIOR_EDGE_COUNT = 1
SEARCH_LIMIT = 8
EMPTY_OFFSETS_HOURS = (1, 2, 4, 6, 8, 12, 18, 24)
SELECTION_SECONDS = 75
INFERENCE_SECONDS = 75
MAX_POST = 16
MAX_HTTP = 32
ANCHORS = r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
try{
 $rs=@(Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Bits-Client/Operational';ID=4,60;StartTime=[datetimeoffset]::Parse($env:I1_START).LocalDateTime;EndTime=[datetimeoffset]::Parse($env:I1_END).LocalDateTime} -MaxEvents 8 -ErrorAction Stop)
 foreach($r in $rs){$r.TimeCreated.ToUniversalTime().ToString('o')}
}catch{}
"""


def record_edge_keys(windows, edges):
    """Translate ordered local E indexes into local-only record identities."""
    keys = list(dict.fromkeys((r["log"], r["record"])
                              for n in op.HORIZONS for r in windows[n] if "gap" not in r))
    if any(not (1 <= a <= len(keys) and 1 <= b <= len(keys)) for a,b in edges):
        raise ValueError("invalid edge index")
    return {(keys[a-1], keys[b-1]) for a,b in edges}


def distinct_endpoints(previous, current):
    return bool(previous and current and
                {k for pair in previous for k in pair}.isdisjoint(
                    {k for pair in current for k in pair}))


def qualified_empty(acquisition):
    return all(acquisition.get(n,{}).get("state")=="NO_EVENTS"
               and acquisition[n].get("complete") is True
               and acquisition[n].get("edge_comparison")=="MATCH"
               and acquisition[n].get("actual_records")==0
               and acquisition[n].get("reference_records")==0
               for n in op.HORIZONS)


def qualified_prior(acquisition, edges):
    return (len(edges)==PRIOR_EDGE_COUNT and
            tuple(acquisition.get(n,{}).get("actual_records") for n in op.HORIZONS)==PRIOR_COUNTS
            and all(acquisition[n].get("complete") is True
                    and acquisition[n].get("edge_comparison")=="MATCH"
                    and acquisition[n].get("production_edges")==PRIOR_EDGE_COUNT
                    and acquisition[n].get("reference_edges")==PRIOR_EDGE_COUNT
                    for n in op.HORIZONS))


def anchored(value):
    return dt.datetime.fromisoformat(value.replace("Z","+00:00")) + dt.timedelta(seconds=1)


def execute(engine, source):
    h = op.load_candidate(engine, source, candidate_only=True, native_bielik=True)
    from evidence_graph_fix import reference_connections
    started=time.monotonic()
    acquisition={}
    cases={}
    selection={"prior_reconstructed":False, "older_anchors_examined":0,
               "empty_anchors_examined":0, "disjoint_endpoints":False,
               "model_independent_selection":True}
    previous=p.powershell(p.ANCHOR,PRIOR_CUTOFF-dt.timedelta(days=7),PRIOR_CUTOFF).strip()
    selected=None
    if previous:
        t=anchored(previous)
        prev, raw, acquisition["previous_reconstruction"]=op.frozen_windows(h,p,t)
        if prev is not None:
            e=op.expected_edges(prev,raw,reference_connections)
            if qualified_prior(acquisition["previous_reconstruction"], e):
                old_keys=record_edge_keys(prev,e)
                selection["prior_reconstructed"]=True
                cutoff=t-dt.timedelta(seconds=901)
                values=p.powershell(ANCHORS,PRIOR_CUTOFF-dt.timedelta(days=7),cutoff).splitlines()
                for v in list(dict.fromkeys(values))[:SEARCH_LIMIT]:
                    if time.monotonic()-started>=SELECTION_SECONDS:
                        break
                    anchor=anchored(v)
                    if anchor>t-dt.timedelta(seconds=900):
                        continue
                    selection["older_anchors_examined"]+=1
                    rows, true, comparisons=op.frozen_windows(h,p,anchor)
                    if rows is None:
                        continue
                    edges=op.expected_edges(rows,true,reference_connections)
                    if not 1<=len(edges)<=2 or not distinct_endpoints(old_keys,record_edge_keys(rows,edges)):
                        continue
                    selection["disjoint_endpoints"]=True
                    acquisition["independent_relation"]=comparisons
                    selected=(anchor,rows,edges)
                    break
    if selected is None:
        cases["independent_relation"]={"status":"NOT_RUN","reason":"no preregistered disjoint complete relation"}
    empty=None
    end=dt.datetime.now(dt.timezone.utc).replace(second=0,microsecond=0)-dt.timedelta(minutes=1)
    for hours in EMPTY_OFFSETS_HOURS:
        if time.monotonic()-started>=SELECTION_SECONDS:
            break
        t=end-dt.timedelta(hours=hours)
        selection["empty_anchors_examined"]+=1
        # A nonempty longest production window cannot be a qualifying empty
        # window. Even an apparent empty requires all three independent reads.
        rows=h.event_slice(p.utc_string(t),900)
        if any("gap" not in r for r in rows):
            continue
        rows, raw, comparisons=op.frozen_windows(h,p,t)
        if rows is not None and qualified_empty(comparisons):
            acquisition["full_empty"]=comparisons
            empty=(t,rows)
            break
    if empty is None:
        cases["full_empty"]={"status":"NOT_RUN","reason":"no complete empty window within fixed search"}

    # No model call is possible until selection is finished.
    selection_ms=round((time.monotonic()-started)*1000)
    inference_start=time.monotonic()
    budget={"GET":0,"POST":0,"blocked":0}
    routes={}
    transport=h.request
    lock=Lock()

    def controlled(port, method, path, timeout, body=None):
        left=INFERENCE_SECONDS-(time.monotonic()-inference_start)
        ordinary=(method,path) in {("GET","/v1/models"),("POST","/v1/chat/completions")}
        native=port==h.PORTS["Bielik"] and (method,path) in {("POST","/apply-template"),("POST","/completion")}
        with lock:
            if (port not in h.PORTS.values() or not (ordinary or native)
                    or budget["GET"]+budget["POST"]>=MAX_HTTP
                    or method=="POST" and budget["POST"]>=MAX_POST or left<=0):
                budget["blocked"]+=1
                raise ValueError("replication transport limit")
            budget[method]+=1
            name=next(k for k,v in h.PORTS.items() if v==port)
            route=name+" "+method+" "+path
            routes[route]=routes.get(route,0)+1
        return transport(port,method,path,min(timeout,left),body)

    h.request=controlled
    def run(rows,t,edges,status,silent):
        return op.run_case(h,rows,p.utc_string(t),edges,budget,expected_status=status,
                           require_silent=silent,candidate_only=True,native_bielik=True)
    if empty is not None:
        t, rows=empty
        cases["full_empty"]=run(rows,t,set(),"NO_EVENTS",True)
    if selected is not None:
        t, rows, edges=selected
        cases["independent_relation"]=run(rows,t,edges,"VERIFIED",False)
        lost={n:[r for r in rows[n] if r.get("log")!=p.BITS and r.get("gap")!=p.BITS]
              +[{"gap":p.BITS,"why":"inaccessible"}] for n in op.HORIZONS}
        union={(r["log"],r["record"]):r for n in op.HORIZONS for r in lost[n] if "gap" not in r}
        if not h.connections(union):
            cases["loss"]=run(lost,t,set(),"HOLD",True)
        else:
            cases["loss"]={"status":"NOT_RUN","reason":"non-BITS relations remain"}
        if (time.monotonic()-inference_start<INFERENCE_SECONDS-op.CASE_SECONDS
                and budget["POST"]<=MAX_POST//2):
            cases["recovery"]=run(rows,t,edges,"VERIFIED",False)
        else:
            cases["recovery"]={"status":"NOT_RUN","reason":"replication budget"}
    return {"schema":"R27.010-I1.10-replication/1","candidate_sha256":hashlib.sha256(source).hexdigest(),
            "selection":selection,"acquisition":acquisition,"cases":cases,"transport":budget,"routes":routes,
            "selection_ms":selection_ms,"duration_ms":round((time.monotonic()-started)*1000),
            "raw_records_exported":False,"physical_source_modified":False,"actual_operator_envelope":False}


if __name__=="__main__":
    try:
        print(json.dumps(execute(sys.argv[1],pathlib.Path(sys.argv[2]).read_bytes()),sort_keys=True))
    except Exception as exc:
        print(json.dumps({"state":"HOLD","error_type":type(exc).__name__}))
        sys.exit(1)
