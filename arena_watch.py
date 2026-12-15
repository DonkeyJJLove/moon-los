"""Append-only observer for the separate ticket desk."""
import datetime as dt
import json
import sqlite3
import sys
import time
from pathlib import Path
if sys.flags.isolated:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
from arena_observer import evaluate,validate
from contextlib import closing

def observe(folder):
    with closing(sqlite3.connect(folder/'proof.sqlite')) as evidence:
        evidence.execute('create table if not exists proof(id integer primary key,utc,payload,decision,reason,lag_ms)')
        last=evidence.execute('select coalesce(max(id),0) from proof').fetchone()[0]
        prior=None
        stopping=False
        while True:
            stop=(folder/'drain').exists()
            if (folder/'desk.sqlite').exists():
                with closing(sqlite3.connect((folder/'desk.sqlite').resolve().as_uri()+'?mode=ro',uri=True)) as service:
                    exists=service.execute("select 1 from sqlite_master where name='telemetry'").fetchone()
                    rows=service.execute('select * from telemetry where id>? order by id limit 512',(last,)).fetchall() if exists else []
                current=time.monotonic()
                with evidence:
                    for k,t,p in rows:
                        x=json.loads(p)
                        validate(x)
                        utc=dt.datetime.now(dt.timezone.utc)
                        lag=(utc-dt.datetime.fromisoformat(t)).total_seconds()
                        x.update(age=int(lag) if lag>=0 else None,step=max(1,round(current-prior)) if prior else 1,linked=1)
                        decision,reason=evaluate(x)
                        evidence.execute('insert into proof values(?,?,?,?,?,?)',(k,utc.isoformat(),json.dumps(x),decision,reason,round(lag*1000)))
                        last=k
                prior=current
                (folder/'watch.tick').touch()
                if len(rows)==512:continue
            if stop and stopping:break
            stopping=stop
            time.sleep(.5)

if __name__=='__main__':
    observe(Path(sys.argv[1]))
