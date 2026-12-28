"""K3 production report with frozen synthetic Windows records; no real model calls."""
import json
import unittest
from unittest.mock import patch
import hypotheses_v2 as h
import window_analysis as wa
import test_i1_operator_entry as entry

BITS='Microsoft-Windows-Bits-Client/Operational'
DEFENDER='Microsoft-Windows-Windows Defender/Operational'
SYSMON='Microsoft-Windows-Sysmon/Operational'
CORE=dict(utc='2000-01-01T00:00:10Z',rules=[],sources=[])

def rows(gap='empty'):
    return [
        dict(log='System',provider='Service Control Manager',id=7040,record=1,
             utc='2000-01-01T00:00:07Z',data={'param1':'Example service','param2':'manual','param3':'auto'}),
        dict(log=BITS,provider='Microsoft-Windows-Bits-Client',id=3,record=2,
             utc='2000-01-01T00:00:08Z',data={'JobId':'example-job'}),
        dict(gap='Application',why='empty'),dict(gap=DEFENDER,why='empty'),
        dict(gap='Security',why=gap),dict(gap=SYSMON,why='absent')]

class K3Report(unittest.TestCase):
    def run_report(self, gap='empty', answer='E1', other=None):
        calls=[]
        def transport(port,method,path,timeout,body=None):
            calls.append((path,timeout))
            name=next(k for k,v in h.PORTS.items() if v==port)
            model=h.MODELS[name]
            response=json.dumps(dict(pair='P1' if name=='Bielik' or other is None else other,evidence=[answer]))
            if path=='/v1/models':return dict(data=[dict(id=model)])
            if path=='/apply-template':return dict(prompt='\n'.join(m['content'] for m in body['messages']))
            if path=='/completion':
                return dict(model=model,stop=True,stop_type='eos',truncated=False,tokens_predicted=30,
                      generation_settings=dict(grammar='test',grammar_lazy=False,n_predict=512),content=response)
            return dict(model=model,choices=[dict(finish_reason='stop',message=dict(content=response))])
        with patch.object(h,'request',side_effect=transport):
            report=h.investigate(CORE,lambda *a:rows(gap),operator_case=True)
        return report,calls

    def test_zero_edges_still_explain_and_plan(self):
        report,calls=self.run_report()
        for value in ('K3 | RAPORT OPERATORSKI','Example service','example-job','0 relacji strukturalnych',
                      'Sysmon: brak potwierdzonego odczytu; stan=absent','Artefakty K1/K2: nie pozyskano',
                      'Status planera: ADVISORY','bielik:','gpt-oss:','Decyzja K3: HOLD',
                      'Planer K3: 2 wywołań generacji / 5 żądań HTTP'):
            self.assertIn(value,report)
        self.assertEqual(len(calls),5)
        self.assertTrue(all(0<t<=20 for _,t in calls))

    def test_gap_preserves_fact_and_blocks_ai(self):
        report,calls=self.run_report('denied')
        self.assertIn('Example service',report)
        self.assertIn('Security: brak potwierdzonego odczytu; stan=denied',report)
        self.assertIn('NOT_RUN',report)
        self.assertEqual(calls,[])

    def test_invalid_reference_never_promoted(self):
        report,calls=self.run_report(answer='E99')
        self.assertIn('Status planera: HOLD',report)
        self.assertNotIn('dowody: E99',report)
        self.assertIn('0 relacji strukturalnych',report)
        self.assertEqual(len(calls),5)

    def test_disagreement_not_consensus(self):
        report,_=self.run_report(other='P2')
        self.assertIn('Zgodność wyboru hipotez: NIE',report)
        self.assertIn('Decyzja K3: HOLD',report)

    def test_no_evidence_not_safety_claim(self):
        with patch.object(h,'request') as tx:
            report=h.investigate(CORE,lambda *a:[],operator_case=True)
        tx.assert_not_called()
        self.assertIn('K3 | RAPORT OPERATORSKI',report)
        self.assertIn('nie oznacza braku zagrożenia',report)

    def test_legacy_no_extra_planner(self):
        with patch.object(h,'request') as tx:
            report=h.investigate(CORE,lambda *a:rows())
        tx.assert_not_called()
        self.assertNotIn('K3 | RAPORT OPERATORSKI',report)

class K3Entry(unittest.TestCase):
    setUp=entry.OperatorEntry.setUp
    serve=entry.OperatorEntry.serve

    def test_k3_exact_route_and_database_unchanged(self):
        with patch.object(h,'investigate',return_value='K3 report') as investigate:
            result=self.serve(mode=wa.K3_MODE)
        kwargs=dict(investigate.call_args.kwargs)
        allowed=kwargs.pop('artifact_allowed')
        self.assertTrue(callable(allowed))
        self.assertEqual(kwargs,dict(basis=self.req['basis'],operator_case=True))
        self.assertEqual((result['mode'],result['hash'],result['run'],result['utc'],result['number'],result['case_id'],result['basis']),
                         (wa.K3_MODE,self.req['hash'],self.req['run'],self.req['utc'],self.req['i']+1,self.req['case'],self.req['basis']))
        self.assertIn('Tryb: RAPORT OPERATORSKI K3',result['text'])
        self.assertEqual(self.file.read_bytes(),self.before)

    def test_real_render_through_read_only_route(self):
        original=h.investigate
        def replay(core,**kwargs):
            from datetime import datetime,timedelta
            t=datetime.fromisoformat(core['utc'])
            events=rows()
            for row in events:
                if 'utc' in row: row['utc']=(t-timedelta(seconds=10-row['record'])).isoformat()
            return original(core,lambda *a:events,**kwargs)
        with patch.object(h,'investigate',side_effect=replay),patch.object(h,'request') as tx:
            result=self.serve(mode=wa.K3_MODE)
        # Fixture alarm basis differs from synthetic event IDs: hold, but facts survive.
        tx.assert_not_called()
        self.assertIn('K3 | RAPORT OPERATORSKI',result['text'])
        self.assertIn('Example service',result['text'])
        self.assertIn('Decyzja K3: HOLD',result['text'])
        self.assertEqual(self.file.read_bytes(),self.before)

    def test_reject_stale_snapshot_before_model(self):
        with patch.object(h,'investigate') as investigate,self.assertRaises(ValueError):
            self.serve(mode=wa.K3_MODE,hash='a'*64)
        investigate.assert_not_called()
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_rotation_during_report(self):
        def rotate(*args,**kwargs):
            self.ptr.write_text('20000102T000000000000Z')
            return 'K3 report'
        with patch.object(h,'investigate',side_effect=rotate),self.assertRaises((ValueError,OSError)):
            self.serve(mode=wa.K3_MODE)
        self.assertEqual(self.file.read_bytes(),self.before)

