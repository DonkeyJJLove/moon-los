import unittest
import hypotheses_v2 as h
from test_investigation12 import core

CHANNELS=('System','Application','Microsoft-Windows-Windows Defender/Operational','Security','Microsoft-Windows-Bits-Client/Operational')
def irrelevant():
    rows=[]
    for i in range(8):
        rows.append(dict(log='System',provider='Microsoft-Windows-Kernel-General',id=24,
                         utc='2026-12-21T15:44:%02dZ'%i,record=i+1,data={}))
    rows.append(dict(log='Application',provider='VSS',id=8224,
                     utc='2026-12-21T15:30:43Z',record=9,data={}))
    rows.extend(dict(gap=name,why='empty') for name in CHANNELS if name not in ('System','Application'))
    rows.append(dict(gap='Microsoft-Windows-Sysmon/Operational',why='absent'))
    return rows

class OperatorReport(unittest.TestCase):
    def test_irrelevant_records_are_explained_without_models(self):
        calls=[]
        report=h.investigate(core,lambda *a:irrelevant(),lambda *a:calls.append(a))
        self.assertTrue(report.startswith('BRAK POTWIERDZONEJ RELACJI'))
        self.assertIn('nie \u0142\u0105cz\u0105 ich w sekwencj\u0119',report)
        self.assertIn('O\u015a CZASU I GRAF',report)
        self.assertIn('9 w\u0119z\u0142\u00f3w / 0 kraw\u0119dzi',report)
        self.assertIn('Niezale\u017cny algorytm referencyjny: 0 kraw\u0119dzi. Zgodno\u015b\u0107: TAK.',report)
        self.assertIn('Wywo\u0142ania modeli: 0',report)
        self.assertEqual(calls,[])
        self.assertNotIn('UNVERIFIED MODEL HYPOTHESES',report)
        self.assertNotIn('?',report)
    def test_empty_report_is_concise(self):
        rows=[dict(gap=name,why='empty') for name in CHANNELS]
        rows.append(dict(gap='Microsoft-Windows-Sysmon/Operational',why='absent'))
        report=h.investigate(core,lambda *a:rows,lambda *a:None)
        self.assertTrue(report.startswith('BRAK ZDARZE\u0143'))
        self.assertIn('Decyzja: brak podstaw',report)
        self.assertIn('Modele lokalne: niewywo\u0142ane',report)
        self.assertLess(len(report),900)
