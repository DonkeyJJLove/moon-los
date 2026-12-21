import unittest
import hypotheses_v2 as h
from test_investigation12 import sample
class Identity(unittest.TestCase):
    def links(self,rows):
        return h.connections({(e['log'],e['record']):e for e in rows})
    def test_foreign_provider(self):
        r=sample();r[1]['provider']='Other';self.assertEqual(self.links(r),[])
    def test_foreign_channel(self):
        r=sample();r[1]['log']='Application';self.assertEqual(self.links(r),[])
    def test_equal_time(self):
        r=sample();r[1]['utc']=r[0]['utc'];self.assertEqual(self.links(r),[])
    def test_ambiguous_birth(self):
        r=sample();r.append(dict(r[0],record=8));self.assertEqual(self.links(r),[])
    def test_offset_order(self):
        r=sample();r[1]['utc']='2026-12-21T10:00:00+01:00';self.assertEqual(self.links(r),[])
    def test_placeholder_bits(self):
        r=[dict(log='Microsoft-Windows-Bits-Client/Operational',provider='Microsoft-Windows-Bits-Client',record=i,id=c,utc='2026-12-21T09:00:0%dZ'%i,data={'jobId':'-'}) for i,c in [(1,3),(2,4)]]
        self.assertEqual(self.links(r),[])

    def test_100ns(self):
        r=sample();r[0]['utc']='2026-12-21T09:00:01.0000001Z';r[1]['utc']='2026-12-21T09:00:01.0000002Z'
        self.assertEqual(self.links(r),[(1,2)])
    def test_malformed_hold(self):
        from test_investigation12 import core,stub
        r=sample();r[0]['utc']='invalid'
        self.assertTrue(h.investigate(core,lambda *a:r,stub).startswith('HOLD'))
    def test_budget(self):
        from test_investigation12 import core
        r=[dict(log='System',record=i,utc='2026-12-21T09:00:01Z',id=1,provider='test',data={'x':'a'*300}) for i in range(100)]
        r += [dict(log='Security',record=101,utc='2026-12-21T09:00:02Z',id=4688,provider='Microsoft-Windows-Security-Auditing',data={'NewProcessId':'100','NewProcessName':'C:\\Lab\\Alpha.exe'}),
              dict(log='Security',record=102,utc='2026-12-21T09:00:03Z',id=5156,provider='Microsoft-Windows-Security-Auditing',data={'ProcessId':'100','Application':'C:\\Lab\\Alpha.exe'})]
        calls=[]
        def ask(*a):calls.append(1);return None
        report=h.investigate(core,lambda *a:r,ask)
        self.assertLessEqual(len(calls),64)
        self.assertIn('przekroczono bud?et zapyta? modeli',report)

    def test_graph_100ns(self):
        from evidence_graph_fix import build
        r=sample();r[0]['utc']='2026-12-21T09:00:01.0000002Z';r[1]['utc']='2026-12-21T09:00:01.0000001Z'
        self.assertEqual([x['record'] for x in build(r)['records']],[4,1])
    def test_http_budget(self):
        from unittest.mock import patch
        from test_investigation12 import core
        r=[dict(log='System',record=i,utc='2026-12-21T09:00:01Z',id=1,provider='test',data={'x':'a'*300}) for i in range(100)]
        r += [dict(log='Security',record=101,utc='2026-12-21T09:00:02Z',id=4688,provider='Microsoft-Windows-Security-Auditing',data={'NewProcessId':'100','NewProcessName':'C:\\Lab\\Alpha.exe'}),
              dict(log='Security',record=102,utc='2026-12-21T09:00:03Z',id=5156,provider='Microsoft-Windows-Security-Auditing',data={'ProcessId':'100','Application':'C:\\Lab\\Alpha.exe'})]
        calls=[]
        def transport(*a,**kw):
            calls.append(1)
            if a[1]=='GET':
                return {'data':[{'id':v} for v in h.MODELS.values()]}
            raise ValueError('offline')
        with patch.object(h,'request',transport):
            report=h.investigate(core,lambda *a:r)
        self.assertLessEqual(len(calls),128)
        self.assertIn('przekroczono bud?et zapyta? modeli',report)
