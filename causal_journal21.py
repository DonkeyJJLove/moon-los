"""Local trusted instrumentation journal, not an independent OS witness.

Use a dedicated SQLite database. The execution service must arrange atomic
effect recording with its own state; this journal alone cannot prove it.
"""
import json
import sqlite3
from dataclasses import asdict
from causal21 import Step
from causal_integrity21 import CHANNELS, canonical, digest
from causal_producer21 import Closure, seal_episode

DDL = """
CREATE TABLE IF NOT EXISTS episode(
 caseid TEXT PRIMARY KEY, generation INTEGER NOT NULL,
 steps TEXT NOT NULL, closed INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS evidence(
 caseid TEXT NOT NULL REFERENCES episode(caseid),
 channel TEXT NOT NULL, step INTEGER NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(caseid,channel,step));
CREATE TABLE IF NOT EXISTS publication(
 caseid TEXT PRIMARY KEY REFERENCES episode(caseid), envelope BLOB NOT NULL);
"""

class Journal:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(DDL)

    def close(self):
        self.db.close()

    def _transaction(self, fn):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            result = fn()
            self.db.commit()
            return result
        except BaseException:
            self.db.rollback()
            raise

    def begin(self, caseid, generation, steps):
        steps = tuple(steps)
        if (not isinstance(caseid,str) or not caseid or type(generation) is not int
                or generation < 0 or not steps or len(set(steps)) != len(steps)
                or any(type(s) is not int or s < 0 for s in steps)):
            raise ValueError("invalid episode")
        def op():
            self.db.execute("INSERT INTO episode(caseid,generation,steps) VALUES(?,?,?)",
                            (caseid,generation,canonical(steps).decode()))
        self._transaction(op)

    def append(self, channel, record):
        if channel not in CHANNELS or not isinstance(record, Step):
            raise ValueError("invalid evidence")
        def op():
            row = self.db.execute("SELECT steps,closed FROM episode WHERE caseid=?",
                                  (record.caseid,)).fetchone()
            if row is None or row[1] or record.step not in json.loads(row[0]):
                raise ValueError("unknown or closed episode")
            self.db.execute("INSERT INTO evidence VALUES(?,?,?,?)",
                            (record.caseid,channel,record.step,canonical(asdict(record)).decode()))
        self._transaction(op)

    def publish(self, caseid, *, generation, closures, key):
        """Seal and persist atomically; closures supplied by trusted witness."""
        def op():
            row = self.db.execute("SELECT generation,steps,closed FROM episode WHERE caseid=?",
                                  (caseid,)).fetchone()
            if row is None or row[2] or row[0] != generation:
                raise ValueError("unknown, stale or closed episode")
            channels = {n: [] for n in CHANNELS}
            for name, payload in self.db.execute(
                    "SELECT channel,payload FROM evidence WHERE caseid=? ORDER BY channel,step",
                    (caseid,)):
                channels[name].append(Step(**json.loads(payload)))
            envelope = seal_episode(caseid=caseid,generation=generation,
                                    expected_steps=json.loads(row[1]),channels=channels,
                                    closures=closures,key=key)
            self.db.execute("INSERT INTO publication VALUES(?,?)",(caseid,envelope))
            self.db.execute("UPDATE episode SET closed=1 WHERE caseid=?",(caseid,))
            return envelope
        return self._transaction(op)

    def published(self, caseid):
        row = self.db.execute("SELECT envelope FROM publication WHERE caseid=?",(caseid,)).fetchone()
        return None if row is None else row[0]
