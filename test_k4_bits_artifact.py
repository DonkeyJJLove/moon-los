"""K4: falsification of current-state projection; no real configuration changes."""
import copy
import unittest
from unittest.mock import patch
import hypotheses_v2 as h

def records():
    return [dict(log='System',provider='Service Control Manager',id=7040,record=1,
                 utc='2000-01-01T00:00:07Z',data={'param4':'BITS','param3':'demand start'})]

class K4(unittest.TestCase):
    def run_projection(self, rows=None, result=None, allowed=True, budget=5):
        rows=records() if rows is None else rows
        before=copy.deepcopy(rows)
        result={'registry':3,'cim':'Manual'} if result is None else result
        with patch.object(h,'read_bits_start',return_value=result) as reader:
            lines=h.bits_artifact_lines(rows,allowed,budget)
        self.assertEqual(rows,before)
        return '\n'.join(lines),reader.call_count

    def test_equal_sources_current_only(self):
        text,count=self.run_projection()
        self.assertEqual(count,1)
        self.assertIn('Manual',text)
        self.assertIn('ZGODNY BIEŻĄCY STAN',text)
        self.assertIn('nie dowodzi stanu historycznego',text)
        self.assertIn('E1',text)
    def test_change_only_observation(self):
        a,_=self.run_projection()
        b,_=self.run_projection(result={'registry':4,'cim':'Disabled'})
        self.assertNotEqual(a,b)
        self.assertIn('Disabled',b)
        self.assertIn('nie dowodzi stanu historycznego',b)
        self.assertEqual(records()[0]['data']['param3'],'demand start')
    def test_disagree_or_bad_type(self):
        for result in ({'registry':3,'cim':'Disabled'},{'registry':True,'cim':'System'},
                       {'registry':3,'cim':None},{'registry':99,'cim':'Manual'},
                       {'registry':3,'cim':'Manual','extra':'untrusted'}):
            t,n=self.run_projection(result=result)
            self.assertEqual(n,1)
            self.assertIn('HOLD',t)
            self.assertNotIn('ZGODNY BIEŻĄCY STAN',t)
    def test_no_identity_no_read(self):
        for data in ({'param1':'BITS'}, {'param4':'BITS/other'}, {'param4':'BITS','ServiceName':'other'}):
            r=records(); r[0]['data']=data
            t,n=self.run_projection(r)
            self.assertEqual(n,0)
            self.assertIn('HOLD',t)
    def test_wrong_provider_and_ambiguous(self):
        r=records(); r[0]['provider']='other'
        self.assertEqual(self.run_projection(r)[1],0)
        self.assertEqual(self.run_projection(records()*2)[1],0)
    def test_stop_and_budget(self):
        self.assertEqual(self.run_projection(allowed=False)[1],0)
        self.assertEqual(self.run_projection(budget=4.99)[1],0)
    def test_error_no_exception_detail(self):
        with patch.object(h,'read_bits_start',side_effect=TimeoutError('private')):
            text='\n'.join(h.bits_artifact_lines(records(),True,5))
        self.assertIn('HOLD',text)
        self.assertNotIn('private',text)

    def test_same_report_except_k4_and_cost(self):
        import test_k3_operator_report as k3
        synthetic=k3.rows()
        synthetic[0]['data']['param4']='BITS'
        def run(result):
            with patch.object(h,'plan_l3',return_value={'status':'ADVISORY'}),\
                 patch.object(h,'read_bits_start',return_value=result) as reader:
                report=h.investigate(k3.CORE,lambda *a:synthetic,operator_case=True,artifact_allowed=lambda:True)
            self.assertEqual(reader.call_count,1)
            lines=report.splitlines()
            start=next(i for i,l in enumerate(lines) if l.startswith('K4 |'))
            end=next(i for i in range(start+1,len(lines)) if not lines[i])
            return [l for l in lines[:start]+lines[end:] if not l.startswith('Czas:')],lines[start:end]
        a,ka=run({'registry':3,'cim':'Manual'})
        b,kb=run({'registry':4,'cim':'Disabled'})
        self.assertEqual(a,b)
        self.assertNotEqual(ka,kb)
        self.assertTrue(any(l.startswith('SHA-256 zestawu dowodowego:') for l in a))
        self.assertTrue(any(l.startswith('Decyzja K3: HOLD') for l in a))

if __name__=='__main__': unittest.main()
