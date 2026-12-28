"""One real alert envelope, read-only host history, aggregate-only output.
The newest alert among the last 120 completed windows is selected before
model calls. This is a backend operator-envelope test, not a GUI click.
"""
import datetime as dt
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import time
from contextlib import closing
from threading import Lock


def checksum(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def execute(root, engine):
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(engine)]
    import window_analysis as wa
    # The installed modules prepend their own directory in isolated mode.
    # Reassert staged precedence and verify the exact module origin.
    staged=Path(__file__).resolve().parent
    sys.path.insert(0,str(staged))
    import hypotheses_v2 as h
    if (Path(wa.__file__).resolve().parent!=staged or Path(h.__file__).resolve().parent!=staged
        or checksum(Path(h.__file__))!='f1e7432251dde755b85a5597f46b9eb2e25c70ebd660954c6b33d9db26588c8d'
        or checksum(Path(wa.__file__))!='bdb188820b1fc7cca9162fc88e8f382c38b38ae6895184903df1b654c458bae4'):
        raise ValueError('staged module origin or digest')
    import i1_live_probe as acquisition
    import i1_operator_probe as op
    from evidence_graph_fix import reference_connections

    path = wa.target(root, (root/'runs'/'last.txt').read_text().strip(), False)
    pointer = root/'runs'/'last.txt'
    initial = (checksum(path), checksum(pointer))
    if not (root/'STOP').is_file():
        return dict(state='HOLD', reason='history_not_stopped')
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True, timeout=.3)) as db:
        db.execute('pragma query_only=ON')
        data = wa.alarm.alerts(db,120)
        candidates = sorted(data['items']+data['extra'], key=lambda x: -x['number'])
        if not candidates:
            return dict(state='HOLD', reason='no_alert_last_120')
        alert = candidates[0]
    run,i,utc = path.parent.name,alert['number']-1,alert['time']
    db,after,at = wa.read_snapshot(root,run,i,utc)
    with closing(db):
        doc = wa.explain_window(db,run,i,after,at)
    core = doc['core']
    if not core['signals']:
        return dict(state='HOLD', reason='no_bound_signal')
    # Deterministic first signal and basis in the same selected alert window.
    signal = core['signals'][0]
    req = dict(mode=wa.EXPERIMENTAL_MODE,run=run,i=i,utc=utc,case=signal['case_id'],
               basis=signal['bases'][0],hash=doc['core_sha256'])
    counts = dict(GET=0,POST=0,blocked=0)
    lock = Lock()
    original = h.request
    started = time.monotonic()
    def controlled(port,method,endpoint,timeout,body=None):
        with lock:
            left = 85-(time.monotonic()-started)
            ordinary = (method,endpoint)==('GET','/v1/models') or (
                port==h.PORTS['GPT-OSS'] and (method,endpoint)==('POST','/v1/chat/completions'))
            native = port==h.PORTS['Bielik'] and (method,endpoint) in {
                ('POST','/apply-template'),('POST','/completion')}
            if (port not in h.PORTS.values() or not (ordinary or native)
                or sum(counts.values())>=16 or (method=='POST' and counts['POST']>=12) or left<=0):
                counts['blocked']+=1
                raise ValueError('probe limit')
            counts[method]+=1
        return original(port,method,endpoint,min(timeout,left),body)
    h.request = controlled
    def forbidden_exchange(_):
        raise ValueError('unexpected engine exchange')
    try:
        # A stale snapshot must be rejected before inference.
        bad = dict(req,hash=('b' if req['hash'][0]=='a' else 'a')*64)
        try:
            wa.serve(bad,forbidden_exchange,root)
            stale = False
        except ValueError as exc:
            stale = str(exc)=='snapshot changed' and not any(counts.values())
        if not stale:
            return dict(state='HOLD',reason='stale_gate_failed')
        result = wa.serve(req,forbidden_exchange,root)
    finally:
        h.request = original
    bound = (result.get('mode'),result.get('hash'),result.get('run'),result.get('utc'),
             result.get('number'),result.get('case_id'),result.get('basis')) == (
             req['mode'],req['hash'],run,utc,i+1,req['case'],req['basis'])
    status, structural, consensus, graph = op.extract_report(result['text'])
    actual, raw, comparison = op.frozen_windows(h,acquisition,dt.datetime.fromisoformat(utc))
    matched = sum(x['edge_comparison']=='MATCH' and x['state']!='HOLD' for x in comparison.values())
    oracle = None if actual is None else op.expected_edges(actual,raw,reference_connections)
    unchanged = initial==(checksum(path),checksum(pointer)) and (root/'STOP').is_file()
    return dict(schema='R27-I1-operator-entry/1',state=status,actual_operator_envelope=True,
                physical_gui_click=False,binding=bound,stale_rejected=stale,history_unchanged=unchanged,
                complete_xml_matches=matched,windows=3,structural_edges=len(structural),
                consensus_edges=len(consensus),oracle_edges=None if oracle is None else len(oracle),
                graph_exact=None if oracle is None else oracle==structural==graph,
                consensus_exact=None if oracle is None else oracle==consensus,
                transport=counts,elapsed_ms=round((time.monotonic()-started)*1000),
                raw_records_exported=False,physical_source_modified=False)


if __name__=='__main__':
    try:
        print(json.dumps(execute(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True))
    except Exception as exc:
        import traceback
        frames=[(Path(x.filename).name,x.name,x.lineno) for x in traceback.extract_tb(exc.__traceback__)]
        print(json.dumps(dict(state='HOLD',error_type=type(exc).__name__,frames=frames)))
        sys.exit(1)
