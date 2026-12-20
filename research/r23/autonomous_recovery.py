"""Experimental advisory recovery; trusted anchors supplied by independent lab observer."""
import hashlib,json,sqlite3
from contextlib import closing
from pathlib import Path

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def recover(path,original,anchor,terminal):
    receipt={'original_digest':digest(original),'authority':'advisory_only','status':'HOLD'}
    try:
        if original['status']!='DENIED' or anchor['generation']!=terminal['generation']:
            return receipt
        lo,hi=anchor['cursor'],terminal['cursor']
        if type(lo) is not int or type(hi) is not int or not 0<=lo<=hi<=lo+4096:
            return receipt
        with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=.1)) as db:
            db.execute('PRAGMA query_only=ON')
            db.execute('PRAGMA trusted_schema=OFF')
            db.execute('BEGIN')
            rows=db.execute('SELECT seq,generation,payload FROM evidence WHERE seq BETWEEN ? AND ? ORDER BY seq LIMIT 4098',(lo,hi)).fetchall()
        if len(rows)!=hi-lo+1 or any(r[0]!=lo+i or r[1]!=anchor['generation'] for i,r in enumerate(rows)):
            return receipt
        if digest(list(rows[0]))!=anchor['digest'] or digest(list(rows[-1]))!=terminal['digest']:
            return receipt
        if digest(rows)!=terminal['range_digest']:
            return receipt
        return dict(receipt,status='RECOVERED',count=hi-lo,evidence_digest=digest(rows))
    except (OSError,sqlite3.Error,KeyError,ValueError,TypeError):
        return receipt
