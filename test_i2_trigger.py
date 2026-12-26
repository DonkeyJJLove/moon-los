"""I2.01: selected alarm evidence, standalone facts and fail-closed reconstruction."""
import os
import unittest
from unittest.mock import patch
import hypotheses_v2 as h
from test_i1_candidate_only import covered
from test_window_analysis import fixture, view, change

UTC='2026-01-01T10:00:00Z'

def core():
    sources=[dict(name=n,quality='ok',total=0,groups={}) for n in ('System','Application','Defender','Security')]
    sources[0].update(total=1,groups={'7040/4':1})
    sources[3].update(total=1,groups={'4799/0':1})
    return dict(utc=UTC,sources=sources,rules=[dict(id='rule/novel',value='T',
                           values={'groups':[['7040/4'],[],[],['4799/0']]})])

def rows():
    return [dict(log='System',provider='Service Control Manager',id=7040,level=4,
                 utc='2026-01-01T09:59:40Z',record=1,data={'param1':'synthetic'}),
            dict(log='Security',provider='Microsoft-Windows-Security-Auditing',id=4799,level=0,
                 utc='2026-01-01T09:59:41Z',record=2,data={'CallerProcessName':'synthetic.exe','TargetSid':'synthetic'})]

class SelectedBasis(unittest.TestCase):
    def report(self,records,fetch=None,which='novel'):
        calls=[]
        result=h.investigate(core(),fetch or (lambda *a:covered(records)),lambda *a:calls.append(a),
                             candidate_only=True,basis=which)
        self.assertEqual(calls,[])
        return result

    def test_selected_alarm_from_real_projection(self):
        with fixture('new') as db:
            change(db,20,0,groups={'7040/4':1})
            change(db,20,3,groups={'4799/0':1})
            plan=h.trigger_groups(view(db)['core'],'novel')
        self.assertEqual(plan,[('System',7040,4,1),('Security',4799,0,1)])

    def test_no_edge_still_has_facts(self):
        r=self.report(rows())
        self.assertTrue(r.startswith('BRAK POTWIERDZONEJ RELACJI'),r)
        self.assertEqual(r.count('ZGODNA LICZNOŚĆ'),2)
        self.assertIn('enumerację członkostwa',r)
        self.assertIn('zmianę typu uruchamiania usługi',r)
        self.assertIn('0 krawędzi',r)
        self.assertIn('brak Sysmon ogranicza',r)
        self.assertIn('Wywołania modeli: 0',r)
        self.assertIn('nie dowodzi tożsamości rekordów',r)

    def test_omission_wrong_level_wrong_time(self):
        for other in (None,dict(rows()[1],level=4),dict(rows()[1],utc='2026-01-01T09:58:00Z')):
            with self.subTest(other=other):
                r=self.report([rows()[0]]+([other] if other else []))
                self.assertTrue(r.startswith('HOLD'),r)
                self.assertIn('Security 4799/0 | agregat 1 | dopasowania w 60 s: 0',r)
                self.assertIn('BRAK DOPASOWANIA',r)

    def test_later_slice_never_backfills_trigger(self):
        r=self.report([],lambda _,s:covered(rows()[:1] if s==60 else rows()))
        self.assertTrue(r.startswith('HOLD'),r)
        self.assertIn('Security 4799/0 | agregat 1 | dopasowania w 60 s: 0',r)

    def test_extra_record_entering_prior_scope_is_not_stable(self):
        a,b=rows()
        result=self.report([],lambda _,s:covered([a,b] if s==60 else [a,b,dict(b,record=3)]))
        self.assertTrue(result.startswith('HOLD'),result)
        self.assertIn('NIESTABILNY ODCZYT',result)

    def test_all_empty_has_explicit_unresolved_basis(self):
        result=self.report([])
        self.assertTrue(result.startswith('HOLD'),result)
        self.assertEqual(result.count('BRAK DOPASOWANIA'),2)

    def test_candidate_pair_does_not_override_missing_trigger(self):
        from test_condition_change_fix import bits
        r=self.report([rows()[0]]+bits())
        self.assertTrue(r.startswith('HOLD'))
        self.assertIn('Wywołania modeli: 0',r)

    def test_duplicate_not_double_counted_conflict_holds(self):
        a,b=rows()
        self.assertEqual(self.report([a,b,b]).count('ZGODNA LICZNOŚĆ'),2)
        self.assertTrue(self.report([a,b,dict(b,level=4)]).startswith('HOLD'))

    def test_unavailable_not_empty(self):
        r=self.report([rows()[0],dict(gap='Security',why='inaccessible')])
        self.assertTrue(r.startswith('HOLD'))
        self.assertIn('NIEPEŁNY ODCZYT',r)

    def test_limit_no_silent_omission(self):
        c=core()
        c['sources'][3]['groups']={str(i)+'/0':1 for i in range(100,165)}
        c['rules'][0]['values']['groups'][3]=list(c['sources'][3]['groups'])
        with patch.object(h,'event_slice') as f:
            report=h.investigate(c,fetch=f,basis='novel')
        f.assert_not_called()
        self.assertIn('HOLD | limit grup',report)

    def test_filter_is_validated_integer_union(self):
        with patch.dict(os.environ,{'SystemRoot':'C:/Windows'}),patch('subprocess.check_output',return_value=b'') as read,patch('subprocess.CREATE_NO_WINDOW',0,create=True):
            h.event_slice(UTC,60,trigger_ids=(4799,),metadata=True)
            args,kw=read.call_args
            self.assertEqual(set(map(int,kw['env']['LOS_SECURITY_IDS'].split(','))),set(h.SECURITY_IDS)|{4799})
            self.assertIn('CallerProcessName',args[0][-1])
            self.assertEqual(kw['env']['LOS_METADATA'],'1')
            for invalid in ('4799;Write-Host bad',True,65536,-1):
                with self.assertRaises(ValueError):h.event_slice(UTC,60,trigger_ids=(invalid,))
            self.assertEqual(read.call_count,1)

    def test_false_basis_rejected(self):
        with self.assertRaises(ValueError): self.report(rows(),which='pair03')

    def test_basis_does_not_create_edges(self):
        from evidence_graph_fix import reference_connections
        records=rows()
        self.assertEqual(h.connections({(r['log'],r['record']):r for r in records}),[])
        self.assertEqual(reference_connections(records),[])
