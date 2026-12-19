import unittest
from causal_adapter21 import assess
from causal_plan21 import Probe
import test_causal21 as fixtures
from test_causal21 import KEY

class AdapterContract(unittest.TestCase):
    def test_authenticated_live(self):
        fixture = fixtures.Causal21Contract()
        fixture.setUp()
        m, sig = fixture.seal()
        result = assess(manifest=m, signature=sig, channels=fixture.channels,
                        key=KEY, caseid="case", generation=7)
        self.assertEqual(result.verdict, "LIVE")
        self.assertIsNone(result.next_observation)

    def test_unique_hypothesis_cannot_certify(self):
        result = assess(caseid="case", generation=7, hypotheses=("ai",))
        self.assertEqual(result.verdict, "HOLD")

    def test_missing_evidence_requests_probe(self):
        p = Probe("authority", 1, (("ai",1),("rule",0)))
        result = assess(caseid="case", generation=7,
                        hypotheses=("ai","rule"), probes=(p,), budget=1)
        self.assertEqual(result.verdict, "HOLD")
        self.assertEqual(result.next_observation, "authority")

    def test_tamper_cannot_certify(self):
        fixture = fixtures.Causal21Contract()
        fixture.setUp()
        m, sig = fixture.seal()
        fixture.channels["consumed"].clear()
        result = assess(manifest=m, signature=sig, channels=fixture.channels,
                        key=KEY, caseid="case", generation=7)
        self.assertEqual(result.verdict, "HOLD")

if __name__ == "__main__":
    unittest.main()
