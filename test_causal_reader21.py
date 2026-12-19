import unittest
from pathlib import Path
from causal_reader21 import read_episode
import test_causal_journal21 as fixtures
from test_causal21 import KEY

class ReaderContract(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.JournalContract()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
    def read(self, **kw):
        args = dict(path=self.f.path,caseid="case",generation=7,key=KEY)
        args.update(kw)
        return read_episode(**args)
    def test_published(self):
        self.f.publish()
        self.assertEqual(self.read()["verdict"],"LIVE")
    def test_unpublished(self):
        self.assertEqual(self.read()["verdict"],"HOLD")
    def test_stale(self):
        self.f.publish()
        self.assertEqual(self.read(generation=8)["verdict"],"HOLD")
    def test_wrong_key(self):
        self.f.publish()
        self.assertEqual(self.read(key=b"x"*32)["verdict"],"HOLD")
    def test_missing_database(self):
        path = Path(self.f.tmp.name)/"missing.sqlite"
        self.assertEqual(self.read(path=path)["verdict"],"HOLD")
        self.assertFalse(path.exists())
    def test_tampered_publication(self):
        self.f.publish()
        self.f.j.db.execute("UPDATE publication SET envelope=?",(b"invalid",))
        self.assertEqual(self.read()["verdict"],"HOLD")

if __name__ == "__main__":
    unittest.main()
