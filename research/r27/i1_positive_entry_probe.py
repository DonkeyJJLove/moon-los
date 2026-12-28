"""I1.12: bounded, positive real operator envelope qualification.

Select before inference from the last 4320 complete history windows.
Prefer alert windows containing a recent BITS completion anchor; rank by
delay from the anchor then recency. No model-based window selection.
Fresh acquisition through the real investigate() implementation is
observed (not replaced); compare every horizon with frozen independent XML
before allowing any HTTP, and publish aggregate-only output.
"""
import ast
import datetime as dt
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import time
from contextlib import closing
from threading import Lock

MAX_ALERT_WINDOWS = 4320
MAX_ANCHORS = 32
MAX_CANDIDATES = 16
SELECTION_SECONDS = 85
INFERENCE_SECONDS = 85
MAX_HTTP = 24
MAX_POST = 18
HORIZONS = (60, 300, 900)

ANCHORS = r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
try{
 $rs=@(Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Bits-Client/Operational';ID=4,60;StartTime=[datetimeoffset]::Parse($env:I1_START).LocalDateTime;EndTime=[datetimeoffset]::Parse($env:I1_END).LocalDateTime} -MaxEvents 32 -ErrorAction Stop)
 foreach($r in $rs){$r.TimeCreated.ToUniversalTime().ToString('o')}
}catch{}
"""


def checksum(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def stamp(value):
    t = dt.datetime.fromisoformat(value)
    if t.tzinfo is None:
        raise ValueError('naive timestamp')
    return t


def rank_alerts(items, anchors):
    # Unique historical window; no ranking by model verdict, severity, or
    # later graph outcome. Only alert timestamp and BITS anchor proximity.
    unique = {}
    for item in items:
        number, utc = item['number'], item['time']
        if number in unique and unique[number] != utc:
            raise ValueError('conflicting alert identity')
        unique[number] = utc
    ranked = []
    anchors = sorted(set(anchors), reverse=True)[:MAX_ANCHORS]
    for number, utc in unique.items():
        t = stamp(utc)
        delays = [(t-a).total_seconds() for a in anchors if 0 <= (t-a).total_seconds() < 900]
        if delays:
            ranked.append((min(delays), -number, number, utc))
    ranked.sort()
    result = [(r[2],r[3]) for r in ranked]
    # Prespecified bounded fallback: newest distinct alert windows.
    used = {n for n,_ in result}
    result += [(n,unique[n]) for n in sorted(unique,reverse=True) if n not in used]
    return result[:MAX_CANDIDATES]


def all_matched(comparisons):
    return set(comparisons)==set(HORIZONS) and all(
        c.get('complete') is True and c.get('edge_comparison')=='MATCH'
        and c.get('state')!='HOLD' for c in comparisons.values())


def http_gate(captured, comparisons):
    return list(captured)==list(HORIZONS) and all_matched(comparisons)


def execute(root, engine):
    staged = Path(__file__).resolve().parent
    sys.path[:0] = [str(staged),str(engine)]
    import window_analysis as wa
    sys.path.insert(0,str(staged))
    import hypotheses_v2 as h
    if (Path(wa.__file__).resolve().parent!=staged or Path(h.__file__).resolve().parent!=staged
        or checksum(Path(h.__file__))!='f1e7432251dde755b85a5597f46b9eb2e25c70ebd660954c6b33d9db26588c8d'
        or checksum(Path(wa.__file__))!='bdb188820b1fc7cca9162fc88e8f382c38b38ae6895184903df1b654c458bae4'):
        raise ValueError('staged module origin or digest')
    import i1_live_probe as p
    import i1_operator_probe as op
    from evidence_graph_fix import reference_connections
    from observation_time_fix import observation_stamp

    pointer=root/'runs'/'last.txt'
    path=wa.target(root,pointer.read_text().strip(),False)
    initial=(checksum(path),checksum(pointer))
    def unchanged():
        return initial==(checksum(path),checksum(pointer)) and (root/'STOP').is_file()
    if not (root/'STOP').is_file():
        return dict(state='HOLD',reason='history_not_stopped')
    selection_started=time.monotonic()
    counts=dict(GET=0,POST=0,blocked=0)
    selection=dict(alert_windows=0,anchors=0,examined=0,non_candidate=0,source_gap=0,
                   xml_unqualified=0,selected=False,prior_model_requests=0,
                   model_independent=True)
    original=h.request
    original_investigate=h.investigate
    def forbidden(*args,**kwargs):
        counts['blocked']+=1
        raise ValueError('model request before selection')
    h.request=forbidden
    selected=None
    try:
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.3)) as db:
            db.execute('pragma query_only=ON')
            data=wa.alarm.alerts(db,MAX_ALERT_WINDOWS)
            items=data['items']+data['extra']
        selection['alert_windows']=len({x['number'] for x in items})
        if items:
            ends=[stamp(x['time']) for x in items]
            anchors=[stamp(v) for v in p.powershell(ANCHORS,min(ends)-dt.timedelta(seconds=900),max(ends)).splitlines() if v]
            selection['anchors']=len(set(anchors))
            for n,utc in rank_alerts(items,anchors):
                if time.monotonic()-selection_started>=SELECTION_SECONDS:
                    break
                selection['examined']+=1
                rows=h.event_slice(utc,900)
                edges=h.connections({(r['log'],r['record']):r for r in rows if 'gap' not in r})
                if not 1<=len(edges)<=2:
                    selection['non_candidate']+=1
                    continue
                run,i=path.parent.name,n-1
                db,after,at=wa.read_snapshot(root,run,i,utc)
                with closing(db):
                    doc=wa.explain_window(db,run,i,after,at)
                core=doc['core']
                if (not core['signals'] or core['results']['status']=='pending'
                    or not core['sources'] or any(x['quality']!='ok' for x in core['sources'])):
                    selection['source_gap']+=1
                    continue
                actual,raw,comparisons=op.frozen_windows(h,p,stamp(utc))
                if actual is None or not all_matched(comparisons):
                    selection['xml_unqualified']+=1
                    continue
                expected=op.expected_edges(actual,raw,reference_connections)
                if not 1<=len(expected)<=2:
                    selection['xml_unqualified']+=1
                    continue
                signal=core['signals'][0]
                req=dict(mode=wa.EXPERIMENTAL_MODE,run=run,i=i,utc=utc,case=signal['case_id'],
                         basis=signal['bases'][0],hash=doc['core_sha256'])
                selected=(req,raw,comparisons)
                selection['selected']=True
                break
    finally:
        h.request=original
    selection['prior_model_requests']=counts['GET']+counts['POST']+counts['blocked']
    selection['elapsed_ms']=round((time.monotonic()-selection_started)*1000)
    if selected is None or selection['prior_model_requests'] or not unchanged():
        return dict(state='HOLD',reason='no_qualified_positive_envelope_or_preflight_failed',
                    selection=selection,history_unchanged=unchanged(),transport=counts,
                    raw_records_exported=False)

    req,raw,selection_xml=selected
    captured,comparisons={},{}
    lock=Lock()
    started=time.monotonic()
    route_counts={}
    contract_calls=[]
    def record_fetch(utc,seconds):
        if utc!=req['utc'] or seconds not in HORIZONS or seconds in captured:
            raise ValueError('unexpected request acquisition')
        rows=h.event_slice(utc,seconds)
        captured[seconds]=rows
        comparisons[seconds]=p.compare(rows,raw[seconds],h.connections,reference_connections,observation_stamp)
        return rows
    def instrumented(core,*args,**kwargs):
        contract_calls.append((kwargs.get('candidate_only'),kwargs.get('native_bielik')))
        if args or kwargs!={'candidate_only':True,'native_bielik':True}:
            raise ValueError('wrong operator contract')
        return original_investigate(core,fetch=record_fetch,max_seconds=INFERENCE_SECONDS,**kwargs)
    def controlled(port,method,endpoint,timeout,body=None):
        with lock:
            left=INFERENCE_SECONDS-(time.monotonic()-started)
            ordinary=(method,endpoint)==('GET','/v1/models') or (
                port==h.PORTS['GPT-OSS'] and (method,endpoint)==('POST','/v1/chat/completions'))
            native=port==h.PORTS['Bielik'] and (method,endpoint) in {('POST','/apply-template'),('POST','/completion')}
            if (not http_gate(captured,comparisons) or port not in h.PORTS.values() or not (ordinary or native)
                or counts['GET']+counts['POST']>=MAX_HTTP
                or method=='POST' and counts['POST']>=MAX_POST or left<=0):
                counts['blocked']+=1
                raise ValueError('model transport gate')
            counts[method]+=1
            name=next(k for k,v in h.PORTS.items() if v==port)
            route=name+' '+method+' '+endpoint
            route_counts[route]=route_counts.get(route,0)+1
        return original(port,method,endpoint,min(timeout,left),body)
    def no_exchange(_):
        raise ValueError('unexpected engine exchange')

    h.request=controlled
    h.investigate=instrumented
    try:
        bad=dict(req,hash=('b' if req['hash'][0]=='a' else 'a')*64)
        try:
            wa.serve(bad,no_exchange,root)
            stale=False
        except ValueError as exc:
            stale=str(exc)=='snapshot changed' and not any(counts.values()) and not contract_calls
        if not stale:
            return dict(state='HOLD',reason='stale_gate_failed',selection=selection)
        result=wa.serve(req,no_exchange,root)
    finally:
        h.request=original
        h.investigate=original_investigate
    binding=(result.get('mode'),result.get('hash'),result.get('run'),result.get('utc'),
             result.get('number'),result.get('case_id'),result.get('basis'))==(
             req['mode'],req['hash'],req['run'],req['utc'],req['i']+1,req['case'],req['basis'])
    status,structural,consensus,graph=op.extract_report(result['text'])
    exact=all_matched(comparisons)
    oracle=op.expected_edges(captured,raw,reference_connections) if exact else None
    attempts=next((x[len('Próby modeli: '):] for x in result['text'].splitlines() if x.startswith('Próby modeli: ')),'[]')
    outcomes=ast.literal_eval(attempts)
    replies={name:sum(x[0]==name and x[2]=='reply' for x in outcomes) for name in h.PORTS}
    nonreplies=sum(x[2]!='reply' for x in outcomes)
    # No positive qualification unless real alert binding, explicit contract,
    # independent XML, both models and complete consensus all agree.
    history_unchanged=unchanged()
    qualified=(status=='VERIFIED' and binding and stale and contract_calls==[(True,True)]
               and exact and bool(oracle) and oracle==structural==consensus==graph
               and all(replies.values()) and nonreplies==0 and counts['blocked']==0
               and history_unchanged)
    return dict(schema='R27-I1-positive-entry/1',state=status,qualified=qualified,
                actual_operator_envelope=True,physical_gui_click=False,binding=binding,
                explicit_contract=contract_calls==[(True,True)],stale_rejected=stale,
                selection=selection,selection_xml_matches=sum(c['edge_comparison']=='MATCH' for c in selection_xml.values()),
                actual_xml_matches=sum(c['edge_comparison']=='MATCH' and c['state']!='HOLD' for c in comparisons.values()),
                windows=3,structural_edges=len(structural),consensus_edges=len(consensus),
                oracle_edges=None if oracle is None else len(oracle),
                graph_exact=None if oracle is None else oracle==structural==graph,
                consensus_exact=None if oracle is None else oracle==consensus,
                model_replies=replies,model_nonreplies=nonreplies,transport=counts,routes=route_counts,
                history_unchanged=history_unchanged,elapsed_ms=round((time.monotonic()-started)*1000),
                raw_records_exported=False,physical_source_modified=False)


if __name__=='__main__':
    try:
        print(json.dumps(execute(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True))
    except Exception as exc:
        import traceback
        frames=[(Path(x.filename).name,x.name,x.lineno) for x in traceback.extract_tb(exc.__traceback__)]
        print(json.dumps(dict(state='HOLD',error_type=type(exc).__name__,frames=frames)))
        sys.exit(1)
