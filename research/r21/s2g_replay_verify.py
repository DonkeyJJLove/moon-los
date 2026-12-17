"""Read-only differential replay using the installed 16.0.5 engine."""
import sys, sqlite3, json, time, collections, statistics
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(sys.argv[1]).resolve()
run=(root/'runs'/'last.txt').read_text(encoding='utf-8-sig').strip()
dbpath=root/'runs'/run/'data.sqlite'
sys.path.insert(0,str(root/'engine16.0.5'))
import semantics as ref, alarm12
import s2g_experiment as experiment
from hashlib import sha256
assert sha256((root/"engine16.0.5"/"semantics.py").read_bytes().replace(b"\r\n",b"\n")).hexdigest()==experiment.PIN
experiment.ref=ref
# Each candidate is scoped to the call, never modifies an installed module.
original=ref.fit_groups
histories=[]
def collect(h):
    value=original(h)
    histories.append((list(h),value))
    return value
versions=alarm12.observer_versions(root,run)
db=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=1)
db.execute('pragma query_only=ON')
db.execute('begin')
try:
    outputs=[]
    for f in (collect,experiment.fit_groups,experiment.direct_fit_groups):
        ref.fit_groups=f
        t=time.perf_counter_ns()
        out=alarm12.shadow_replay(db,versions)
        outputs.append((out,time.perf_counter_ns()-t))
    assert outputs[0][0]==outputs[1][0]==outputs[2][0]
finally:
    ref.fit_groups=original
    db.rollback()
    db.close()
# Scope of this measurement: original replay actually called S2-G.
valid=[h for h,z in histories if z is not None and z]
expected=[z for _,z in histories if z is not None and z]
for fn in (experiment.fit_groups,experiment.direct_fit_groups):
    assert [fn(h) for h in valid]==expected
import random
rng=random.Random(26210)
rows=[]
if valid:
    for _ in range(12):
        methods=[('original',original),('factored',experiment.fit_groups),('direct',experiment.direct_fit_groups)]
        rng.shuffle(methods)
        row={}
        for name,fn in methods:
            start=time.process_time_ns()
            for __ in range(12):
                results=[fn(h) for h in valid]
            row[name]=time.process_time_ns()-start
            assert results==expected
        rows.append(row)
save=lambda n:statistics.median(1-r[n]/r['original'] for r in rows) if rows else None
print(json.dumps({'replay_windows':len(outputs[0][0]),'replay_exact':True,'replay_wall_ms_single':[x[1]/1e6 for x in outputs],'actual_s2g_calls':len(histories),'eligible_nonempty_calls':len(valid),'loops':12,'timings_ns':rows,'median_saving_factored':save('factored'),'median_saving_direct':save('direct'),'median_saving_factored_vs_direct':statistics.median(1-r['factored']/r['direct'] for r in rows) if rows else None}))
