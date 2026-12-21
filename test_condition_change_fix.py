import unittest
import hypotheses_v2 as h
from test_investigation12 import core,sample,stub
from test_operator_report_fix import irrelevant,CHANNELS

def empty():
    return [dict(gap=name,why='empty') for name in CHANNELS]+[
        dict(gap='Microsoft-Windows-Sysmon/Operational',why='absent')]

def bits(identity='A'):
    return [
        dict(log='Microsoft-Windows-Bits-Client/Operational',provider='Microsoft-Windows-Bits-Client',
             id=3,record=1,utc='2026-12-21T09:00:01Z',data={'jobId':identity}),
        dict(log='Microsoft-Windows-Bits-Client/Operational',provider='Microsoft-Windows-Bits-Client',
             id=4,record=2,utc='2026-12-21T09:00:02Z',data={'jobId':identity})]

def bits_stub(name,packet,prev,timeout):
    pair=packet['pary_do_weryfikacji_start_E_skutek_E'][0]
    return dict(claim='job_completion',start_E=pair[0],skutek_E=pair[1],
                wniosek='Zako?czenie tego samego zadania BITS.',
                alternatywa='Dwa etapy legalnego aktualizatora.',
                falsyfikacja='Niezgodny jobId obala relacj?.',dowody=list(pair))

class ConditionChanges(unittest.TestCase):
    def test_state_transition_matrix(self):
        conflict=lambda n,p,prev,t:dict(bits_stub(n,p,prev,t),claim='transfer_completion')
        cases=[
            ('quiet',lambda *a:empty(),stub,'BRAK ZDARZE\u0143'),
            ('irrelevant',lambda *a:irrelevant(),stub,'BRAK POTWIERDZONEJ RELACJI'),
            ('process relation',lambda *a:sample(),stub,'POTWIERDZONE RELACJE'),
            ('BITS relation',lambda *a:bits(),bits_stub,'POTWIERDZONE RELACJE'),
            ('model conflict',lambda *a:bits(),conflict,'HOLD'),
            ('source loss',lambda *a:bits()+[dict(gap='Security',why='inaccessible')],bits_stub,'HOLD'),
            ('record disappears',lambda t,s:bits() if s==60 else bits()[:1],bits_stub,'HOLD')]
        for name,fetch,ask,status in cases:
            with self.subTest(name=name):
                report=h.investigate(core,fetch,ask)
                self.assertTrue(report.startswith(status),report[:120])
                self.assertIn('POTWIERDZENIE DETERMINISTYCZNE',report) if status!='BRAK ZDARZE\u0143' else None
    def test_loss_then_recovery_changes_hold_to_verified(self):
        lost=h.investigate(core,lambda *a:bits()+[dict(gap='Security',why='inaccessible')],bits_stub)
        recovered=h.investigate(core,lambda *a:bits(),bits_stub)
        self.assertTrue(lost.startswith('HOLD'))
        self.assertTrue(recovered.startswith('POTWIERDZONE RELACJE'))
        self.assertIn('Zgodno\u015b\u0107: TAK',recovered)
    def test_identity_change_removes_edge_and_models(self):
        changed=bits();changed[1]['data']['jobId']='B'
        calls=[]
        report=h.investigate(core,lambda *a:changed,lambda *a:calls.append(a))
        self.assertTrue(report.startswith('BRAK POTWIERDZONEJ RELACJI'))
        self.assertIn('2 w\u0119z\u0142\u00f3w / 0 kraw\u0119dzi',report)
        self.assertEqual(calls,[])
    def test_pid_reuse_selects_current_generation(self):
        report=h.investigate(core,lambda *a:sample(True),lambda n,p,prev,t:dict(
            stub(n,p,prev,t),start_E=4,skutek_E=2,dowody=[4,2]))
        self.assertTrue(report.startswith('POTWIERDZONE RELACJE'))
        self.assertIn('KRAW\u0118DZIE  E4 -> E2',report)
        self.assertIn('Zgodno\u015b\u0107: TAK',report)
    def test_deadline_is_hold(self):
        report=h.investigate(core,lambda *a:bits(),bits_stub,max_seconds=0)
        self.assertTrue(report.startswith('HOLD'))
