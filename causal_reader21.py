"""Read-only consumer of a specifically selected published episode."""
import sqlite3
from pathlib import Path
from contextlib import closing
from causal_source21 import from_envelope, MAX_BYTES
from causal_report21 import causal_report


def read_episode(path, *, caseid, generation, key):
    """Expected identity and key must come from trusted external state."""
    try:
        uri = Path(path).resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
            db.execute("PRAGMA query_only=ON")
            row = db.execute(
                "SELECT p.envelope FROM publication p JOIN episode e "
                "ON e.caseid=p.caseid WHERE p.caseid=? AND e.generation=? "
                "AND e.closed=1 AND length(p.envelope)<=?",
                (caseid,generation,MAX_BYTES)).fetchone()
        if row is not None:
            return from_envelope(row[0],key=key,caseid=caseid,generation=generation)
    except (sqlite3.Error, OSError, ValueError, TypeError, RuntimeError):
        pass
    return causal_report()
