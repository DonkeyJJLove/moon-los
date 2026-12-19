import unittest
from dataclasses import asdict, replace
import test_causal21 as fixtures
from causal_integrity21 import digest
from causal_producer21 import Closure, seal_episode
from causal_source21 import from_envelope

class ProducerContract(unittest.TestCase):
    def setUp(self):
        f = fixtures.Causal21Contract()
        f.setUp()
        self.channels = f.channels
        self.closures = self.synthetic_closures()
    def synthetic_closures(self):
        # Synthetic witness only; production closures must be independent.
        return {k: Closure("case",7,k,len(v),digest([asdict(r) for r in v]),True)
                for k,v in self.channels.items()}
    def seal(self):
        return seal_episode(caseid="case",generation=7,expected_steps=(0,1),
                            channels=self.channels,closures=self.closures,key=fixtures.KEY)
    def read(self, raw, generation=7):
        return from_envelope(raw,key=fixtures.KEY,caseid="case",generation=generation)
    def test_live(self):
        self.assertEqual(self.read(self.seal())["verdict"],"LIVE")
    def test_negative_complete(self):
        self.channels["consumed"]=[]
        self.closures=self.synthetic_closures()
        self.assertEqual(self.read(self.seal())["verdict"],"NONLIVE")
    def test_deleted_before_seal(self):
        self.channels["consumed"].clear()
        with self.assertRaises(ValueError): self.seal()
    def test_substitution(self):
        self.channels["consumed"][0]=replace(self.channels["consumed"][0],action=3)
        with self.assertRaises(ValueError): self.seal()
    def test_open_channel(self):
        self.closures["consumed"]=replace(self.closures["consumed"],closed=False)
        with self.assertRaises(ValueError): self.seal()
    def test_stale_closure(self):
        self.closures["consumed"]=replace(self.closures["consumed"],generation=6)
        with self.assertRaises(ValueError): self.seal()
    def test_replay(self):
        self.assertEqual(self.read(self.seal(),8)["verdict"],"HOLD")
    def test_missing_effect_even_if_closed(self):
        self.channels["effects"].pop()
        self.closures=self.synthetic_closures()
        with self.assertRaises(ValueError): self.seal()
    def test_duplicate_even_if_closed(self):
        self.channels["lineage"].append(self.channels["lineage"][0])
        self.closures=self.synthetic_closures()
        with self.assertRaises(ValueError): self.seal()

if __name__ == "__main__":
    unittest.main()
