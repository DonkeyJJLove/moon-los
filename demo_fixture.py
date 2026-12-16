"""Create an isolated, synthetic, stopped trial for --check. Never start readers."""
from pathlib import Path
import json,sqlite3,argparse
from test_guard import snapshot,m,gate
from scope3 import MODELS

def create(dest,scale=False):
    nrows=4320 if scale else 145
    if dest.name!='dist' or dest.parent!=Path(__file__).resolve().parent:raise ValueError('only local build')
    folder=dest/'runs'
    if folder.exists() or (dest/'STOP').exists():raise FileExistsError(folder)
    name='20000102T000000000000Z' if scale else '20000101T000000000000Z'
    target=folder/name
    target.mkdir(parents=True)
    (folder/'last.txt').write_text(name)
    (dest/'STOP').write_text('demo')
    db=sqlite3.connect(target/'data.sqlite')
    m.init(db);gate.prepare(db)
    start=946684800+86400*int(scale)
    with db:db.execute('insert into config values(1,?,?)',(start,start+72*3600))
    observer={'session':'d'*32,'build':'DEV synthetic'}
    m.usage_mode(db,observer,True)
    if scale:db.execute('pragma synchronous=OFF')  # Disposable synthetic data only.
    for i in range(nrows):
        c=snapshot()
        for k,ch in enumerate(c):
            n=(i*(k+1)%7 if (i+k)%3==0 else 0)
            if k==1 and i%145==132:n=156
            if k==2 and i%19: n=0
            ch.update(count=n,groups={str(120+k)+'/4':n} if n else {},to=i*200+n)
        if i%145 in (38,39,101,135,136):
            c[3].update(ok=False,gap=True,category='denied',count=0,groups={})
        c[0]['observer']=observer
        x=m.signals(c)
        _,row,_=m.fixture(i)
        lab=dict(row=row,name=m.EXAMPLES[i%6],correct=True,outcome="zapis",ai_copy=False)
        ans={model:dict(host=1 if i%145==140 and j==0 else m.priority(x),lab=row,protocol="ordered-v2",host_row=4 if x["gap"] else 0,
                        call='%032x'%(i*2+j),began_ns=(start+60*i)*10**9,returned_ns=(start+60*i)*10**9+1000,ms=112+(i*137)%395,model=id)
             for j,(model,id) in enumerate(MODELS.items())}
        with db:db.execute('insert into cycles values(?,?,?,?,?,?)',(i,m.stamp(start+i*60),m.encode(c),m.encode(x),m.encode(lab),m.encode(ans)))
        gate.commit_current(db,i)
    report=m.summary(db)
    db.close()
    report.update(status="stopped",updated=m.stamp(start+nrows*60),agents=dict(issues=[]))
    (target/'report.json').write_text(json.dumps(report),encoding="utf-8")
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--scale',action='store_true')
    create(Path(__file__).resolve().parent/'dist',parser.parse_args().scale)
