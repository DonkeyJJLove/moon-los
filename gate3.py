"""Controls only the monitor's own two typed, local actions."""
from pathlib import Path
from contextlib import closing,contextmanager
import json,time,hashlib,sqlite3
import advice3 as advisor
import scope3
def prepare(db):
    scope3.prepare(db)
    db.executescript('''CREATE TABLE IF NOT EXISTS actions(i INTEGER PRIMARY KEY, cycle_hash TEXT, decision TEXT, why TEXT, agent TEXT, proposed TEXT, checked_by TEXT);
    CREATE TABLE IF NOT EXISTS notes(i INTEGER PRIMARY KEY REFERENCES actions(i),kind TEXT CHECK(kind in ('review','summary')),digest TEXT);''')
def cycle_row(db,i):
    return db.execute('SELECT utc,channels,host,answer FROM cycles WHERE i=?',(i,)).fetchone()

def fingerprint(row):
    return hashlib.sha256(json.dumps(row).encode()).hexdigest() if row and row[-1] else None

def identity(db,i):
    return fingerprint(cycle_row(db,i))

# Internal live path only. External calls still require their original snapshot digest.
_CURRENT=object()

def commit_current(db,i,record_use=True):
    return check(db,i,_CURRENT,record_use=record_use)

def checked_inputs(snapshot):
    """Reject ambiguous quality flags, inconsistent counts and incorrect ordered votes."""
    import monitor3
    from semantics import groups
    try:
        channels,host,answers=(json.loads(t) for t in snapshot[1:])
        groups(channels)
        if not isinstance(answers,dict) or not isinstance(host,dict):return None
        actual=monitor3.signals(channels)
        if host!=actual or any(type(host[k]) is not type(v) for k,v in actual.items()):return None
        if not all(isinstance(channels[0].get(k,{}),dict) for k in ('profiles','protection')):return None
        for role in scope3.MODELS:
            a=answers.get(role,{})
            if not isinstance(a,dict):return None
            if 'protocol' in a or 'host_row' in a:
                if a.get('protocol')!='ordered-v2':return None
                if monitor3.valid_vote(a.get('host')):
                    row=a.get('host_row')
                    if type(row) is not int or row!={0:0,3:1,2:2,1:3,-1:4}[a['host']]:return None
        return channels,host,answers
    except (ValueError,TypeError,KeyError,AttributeError,IndexError):
        return None


def check(db,i,digest,record_use=False,*,_capture=None):
    """The first agent proposes a record. The other can veto it. No shell, policy or network changes."""
    agent,other=('Bielik','GPT-OSS') if i%2==0 else ('GPT-OSS','Bielik')
    with db:
        db.execute('BEGIN IMMEDIATE')
        # One snapshot under the write lock. The preview still supplies its own digest.
        row=db.execute('''select c.utc,c.channels,c.host,c.answer,
               (select max(i) from cycles),a.i,p.rev,p.mask,(select start from config where id=1)
               from cycles c left join actions a using(i)
               join policies p on p.rev=(select max(rev) from policies)
               where c.i=?''',(i,)).fetchone()
        if row is None:raise ValueError('missing cycle or policy')
        latest,prior,rev,mask,start=row[4:]
        if prior is not None:return
        snapshot=row[:4]
        actual=fingerprint(snapshot)
        if digest is _CURRENT:digest=actual
        valid=bool(digest and actual==digest and latest==i)
        inputs=checked_inputs(snapshot) if valid else None
        channels,host,answers=inputs or ([],{}, {})
        first=answers.get(agent,{}).get('host')
        second=answers.get(other,{}).get('host')
        proposed=('review' if first else 'summary') if type(first) is int and -1<=first<=3 else 'none'
        expected=3 if host.get('defender_1116') else 2 if host.get('critical') else 1 if host.get('errors') else -1 if host.get('gap') else 0
        fw=channels[0].get('profiles',{}) if channels else {}
        ok=all(fw.get(k) is True for k in ('Domain','Private','Public'))
        health=channels[0].get('protection',{}) if channels else {}
        ok=ok and len(channels)==4 and all(health.get(k) is True for k in advisor.HEALTH) and not any(k.split('/')[0] in ('1118','5001') for k in channels[2]['groups'])
        gap=len(channels)!=4 or any(not c.get('ok') or c.get('gap') or c.get('more') for c in channels)
        if not valid:why='Niezgodna lub nieaktualna obserwacja'
        elif not inputs:why='Niespójne dane obserwacji lub odpowiedzi'
        elif type(first)!=int or type(second)!=int:
            why=' · '.join(m+' / '+str(a.get('host_error',a.get('error','brak odpowiedzi'))) for m,a in ((agent,answers.get(agent,{})),(other,answers.get(other,{}))) if type(a.get('host'))!=int)
        elif first!=second or first!=expected:why='Rozbieżność z drugą oceną lub regułą'
        elif proposed=='summary' and (not ok or gap):why='Niepełny odczyt lub brak potwierdzenia ochrony'
        else:why=''
        why=why or scope3.restrict(mask,agent,proposed,gap,answers)
        db.execute("insert into bindings values(?,?)",(i,rev))
        db.execute('insert into actions values(?,?,?,?,?,?,?)',(i,digest,'HOLD' if why else 'ALLOW',why,agent,proposed,other))
        if not why:db.execute('insert into notes values(?,?,?)',(i,proposed,digest))
        expected=(digest,'HOLD' if why else 'ALLOW',why,agent,proposed,other,rev,mask)
        use=None
        if record_use and channels and channels[0].get('observer',{}).get('usage')=='U1':
            from semantics import usage_record
            use=usage_record(i,channels,answers,expected,start,time.time_ns())
            db.execute('insert into usage_v1 values(?,?,?,?,?)',use)
        # Compare actual columns after all inserts. An absent note has no key either.
        query='''select a.cycle_hash,a.decision,a.why,a.agent,a.proposed,a.checked_by,b.rev,p.mask,
                   n.i,n.kind,n.digest,c.utc,c.channels,c.host,c.answer'''
        if use:query+=',u.i,u.proposed_call,u.checked_call,u.at_ns,u.proof,(select start from config where id=1)'
        query+=''' from actions a join bindings b using(i) join policies p using(rev)
                   join cycles c using(i) left join notes n using(i)'''
        if use:query+=' left join usage_v1 u using(i)'
        stored=db.execute(query+' where a.i=?',(i,)).fetchone()
        note=(None,None,None) if why else (i,proposed,digest)
        if stored!=expected+note+snapshot+(use+(start,) if use else ()):
            raise ValueError('usage readback' if use else 'readback')
        if use and _capture is not None:
            # These bytes, including policy and note, were checked in this transaction.
            # Only pass a local proof originating from the live path to the second reader.
            if digest!=actual or not valid:raise ValueError('unbound receipt')
            from semantics import expected as reconstruct
            target,_=reconstruct(i,channels,host,answers,rev,mask)
            if target!=('hold' if why else proposed):raise ValueError('decision mismatch')
            for name in (agent,other):
                begin,end=answers[name].get('began_ns'),answers[name].get('returned_ns')
                if type(begin) is not int or type(end) is not int or not 0<begin<=end<=use[3]:
                    raise ValueError('clock')
            _capture.append((query+' where a.i=?',stored,'hold' if why else 'linked'))
        return digest if use else None


