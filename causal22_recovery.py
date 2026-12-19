"""Research-only bounded read-only recovery of previously authenticated markers."""
import sqlite3
from pathlib import Path
from contextlib import closing
from causal22_candidate import Marker,bind

def recover(path,generation,current,*,verified=False):
    if verified is not True or not isinstance(generation,str) or not generation or not isinstance(current,Marker):
        return "HOLD"
    try:
        p=Path(path).resolve(strict=True)
        if not p.is_file() or p.stat().st_size>16*1024*1024:
            return "HOLD"
        with closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True,timeout=0.1)) as c:
            c.execute("PRAGMA query_only=ON")
            c.execute("PRAGMA trusted_schema=OFF")
            rows=c.execute("SELECT generation,object_id,digest,clock_domain,sequence,tick FROM receipts WHERE generation=? LIMIT 2",(generation,)).fetchall()
        if len(rows)!=1:
            return "HOLD"
        return "RECOVERED" if bind(generation,Marker(*rows[0]),current,verified=True)=="BOUND" else "HOLD"
    except (OSError,sqlite3.Error,TypeError,ValueError,AttributeError):
        return "HOLD"
