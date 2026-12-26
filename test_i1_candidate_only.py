"""Experimental pair-scoped model verification; all-page default is unchanged."""
import unittest
import hypotheses_v2 as h
from test_condition_change_fix import bits, bits_stub, core
from test_investigation12 import sample, stub


def unrelated(n):
    return [dict(log='System',record=i+100,utc='2026-12-21T09:00:00Z',id=1,
                 provider='synthetic',data={'x':'a'*300}) for i in range(n)]


def covered(rows):
    channels=('System','Application','Microsoft-Windows-Windows Defender/Operational',
              'Security','Microsoft-Windows-Sysmon/Operational','Microsoft-Windows-Bits-Client/Operational')
    observed={r.get('log',r.get('gap')) for r in rows}
    return list(rows)+[dict(gap=c,why='absent' if 'Sysmon' in c else 'empty')
                       for c in channels if c not in observed]


class CandidateOnly(unittest.TestCase):
    def test_only_candidate_pair_and_no_redundant_calls(self):
        calls=[]
        def ask(n,p,prev,t):
            calls.append((n,p))
            return bits_stub(n,p,prev,t)
        def fetch(_utc,seconds):
            return covered(bits()+unrelated({60:10,300:25,900:100}[seconds]))
        report=h.investigate(core,fetch,ask,candidate_only=True)
        self.assertTrue(report.startswith('POTWIERDZONE RELACJE'),report[:140])
        self.assertEqual(len(calls),2)
        for _,p in calls:
            self.assertEqual(set(p['E']),{1,2})
            self.assertEqual(p['pary_do_weryfikacji_start_E_skutek_E'],[(1,2)])
        self.assertIn('oraz 90 dalszych rekordów',report)

    def test_pid_lifecycle_context_retained(self):
        seen=[]
        def ask(n,p,prev,t):
            seen.append(set(p['E']))
            return dict(stub(n,p,prev,t),start_E=4,skutek_E=2)
        report=h.investigate(core,lambda *a:covered(sample(True)),ask,candidate_only=True)
        self.assertTrue(report.startswith('POTWIERDZONE RELACJE'))
        self.assertTrue(all({1,2,3,4}<=x for x in seen))
        self.assertEqual(len(seen),2)

    def test_known_source_gap_blocks_even_with_pair(self):
        calls=[]
        def ask(*a):
            calls.append(a)
            return bits_stub(*a)
        report=h.investigate(core,lambda *a:covered(bits()+[dict(gap='Security',why='inaccessible')]),ask,candidate_only=True)
        self.assertTrue(report.startswith('HOLD'))
        self.assertEqual(calls,[])

    def test_full_store_digest_unchanged(self):
        rows=covered(bits()+unrelated(4))
        def ask(n,p,prev,t):
            if p['pary_do_weryfikacji_start_E_skutek_E']:
                return bits_stub(n,p,prev,t)
            return dict(claim='no_relation',start_E=0,skutek_E=0,wniosek='test',alternatywa='test',
                        falsyfikacja='test',dowody=list(p['E']))
        a=h.investigate(core,lambda *a:rows,ask)
        b=h.investigate(core,lambda *a:rows,ask,candidate_only=True)
        digest=lambda report:next(x for x in report.splitlines() if x.startswith('SHA-256'))
        self.assertEqual(digest(a),digest(b))

    def test_paired_cost_on_identical_evidence(self):
        def fetch(_utc,seconds):
            return covered(bits()+unrelated({60:10,300:25,900:100}[seconds]))
        metrics=[]
        for mode in (False,True):
            calls=[]
            def ask(n,p,prev,t):
                calls.append((len(p['E']),bool(p['pary_do_weryfikacji_start_E_skutek_E'])))
                if p['pary_do_weryfikacji_start_E_skutek_E']:
                    return bits_stub(n,p,prev,t)
                return dict(claim='no_relation',start_E=0,skutek_E=0,wniosek='test',alternatywa='test',
                            falsyfikacja='test',dowody=list(p['E']))
            report=h.investigate(core,fetch,ask,candidate_only=mode)
            self.assertTrue(report.startswith('POTWIERDZONE RELACJE'))
            digest=next(x for x in report.splitlines() if x.startswith('SHA-256'))
            metrics.append((len(calls),sum(x[0] for x in calls),sum(not x[1] for x in calls),digest))
        self.assertEqual(metrics[0][:3],(22,260,14))
        self.assertEqual(metrics[1][:3],(2,4,0))
        self.assertEqual(metrics[0][3],metrics[1][3])

    def test_experimental_mode_requires_boolean(self):
        with self.assertRaises(ValueError):
            h.investigate(core,candidate_only=1)
