import unittest
from dataclasses import replace
from causal_config21 import SourceConfig, configured_report
import test_causal_journal21 as fixtures
from test_causal21 import KEY

class ConfigContract(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.JournalContract()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        self.f.publish()
        self.config = SourceConfig(self.f.path,"case",7,KEY)
    def test_default(self):
        self.assertEqual(configured_report()["verdict"],"HOLD")
    def test_disabled(self):
        self.assertEqual(configured_report(self.config)["verdict"],"HOLD")
    def test_enabled(self):
        self.assertEqual(configured_report(replace(self.config,enabled=True))["verdict"],"LIVE")
    def test_stale(self):
        self.assertEqual(configured_report(replace(self.config,enabled=True,generation=8))["verdict"],"HOLD")
    def test_key_hidden(self):
        self.assertNotIn(KEY.decode(),repr(self.config))
    def test_invalid_key(self):
        self.assertEqual(configured_report(replace(self.config,enabled=True,key=b"bad"))["verdict"],"HOLD")

if __name__ == "__main__":
    unittest.main()
