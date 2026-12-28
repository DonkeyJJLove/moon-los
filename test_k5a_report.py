"""K5A: synthetic object identity, separate from completed transfer or alarm closure."""
import unittest
from unittest.mock import patch
import hypotheses_v2 as h
import evidence_graph_fix as g
from test_k3_operator_report import rows, CORE, BITS

def pair():
    data={'jobId':'{12345678-1234-4321-8123-123456789abc}',
          'processId':'42', 'ClientProcessStartKey':'10001'}
    return [
        dict(log=BITS,provider='Microsoft-Windows-Bits-Client',id=3,version=3,record=10,
             utc='2000-01-01T00:00:08Z',data=dict(data,jobTitle='Synthetic update',processPath='example.exe')),
        dict(log=BITS,provider='Microsoft-Windows-Bits-Client',id=16403,version=0,record=11,
             utc='2000-01-01T00:00:09Z',data=dict(data,fileCount='1'))]

class K5A(unittest.TestCase):
    def test_partial_identity_survives_unrelated_gap(self):
        events=[row for row in rows('denied') if row.get('log')!=BITS]+pair()
        with patch.object(h,'plan_l3',return_value={'status':'ADVISORY','proposals':[]}) as plan:
            report=h.investigate(CORE,lambda *a:events,operator_case=True)
        self.assertIn('HOLD |',report)
        self.assertIn('Wspólne zadanie BITS',report)
        self.assertIn('Synthetic update',report)
        self.assertIn('nie potwierdza zakończenia transferu',report)
        self.assertIn('Zakres planera: tylko ustalenie cząstkowe BITS',report)
        self.assertEqual(len(plan.call_args.args[0]['L0']),2)
        self.assertEqual(plan.call_args.args[0]['L2'],[])
        self.assertIn('Decyzja K3: HOLD',report)

    def test_exact_identity_and_independent_reference(self):
        a,b=pair()
        for records,expected in [([a,b],[(1,2)]),([b,a],[(2,1)])]:
            self.assertEqual(g.bits_object_pairs(records),expected)
            self.assertEqual(g.reference_bits_object_pairs(records),expected)

    def test_falsification(self):
        mutations=[
            lambda a,b:b['data'].update(jobId=''),
            lambda a,b:b['data'].update(jobId='{12345678-1234-4321-8123-123456789abd}'),
            lambda a,b:b['data'].update(processId='43'),
            lambda a,b:b['data'].update(ClientProcessStartKey='10002'),
            lambda a,b:b['data'].update(JobId='conflicting'),
            lambda a,b:b['data'].update(processId='0'),
            lambda a,b:b.update(version=1),
            lambda a,b:b.update(utc=a['utc']),
            lambda a,b:b.update(record=a['record']),
            lambda a,b:b.update(provider='other'),
        ]
        for change in mutations:
            a,b=pair();change(a,b)
            with self.subTest(change=change):
                self.assertEqual(g.bits_object_pairs([a,b]),[])
                self.assertEqual(g.reference_bits_object_pairs([a,b]),[])
        a,b=pair(); c=dict(b,record=12)
        self.assertEqual(g.bits_object_pairs([a,b,c]),[])
        self.assertEqual(g.reference_bits_object_pairs([a,b,c]),[])

    def test_incomplete_bits_source_not_promoted(self):
        events=[row for row in rows('denied') if row.get('log')!=BITS]+pair()+[dict(gap=BITS,why='limit')]
        with patch.object(h,'plan_l3') as plan:
            report=h.investigate(CORE,lambda *a:events,operator_case=True)
        plan.assert_not_called()
        self.assertNotIn('Wspólne zadanie BITS',report)

    def test_reference_disagreement_blocks_partial(self):
        events=[row for row in rows('denied') if row.get('log')!=BITS]+pair()
        with patch.object(g,'reference_bits_object_pairs',return_value=[]),patch.object(h,'plan_l3') as plan:
            report=h.investigate(CORE,lambda *a:events,operator_case=True)
        plan.assert_not_called()
        self.assertNotIn('Wspólne zadanie BITS',report)

class CursorReplay(unittest.TestCase):
    def setup_case(self):
        from test_i2_trigger import core, rows
        c=core()
        a,b=rows()
        b=dict(b,record=102)
        c['sources'][3].update(total=2,groups={'4799/0':1,'4624/0':1})
        login=dict(b,record=101,id=4624,data={})
        return c,a,b,login

    def test_exact_cursor_recovers_group_but_keeps_global_hold(self):
        from test_i1_candidate_only import covered
        c,a,b,login=self.setup_case()
        with patch.object(h,'security_cursor_rows',return_value=[b,login]) as read,patch.object(h,'request') as tx:
            report=h.investigate(c,lambda *a_:covered([a]),basis='novel',operator_case=True,cursor_bounds=(100,102))
        read.assert_called_once()
        tx.assert_not_called()
        self.assertIn('HOLD |',report)
        self.assertIn('zgodność kursora 1/1; odczyt czasowy 0/1',report)
        self.assertIn('C1 |',report)
        self.assertIn('SHA-256 odczytu kursora:',report)
        self.assertIn('Rozbieżność odczytu czasowego pozostaje',report)
        self.assertIn('L0 | Fakty: 1',report)

    def test_cursor_incomplete_duplicate_wrong_group_denied(self):
        from test_i1_candidate_only import covered
        c,a,b,login=self.setup_case()
        for result in ([b],[b,b],[b,dict(login,id=4634)],PermissionError()):
            with self.subTest(result=result),patch.object(h,'security_cursor_rows',side_effect=result if isinstance(result,Exception) else None,return_value=result),patch.object(h,'request') as tx:
                report=h.investigate(c,lambda *a_:covered([a]),basis='novel',operator_case=True,cursor_bounds=(100,102))
                tx.assert_not_called()
                self.assertIn('NIEROZSTRZYGNIĘTE',report)
                self.assertNotIn('zgodność kursora 1/1',report)

    def test_bounds_require_same_full_contiguous_committed_source(self):
        import window_analysis as wa
        from test_window_analysis import fixture,change,view
        with fixture('new') as db:
            change(db,19,3,to=100,source='UAC')
            change(db,20,3,to=101,source='UAC')
            self.assertEqual(wa.security_cursor_bounds(db,view(db)['core']),(100,101))
            for kw in (dict(to=102),dict(to=99),dict(source='different'),dict(gap=True)):
                change(db,20,3,to=101,source='UAC',gap=False)
                change(db,20,3,**kw)
                self.assertIsNone(wa.security_cursor_bounds(db,view(db)['core']))

    def test_cursor_reader_rejects_non_numeric_and_oversized(self):
        for lo,hi in ((True,2),(1,514),(3,2),('1',2),(1,2**63)):
            with self.assertRaises(ValueError):h.security_cursor_rows(lo,hi)
