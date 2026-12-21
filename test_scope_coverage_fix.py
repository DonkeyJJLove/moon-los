import unittest
import hypotheses_v2 as h
from test_investigation12 import sample,core,stub
class ScopeCoverage(unittest.TestCase):
    def test_expanded_scope_records(self):
        def fetch(t,s):
            return [dict(gap='Security',why='empty')] if s==60 else sample()
        r=h.investigate(core,fetch,stub)
        self.assertIn('60 s: Security: 0 rekordow (empty)',r)
        self.assertIn('300 s: Security: 2 rekordow',r)
        self.assertIn('900 s: Security: 2 rekordow',r)
    def test_missing_later_cannot_be_empty(self):
        channels=('System','Application','Microsoft-Windows-Windows Defender/Operational','Security','Microsoft-Windows-Bits-Client/Operational')
        r=h.investigate(core,lambda t,s:[dict(gap=c,why='empty') for c in channels] if s<900 else [],stub)
        self.assertTrue(r.startswith('HOLD'))
