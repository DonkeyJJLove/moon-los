"""I1.09: strict native transport is opt-in and fails closed."""
import json
import unittest
from unittest.mock import patch

import hypotheses_v2 as h
from test_condition_change_fix import bits, core
from test_i1_candidate_only import covered
from test_i1_model_readiness import two_pairs


class NativeTransport:
    def __init__(self, defect=None):
        self.defect=defect
        self.calls=[]
        self.messages=None
        self.schema=None

    def __call__(self, port, method, path, timeout, body=None):
        name=next(n for n, p in h.PORTS.items() if p==port)
        self.calls.append((name,method,path))
        if method=='GET':
            if self.defect=='inventory' and name=='Bielik':
                raise ConnectionRefusedError()
            return {'data':[{'id':h.MODELS[name]}]}
        if path=='/apply-template':
            self.messages=body['messages']
            self.assert_template=body['add_generation_prompt']
            if self.defect=='template_error':
                raise ValueError('transport')
            if self.defect=='altered_template':
                return {'prompt':'unrelated'}
            return {'prompt':'\n'.join(x['content'] for x in self.messages)}
        if path=='/completion':
            self.schema=body['json_schema']
            packet=json.loads(self.messages[1]['content'])['dane']
            data=self.reply(packet)
            if self.defect=='wrong_claim':
                data['claim']='connection_allowed'
            if self.defect=='missing_citations':
                data['dowody']=[packet['relation_options']['1'][0]]
            r=dict(model=h.MODELS[name],stop=True,stop_type='eos',truncated=False,
                   tokens_predicted=42,generation_settings=dict(grammar='root ::= ...',
                   grammar_lazy=False,n_predict=body['n_predict']),content=json.dumps(data))
            if self.defect=='wrong_identity': r['model']='wrong'
            if self.defect=='truncated': r['truncated']=True
            if self.defect=='length': r['stop_type']='limit'
            if self.defect=='missing_grammar': r['generation_settings']['grammar']=''
            if self.defect=='lazy_grammar': r['generation_settings']['grammar_lazy']=True
            if self.defect=='over_budget': r['tokens_predicted']=body['n_predict']+1
            if self.defect=='invalid_json': r['content']='not json'
            if self.defect=='invalid_type': r['tokens_predicted']=True
            if self.defect=='extra_field': r['content']=json.dumps(dict(data,unexpected=1))
            return r
        packet=json.loads(body['messages'][1]['content'])['dane']
        return dict(model=h.MODELS[name],choices=[dict(finish_reason='stop',
                    message={'content':json.dumps(self.reply(packet))})])

    @staticmethod
    def reply(packet):
        return dict(relation='1',claim='job_completion',dowody=packet['relation_options']['1'],
                    wniosek='test',alternatywa='test',falsyfikacja='test')


class NativeContract(unittest.TestCase):
    def run_case(self, t, rows=None, native=True):
        with patch.object(h,'request',t):
            return h.investigate(core,fetch=lambda *_:covered(bits() if rows is None else rows),
                                 candidate_only=True,native_bielik=native)

    def test_native_eligible_both_pairs(self):
        t=NativeTransport()
        result=self.run_case(t,two_pairs())
        self.assertTrue(result.startswith('POTWIERDZONE RELACJE'),result[:160])
        self.assertIn('Verified consensus: [(1, 2), (3, 4)]',result)
        self.assertEqual(t.calls.count(('Bielik','POST','/apply-template')),2)
        self.assertEqual(t.calls.count(('Bielik','POST','/completion')),2)
        self.assertEqual(t.calls.count(('GPT-OSS','POST','/v1/chat/completions')),2)
        self.assertEqual(t.calls.count(('Bielik','POST','/v1/chat/completions')),0)
        self.assertEqual(sum(m=='GET' for _,m,_ in t.calls),2)
        self.assertTrue(t.assert_template)
        self.assertEqual(t.schema['additionalProperties'],False)
        self.assertEqual(t.schema['properties']['dowody']['items']['enum'],[1,2])
        self.assertEqual(t.schema['properties']['relation']['enum'],['1','0'])

    def test_native_rejects_bad_response(self):
        for defect in ('wrong_identity','truncated','length','missing_grammar','lazy_grammar',
                       'over_budget','invalid_json','invalid_type','extra_field','wrong_claim','missing_citations'):
            with self.subTest(defect=defect):
                t=NativeTransport(defect)
                result=self.run_case(t)
                self.assertTrue(result.startswith('HOLD'),result[:160])
                self.assertIn('Verified consensus: []',result)
                self.assertNotIn(('Bielik','POST','/v1/chat/completions'),t.calls)

    def test_template_fail_closed_without_completion(self):
        for defect in ('altered_template','template_error'):
            with self.subTest(defect=defect):
                t=NativeTransport(defect)
                self.assertTrue(self.run_case(t).startswith('HOLD'))
                self.assertNotIn(('Bielik','POST','/completion'),t.calls)

    def test_no_candidate_no_calls(self):
        t=NativeTransport()
        self.assertTrue(self.run_case(t,bits()[:1]).startswith('BRAK POTWIERDZONEJ RELACJI'))
        self.assertEqual(t.calls,[])

    def test_incomplete_source_no_calls(self):
        t=NativeTransport()
        self.assertTrue(self.run_case(t,bits()+[dict(gap='Security',why='inaccessible')]).startswith('HOLD'))
        self.assertEqual(t.calls,[])

    def test_inventory_failure_no_posts(self):
        t=NativeTransport('inventory')
        self.assertTrue(self.run_case(t).startswith('HOLD'))
        self.assertEqual(len(t.calls),2)
        self.assertTrue(all(m=='GET' for _,m,_ in t.calls))

    def test_default_candidate_mode_keeps_chat_contract(self):
        t=NativeTransport()
        self.assertTrue(self.run_case(t,native=False).startswith('POTWIERDZONE RELACJE'))
        self.assertIn(('Bielik','POST','/v1/chat/completions'),t.calls)
        self.assertNotIn(('Bielik','POST','/completion'),t.calls)

    def test_requires_opt_in_boolean(self):
        for options in (dict(native_bielik=True), dict(candidate_only=True,native_bielik=1)):
            with self.subTest(options=options), self.assertRaises(ValueError):
                h.investigate(core,**options)

    def test_shared_adapter_deadline(self):
        t=NativeTransport()
        body=dict(model=h.MODELS['Bielik'],messages=[dict(role='user',content='synthetic')],
                  response_format=dict(type='json_schema',json_schema=dict(schema={},strict=True)),
                  max_tokens=50,temperature=0)
        with patch.object(h.time,'monotonic',side_effect=[0,0.2,2.0]):
            with self.assertRaises(TimeoutError):
                h.native_bielik_completion(t,1,body)
        self.assertNotIn(('Bielik','POST','/completion'),t.calls)

if __name__=='__main__':
    unittest.main()
