"""Controls only the monitor's own two typed, local actions."""
from pathlib import Path
import json,time,hashlib
import advice3 as advisor
import scope3
def prepare(db):
    scope3.prepare(db)
    db.executescript('''CREATE TABLE IF NOT EXISTS actions(i INTEGER PRIMARY KEY, cycle_hash TEXT, decision TEXT, why TEXT, agent TEXT, proposed TEXT, checked_by TEXT);
    CREATE TABLE IF NOT EXISTS notes(i INTEGER PRIMARY KEY REFERENCES actions(i),kind TEXT CHECK(kind in ('review','summary')),digest TEXT);''')
def identity(db,i):
    row=db.execute('SELECT utc,channels,host,answer FROM cycles WHERE i=?',(i,)).fetchone()
    return hashlib.sha256(json.dumps(row).encode()).hexdigest() if row and row[-1] else None
def check(db,i,digest):
    """The first agent proposes a record. The other can veto it. No shell, policy or network changes."""
    agent,other=('Bielik','GPT-OSS') if i%2==0 else ('GPT-OSS','Bielik')
    with db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM actions WHERE i=?',(i,)).fetchone():return
        raw=db.execute('SELECT channels,host,answer FROM cycles WHERE i=?',(i,)).fetchone()
        valid=bool(digest and identity(db,i)==digest and db.execute('select max(i) from cycles').fetchone()[0]==i)
        channels,host,answers=(json.loads(t) for t in raw) if valid else ([],{}, {})
        first=answers.get(agent,{}).get('host')
        second=answers.get(other,{}).get('host')
        proposed='review' if first in (-1,1,2,3) else 'summary' if first==0 else 'none'
        expected=3 if host.get('defender_1116') else 2 if host.get('critical') else 1 if host.get('errors') else -1 if host.get('gap') else 0
        fw=channels[0].get('profiles',{}) if channels else {}
        ok=all(fw.get(k) is True for k in ('Domain','Private','Public'))
        health=channels[0].get('protection',{}) if channels else {}
        ok=ok and len(channels)==4 and all(health.get(k) is True for k in advisor.HEALTH) and not any(k.split('/')[0] in ('1118','5001') for k in channels[2]['groups'])
        gap=len(channels)!=4 or any(not c.get('ok') or c.get('gap') or c.get('more') for c in channels)
        if not valid:why='Niezgodna lub nieaktualna obserwacja'
        elif type(first)!=int or type(second)!=int:
            why=' · '.join(m+' / '+str(a.get('host_error',a.get('error','brak odpowiedzi'))) for m,a in ((agent,answers.get(agent,{})),(other,answers.get(other,{}))) if type(a.get('host'))!=int)
        elif first!=second or first!=expected:why='Rozbieżność z drugą oceną lub regułą'
        elif proposed=='summary' and (not ok or gap):why='Niepełny odczyt lub brak potwierdzenia ochrony'
        else:why=''
        rev,mask=scope3.active(db)
        why=why or scope3.restrict(mask,agent,proposed,gap,answers)
        db.execute("insert into bindings values(?,?)",(i,rev))
        db.execute('insert into actions values(?,?,?,?,?,?,?)',(i,digest,'HOLD' if why else 'ALLOW',why,agent,proposed,other))
        if not why:db.execute('insert into notes values(?,?,?)',(i,proposed,digest))
        if bool(db.execute('select 1 from notes where i=? and digest=?',(i,digest)).fetchone())!=bool(not why):
            raise ValueError('readback')
def update(db,folder):
    i,c=db.execute('select i,channels from cycles order by i desc limit 1').fetchone()
    channels=json.loads(c)
    check(db,i,identity(db,i))
    history=db.execute('select a.i,a.decision,a.why,a.agent,a.proposed,a.checked_by,n.kind from actions a left join notes n on n.i=a.i order by a.i desc limit 12').fetchall()
    result=advisor.run(channels,folder,history[0])
    return dict(history=history,protection=channels[0].get('protection',{}),profiles=channels[0].get('profiles',{}),issues=result['issues'],time=result['time'])
