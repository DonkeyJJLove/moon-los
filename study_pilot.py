"""Isolated Windows verification using a compiled clean fixture and the real collector.

Copy only verified package assets into a fresh, stopped test directory first.
The test emits three informational events and sends only counts to the two
configured local reviewers. Never start, resume or attach to a live trial.
"""
import json
from contextlib import closing
from datetime import datetime,timezone
from pathlib import Path
import secrets
import sqlite3
import sys
import time
from unittest.mock import patch
import pilot_document as kit


def run(base):
    if (not __debug__ or base.name!='dist' or base.resolve()!=base or
            (base/'STOP').read_text('ascii').strip()!='integration-only' or
            (base/'runs').exists()):raise ValueError('only disposable integration fixture')
    sys.path.insert(0,str(base/'engine16'))
    import monitor3 as m
    import gate3 as gate
    import alarm12
    if m.ROOT!=base:raise ValueError('wrong package')
    meta=kit.file_hash(base/'build-manifest.json')
    if kit.PIN!=meta:raise ValueError('wrong manifest')
    # No Windows permission or policy change. An initial read establishes cursor positions.
    before=m.collect([-1]*4)
    if not kit.valid(before[1]) or before[1]['to']<1:raise ValueError('unavailable Application')
    cursors=[c['to'] for c in before]
    orig=m.collect
    trial=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    folder=base/'runs'/trial
    folder.mkdir(parents=True)
    (folder.parent/'last.txt').write_text(trial,encoding='ascii')
    card=base.parent/'sheet'
    card.mkdir()
    ref=secrets.token_hex(16)
    obs=m.provenance()
    assert obs.get('manifest','').upper()==meta
    with closing(sqlite3.connect(folder/'data.sqlite')) as writer:
        m.init(writer)
        gate.prepare(writer)
        start=time.time()
        with writer:writer.execute('insert into config values(1,?,?)',(start,start+300))
        m.configure_usage(writer,obs,True,{})
        def cycle(i):
            m.cycle(writer,obs)
            gate.commit_current(writer,i)
            item=m.summary(writer)
            item.update(status='stopped',updated=m.stamp(),observer=obs,agents={})
            m.publish(folder/'report.json',item)
            return item
        # The only override is the initial cursor, to avoid a 30 minute historical import.
        with patch.object(m,'collect',lambda _:orig(cursors)):cycle(0)
        first=writer.execute('select channels from cycles where i=0').fetchone()[0]
        ch=json.loads(first)[1]
        assert kit.valid(ch)
        anchor=dict(run=trial,start=start,i=0,cursor=ch['to'],origin=kit.hashlib.sha256(first.encode()).hexdigest())
        t=time.monotonic()
        result=kit.sheet(card,ref,lambda rows:str(sum(int(q)*int(c) for _,q,c in rows)))
        assert result
        for _ in range(10):
            records=kit.observed(ref,ch['to'])
            if len(records)==3:break
            time.sleep(.25)
        assert len(records)==3
        report=cycle(1)
        _,history=kit.snapshot(base,anchor)
        hits,msg=kit.reconcile(history,records)
        assert len(hits)==3 and set(hits.values())=={2},msg
        assert report['samples']==2 and report['answered_windows']==2 and not report['pending']
        assert writer.execute('pragma integrity_check').fetchall()==[('ok',)]
        with closing(sqlite3.connect((folder/'data.sqlite').as_uri()+'?mode=ro',uri=True)) as db:
            db.execute('pragma query_only=ON')
            db.execute('begin')
            view=alarm12.alerts(db,120)
            rows=db.execute('select decision,kind from actions left join notes using(i) order by i').fetchall()
            assert len(rows)==2
            db.rollback()
        return dict(windows=len(history),events=len(records),matched=hits,ledger=rows,
                    alert_window2=[x['key'] for x in view['items'] if x['number']==2],
                    hunter_extra_window2=[x['key'] for x in view['extra'] if x['number']==2],
                    model_answers=[s['answered'] for s in report['stats'].values()],
                    elapsed_s=round(time.monotonic()-t,3),stop=(base/'STOP').is_file(),
                    version=obs['build'],commit=obs['commit'])
