"""Read-only experiment; simulated visibility denial, no host changes."""
import sys,json,sqlite3,time,datetime as dt
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from alarm12 import pair_context,complete,PAIR_KEYS

def replay(rows,masked=frozenset(),pairs=PAIR_KEYS):
    # Independent pair state; invoke original classifier with other channels absent.
    out={}
    for j,k in pairs:
        past={}
        for n,t,counts,broken in rows:
            c=[None]*4
            c[j]=None if (n,j) in masked else counts[j]
            c[k]=None if (n,k) in masked else counts[k]
            coverage,changes=pair_context(past,n,c,broken)
            out[n,j,k]=(coverage[PAIR_KEYS.index((j,k))],changes)
    return out

def main(path):
    with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        raw=db.execute('select i,utc,channels from cycles order by i').fetchall()
    rows=[];prev=None
    for i,u,ch in raw:
        t=dt.datetime.fromisoformat(u.replace('Z','+00:00'))
        c=json.loads(ch)
        counts=[x['count'] if complete(x) else None for x in c]
        broken=prev is None or i!=prev[0]+1 or not 0<(t-prev[1]).total_seconds()<=90
        rows.append((i,t,counts,broken));prev=i,t
    eligible=[n for n,t,c,b in rows if c[3] is not None and not b]
    masked=frozenset((n,3) for n in eligible[::17])
    affected=tuple(p for p in PAIR_KEYS if 3 in p)
    timings=[]
    for _ in range(5):
        a=time.perf_counter();truth=replay(rows);full=time.perf_counter()-a
        degraded=replay(rows,masked)
        a=time.perf_counter();fixed=dict(degraded);fixed.update(replay(rows,pairs=affected));selective=time.perf_counter()-a
        assert fixed==truth
        timings.append([full,selective])
    print(json.dumps(dict(windows=len(rows),masked=len(masked),affected_pairs=len(affected),total_pairs=len(PAIR_KEYS),changed=sum(truth[k]!=degraded[k] for k in truth),mismatch=sum(truth[k]!=fixed[k] for k in truth),timings=timings)))
if __name__=='__main__':main(sys.argv[1])
