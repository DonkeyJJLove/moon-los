import unittest
from unittest.mock import patch
import hypotheses_v2 as h
from test_k3_operator_report import BITS, DEFENDER, SYSMON

class GapReport(unittest.TestCase):
    def core(self, quality='gap', state='denied'):
        return dict(utc='2000-01-01T00:00:10Z',rules=[dict(id='rule/gap',value='T')],sources=[
            dict(name=n,quality='ok',state='available',total=0) for n in ('System','Application','Defender')]+[
            dict(name='Security',quality=quality,state=state,total=None)])

    def test_denial_at_observation_is_not_empty_replay(self):
        rows=[dict(gap=n,why='empty') for n in ('System','Application',DEFENDER,'Security',BITS)]+[dict(gap=SYSMON,why='absent')]
        with patch.object(h,'request') as tx:
            report=h.investigate(self.core(),lambda *a:rows,basis='gap',operator_case=True)
        tx.assert_not_called()
        self.assertTrue(report.startswith('HOLD'))
        self.assertIn('Security: quality=gap, state=denied, total=UNKNOWN',report)
        self.assertIn('Security: 0 pasuj\u0105cych rekord\u00f3w; stan=empty',report)
        self.assertIn('PIERWOTNE OKNO',report)
        self.assertIn('ODCZYT REKONSTRUKCYJNY',report)

    def test_backlog_keeps_separate_reason(self):
        rows=[dict(gap=n,why='empty') for n in ('System','Application',DEFENDER,'Security',BITS)]+[dict(gap=SYSMON,why='absent')]
        report=h.investigate(self.core('more','available'),lambda *a:rows,basis='gap',operator_case=True)
        self.assertTrue(report.startswith('HOLD'))
        self.assertIn('Security: quality=more, state=available, total=UNKNOWN',report)

if __name__=='__main__': unittest.main()
