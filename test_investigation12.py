from unittest import TestCase
import hypotheses_v2 as h

def sample(other=False):
    def event(i,code,**data):
        return dict(log='Security',provider='Microsoft-Windows-Security-Auditing',
                    id=code,utc='2026-12-21T09:00:0%dZ'%i,record=i,data=data)
    rows=[event(1,4688,NewProcessId='0x64',NewProcessName='C:\\Lab\\Alpha.exe'),
          event(4,5156,ProcessId='100',Application='C:\\Lab\\Alpha.exe',DestAddress='192.0.2.1',DestPort='443')]
    if other:
        rows[1]['data']['Application']='C:\\Lab\\Beta.exe'
        rows.append(event(2,4689,ProcessId='100'))
        rows.append(event(3,4688,NewProcessId='100',NewProcessName='C:\\Lab\\Beta.exe'))
    return rows

core=dict(utc='2026-12-21T09:00:05+00:00',rules=[],sources=[])
def stub(name,packet,prev,timeout):
    return dict(claim="connection_allowed",start_E=1,skutek_E=2,wniosek='test',alternatywa='test',falsyfikacja='test',dowody=list(packet['E']))

class Investigation(TestCase):
    def test_pid_reuse(self):
        for other,pair in [(False,'(1, 2)'),(True,'(4, 2)')]:
            report=h.investigate(core,lambda *a:sample(other),stub)
            self.assertIn(pair,report)
            if other:self.assertNotIn('(1, 2)',next(x for x in report.splitlines() if x.startswith('Verified consensus:')))
    def test_no_data(self):
        self.assertIn('HOLD',h.investigate(core,lambda *a:[],stub))
    def test_offline(self):
        self.assertIn('HOLD',h.investigate(core,lambda *a:sample(),lambda *a:None))
    def test_contradiction(self):
        self.assertIn('HOLD',h.investigate(core,lambda t,s:sample(s==300),stub))
    def test_gap(self):
        self.assertIn('HOLD',h.investigate(core,lambda *a:sample()+[dict(gap='Security',why='limit')],stub))
    def test_different_image(self):
        rows=sample()
        rows[1]['data']['Application']='Beta.exe'
        self.assertIn('BRAK POTWIERDZONEJ RELACJI',h.investigate(core,lambda *a:rows,stub))

    def test_inverted(self):
        def wrong(*a):
            return dict(stub(*a),start_E=2,skutek_E=1)
        self.assertIn('HOLD',h.investigate(core,lambda *a:sample(),wrong).splitlines()[0])
