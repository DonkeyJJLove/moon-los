import sqlite3
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from causal_journal21 import Journal
import test_causal_producer21 as fixtures
from test_causal21 import KEY

class JournalContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"journal.sqlite"
        self.j = Journal(self.path)
        self.addCleanup(self.j.close)
        self.f = fixtures.ProducerContract()
        self.f.setUp()
        self.j.begin("case",7,(0,1))
        for name, records in self.f.channels.items():
            for record in records:
                self.j.append(name,record)
    def publish(self, closures=None, generation=7):
        return self.j.publish("case",generation=generation,
                              closures=self.f.closures if closures is None else closures,key=KEY)
    def test_roundtrip(self):
        raw = self.publish()
        self.assertEqual(self.f.read(raw)["verdict"],"LIVE")
        self.assertEqual(self.j.published("case"),raw)
    def test_reopen(self):
        raw = self.publish()
        other = Journal(self.path)
        try: self.assertEqual(other.published("case"),raw)
        finally: other.close()
    def test_rollback(self):
        bad = dict(self.f.closures)
        bad["consumed"] = replace(bad["consumed"],closed=False)
        with self.assertRaises(ValueError): self.publish(bad)
        self.assertIsNone(self.j.published("case"))
        self.assertEqual(self.f.read(self.publish())["verdict"],"LIVE")
    def test_duplicate(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.j.append("lineage",self.f.channels["lineage"][0])
    def test_closed(self):
        self.publish()
        with self.assertRaises(ValueError):
            self.j.append("lineage",self.f.channels["lineage"][0])
    def test_republish(self):
        self.publish()
        with self.assertRaises(ValueError): self.publish()
    def test_wrong_generation(self):
        with self.assertRaises(ValueError): self.publish(generation=8)
        self.assertIsNone(self.j.published("case"))
    def test_concurrent_duplicate(self):
        self.j.begin("other",8,(0,))
        record = replace(self.f.channels["lineage"][0],caseid="other")
        def writer():
            j = Journal(self.path)
            try:
                j.append("lineage",record)
                return True
            except sqlite3.IntegrityError:
                return False
            finally: j.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(lambda _:writer(),range(2))),[False,True])

if __name__ == "__main__":
    unittest.main()
