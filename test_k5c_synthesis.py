"""K5C: synthetic replay of confusing operator summaries; no host records."""
import unittest
from unittest.mock import patch
import hypotheses_v2 as h
import evidence_graph_fix as g
from test_i1_candidate_only import covered
from test_i2_trigger import core, rows
from test_k5a_report import pair
from test_k3_operator_report import BITS

def example():
    a,b=pair()
    a.update(utc='2026-01-01T09:59:42Z',record=10)
    b.update(utc='2026-01-01T09:59:43Z',record=11)
    tail=dict(a,id=4,record=14,utc='2026-01-01T09:59:46Z')
    x=dict(a,id=59,record=12,utc='2026-01-01T09:59:44Z',data={'transferId':'synthetic-transfer'})
    y=dict(x,id=60,record=13,utc='2026-01-01T09:59:45Z')
    scm=rows()[0]
    scm['data'].update(param4='BITS',param2='manual',param3='auto')
    return [scm,a,b,x,y,tail]

class K5C(unittest.TestCase):
    def run_report(self, c, events, **kwargs):
        with patch.object(h,'plan_l3',return_value={'status':'ADVISORY','proposals':[]}),patch.object(h,'request') as tx:
            report=h.investigate(c,lambda *a:covered(events),operator_case=True,**kwargs)
        tx.assert_not_called()
        return report

    def test_partial_report_explicitly_distinguishes_three_relation_classes(self):
        report=self.run_report(core(),example(),basis='novel')
        self.assertTrue(report.startswith('HOLD'))
        self.assertIn('K5C | SYNTEZA DOWODOWA',report)
        self.assertIn('Kandydaci deterministyczni: 2; L2 po bramce: 0; lokalne ustalenia BITS: 1',report)
        self.assertIn('JobId i transferId nie zostały powiązane',report)
        self.assertIn('Security 4799/0: oczekiwano 1, odczytano 0',report)
        self.assertIn('Synthetic update',report)
        self.assertIn('example.exe',report)
        self.assertIn('KRAWĘDZIE KANDYDACKIE (nie L2)',report)
        self.assertNotIn('HIPOTEZY MODELI ?',report)
        self.assertIn('Weryfikacja krawędzi: 0 wywołań generacji / 0 żądań HTTP',report)

    def test_all_original_ok_does_not_invent_gap(self):
        c=core()
        c['sources'][3]['state']='available'
        c['rules']=[dict(id='rule/pair13',value='T')]
        ev=[dict(log='Application',provider='Microsoft-Windows-Security-SPP',id=16384,record=20,utc='2026-01-01T09:59:40Z',data={})]
        report=self.run_report(c,ev,basis='pair13')
        self.assertNotIn('Późniejszy pusty odczyt nie usuwa pierwotnej luki',report)
        self.assertIn('Pierwotne liczniki i filtrowany odczyt dotyczą różnych zakresów',report)
        self.assertIn('Security-SPP',report)
        self.assertIn('NIE DOTYCZY',report)

    def test_actual_gap_keeps_warning(self):
        c=core()
        c['sources'][3].update(quality='gap',state='denied',total=None)
        c['rules']=[dict(id='rule/gap',value='T')]
        report=self.run_report(c,[],basis='gap')
        self.assertIn('Późniejszy pusty odczyt nie usuwa pierwotnej luki',report)

    def test_disagreeing_oracle_no_candidate_promotion(self):
        with patch.object(g,'reference_connections',return_value=[]):
            report=self.run_report(core(),example(),basis='novel')
        self.assertIn('Kandydaci deterministyczni: 2; L2 po bramce: 0; lokalne ustalenia BITS: 0',report)
        self.assertIn('NIEZGODNE ALGORYTMY',report)
        self.assertNotIn('JobId i transferId nie zostały powiązane',report)
        self.assertNotIn('Wspólne zadanie BITS',report)

    def test_unrelated_ids_do_not_bridge(self):
        events=example()
        events[2]['data']['jobId']='other'
        report=self.run_report(core(),events,basis='novel')
        self.assertIn('lokalne ustalenia BITS: 0',report)
        self.assertNotIn('Wspólne zadanie BITS',report)
        self.assertIn('L2 po bramce: 0',report)

if __name__=='__main__': unittest.main()
