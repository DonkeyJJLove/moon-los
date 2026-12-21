import hashlib
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent
FILES = ("window_analysis.py", "hypotheses_v2.py", "evidence_graph_fix.py", "observation_time_fix.py")

class PortablePins(unittest.TestCase):
    def test_pinned_sources_are_lf_and_match(self):
        pins = (ROOT / "Pins3.cs").read_text(encoding="utf-8")
        for name in FILES:
            raw = (ROOT / name).read_bytes()
            self.assertNotIn(b"\r\n", raw, name)
            digest = hashlib.sha256(raw).hexdigest().upper()
            match = re.search(r'\{"' + re.escape(name) + r'","([0-9a-fA-F]{64})"\}', pins)
            self.assertIsNotNone(match, name)
            self.assertEqual(digest, match.group(1).upper(), name)

if __name__ == "__main__":
    unittest.main()