@contextmanager
def receipt_reader(path,enabled=True):
    """Independent, read-only connection. Never hold a read transaction between checks."""
    if not enabled:
        yield None
        return
    path=Path(path).absolute()
    if path.resolve(strict=True)!=path:raise ValueError('scope')
    identity=path.stat()
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.5)) as handle:
        handle.execute('pragma query_only=ON')
        def same_file():
            current=path.stat()
            if (identity.st_dev,identity.st_ino)!=(current.st_dev,current.st_ino):raise ValueError('database changed')
        def verify(i,expected):
            same_file()
            try:
                handle.execute('begin')
                return _verify(handle,i,expected)
            finally:handle.rollback()
        def commit(writer,i):
            # One ephemeral capture, never a cache. No caller-supplied values.
            # A single SELECT is a fresh read-only snapshot after the writer commits.
            if handle.in_transaction or writer is handle:raise ValueError('stale reader')
            captured=[]
            digest=check(writer,i,_CURRENT,record_use=True,_capture=captured)
            if digest is None:return None
            if writer.in_transaction or len(captured)!=1:raise ValueError('unconfirmed write')
            query,bound,state=captured.pop()
            same_file()
            actual=handle.execute(query,(i,)).fetchone()
            if actual!=bound or any(type(a) is not type(b) for a,b in zip(actual,bound)):
                raise ValueError('unconfirmed consumption')
            return state
        verify.commit=commit
        yield verify


def verify_saved(path,i,expected):
    with receipt_reader(path) as read:
        return read(i,expected)


def _verify(check_db,i,expected):
    from semantics import verified_consumption
    row=check_db.execute('''select c.i,c.utc,c.channels,c.host,c.answer,b.rev,p.mask,
             a.decision,a.proposed,a.agent,a.checked_by,a.cycle_hash,a.why,n.kind,n.digest,
             u.i,u.proposed_call,u.checked_call,u.at_ns,u.proof,(select start from config where id=1)
             from cycles c join actions a using(i) join bindings b using(i) join policies p using(rev)
             left join notes n using(i) join usage_v1 u using(i) where c.i=?''',(i,)).fetchone()
    return verified_consumption(row,expected)


def update(db,folder,reader=None):
    i=db.execute('select max(i) from cycles').fetchone()[0]
    if reader is not None and hasattr(reader,'commit'):
        reader.commit(db,i)
    else:
        receipt=commit_current(db,i)
        if receipt is not None:
            if reader is None:verify_saved(folder.parent/'data.sqlite',i,receipt)
            else:reader(i,receipt)
    c,t=db.execute('select channels,utc from cycles where i=?',(i,)).fetchone()
    channels=json.loads(c)
    history=db.execute('select a.i,a.decision,a.why,a.agent,a.proposed,a.checked_by,n.kind from actions a left join notes n on n.i=a.i order by a.i desc limit 12').fetchall()
    from datetime import datetime
    rev=db.execute('select rev from bindings where i=?',(i,)).fetchone()
    result=advisor.run(channels,folder,history[0],sample=(i,datetime.fromisoformat(t).timestamp()),revision=rev[0] if rev else None)
    return dict(history=history,protection=channels[0].get('protection',{}),profiles=channels[0].get('profiles',{}),issues=result['issues'],time=result['time'])
