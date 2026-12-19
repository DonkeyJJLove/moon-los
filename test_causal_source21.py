import json
import unittest
from dataclasses import asdict
import test_causal21 as fixtures
from causal_source21 import from_envelope, MAX_BYTES

class SourceContract(unittest.TestCase):
    def setUp(self):
        f = fixtures.Causal21Contract()
        f.setUp()
        m, sig = f.seal()
        self.obj = {"manifest": m, "signature": sig,
                    "channels": {k:[asdict(r) for r in v] for k,v in f.channels.items()}}
    def read(self, raw=None, generation=7):
        return from_envelope(json.dumps(self.obj).encode() if raw is None else raw,
                             key=fixtures.KEY, caseid="case", generation=generation)
    def test_valid(self):
        self.assertEqual(self.read()["verdict"], "LIVE")
    def test_deleted(self):
        self.obj["channels"]["consumed"].clear()
        self.assertEqual(self.read()["verdict"], "HOLD")
    def test_duplicate_key(self):
        self.assertEqual(self.read(b'{"manifest":{},"manifest":{}}')["verdict"], "HOLD")
    def test_size(self):
        self.assertEqual(self.read(b"x"*(MAX_BYTES+1))["verdict"], "HOLD")
    def test_generation(self):
        self.assertEqual(self.read(generation=8)["verdict"], "HOLD")
    def test_unknown_channel(self):
        self.obj["channels"]["extra"] = []
        self.assertEqual(self.read()["verdict"], "HOLD")
    def test_invalid_json(self):
        self.assertEqual(self.read(b"not json")["verdict"], "HOLD")
    def test_no_secret_in_report(self):
        self.assertNotIn(fixtures.KEY.decode(), json.dumps(self.read()))

if __name__ == "__main__":
    unittest.main()
