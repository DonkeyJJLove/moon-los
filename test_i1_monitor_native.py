"""I1.17: continuous monitor uses explicit native Bielik; failures never fall back."""
import json
import unittest
from unittest.mock import patch

import monitor3 as m
from scope3 import MODELS


class Endpoint:
    def __init__(self, defect=None):
        self.defect=defect
        self.calls=[]
        self.messages=None

    def connection(self, host, port, timeout):
        self.assert_host=host
        self.assert_timeout=timeout
        endpoint=self
        class Connection:
            def close(self): pass
            def request(self, method, path, body=None, headers=None):
                self.path=path
                self.body=json.loads(body) if body else None
                endpoint.calls.append((port,method,path,self.body))
            def getresponse(self):
                status,data=endpoint.response(port,self.path,self.body)
                class Response:
                    def read(self, size):return json.dumps(data).encode()
                r=Response();r.status=status
                return r
        return Connection()

    def response(self,port,path,body):
        name='Bielik' if port==m.MODELS['Bielik'] else 'GPT-OSS'
        identity=MODELS[name]
        if path=='/v1/models':
            data=[{'id':identity,'object':'model'}]
            if self.defect=='inventory':data=[{'id':'wrong'}]
            if self.defect=='ambiguous':data*=2
            return 200,{'data':data}
        if path=='/apply-template':
            self.messages=body['messages']
            return 200,{'prompt':'wrong' if self.defect=='template' else '\n'.join(x['content'] for x in self.messages)}
        if path=='/completion':
            if self.defect=='http':return 400,{'error':{'message':'grammar'}}
            packet=json.loads(self.messages[1]['content'])
            n=next((i for i,a,b in packet if a!=b),0)
            value=True if self.defect=='bad_row' else n
            return 200,dict(model='wrong' if self.defect=='identity' else identity,
                            stop=True,stop_type='eos',truncated=self.defect=='truncated',
                            tokens_predicted=5,content=json.dumps({'row':value}),
                            generation_settings=dict(grammar='root ::= object',grammar_lazy=self.defect=='lazy',n_predict=512))
        if path=='/v1/chat/completions':
            packet=json.loads(body['messages'][1]['content'])
            n=next((i for i,a,b in packet if a!=b),0)
            return 200,dict(model=identity,choices=[dict(finish_reason='stop',message=dict(content=json.dumps({'row':n})))])
        raise AssertionError(path)


class MonitorNative(unittest.TestCase):
    payload=dict(host=[[3,0,1],[2,0,0],[1,0,0],[4,1,1]],lab=[[1,7,7],[2,6,9],[3,12,12]])

    def run_case(self, defect=None, name='Bielik'):
        endpoint=Endpoint(defect)
        with patch.object(m.http.client,'HTTPConnection',side_effect=endpoint.connection):
            result=m.classify(m.MODELS[name],self.payload)
        self.assertTrue(all(c[0]==m.MODELS[name] for c in endpoint.calls))
        return endpoint,result

    def test_native_preserves_order_schema_seed_and_budget(self):
        endpoint,result=self.run_case()
        self.assertEqual((result['host'],result['lab']),(3,2))
        self.assertEqual(result['transport'],'native-strict-v1')
        self.assertEqual(result['protocol'],'ordered-v2')
        self.assertEqual([x[2] for x in endpoint.calls],['/v1/models','/apply-template','/completion','/apply-template','/completion'])
        for port,method,path,body in endpoint.calls:
            if path=='/completion':
                self.assertEqual(body['seed'],20261215)
                self.assertEqual(body['n_predict'],512)
                self.assertEqual(body['temperature'],0)
                self.assertFalse(body['cache_prompt'])
                self.assertFalse(body['json_schema']['additionalProperties'])
                self.assertEqual(body['json_schema']['properties']['row']['type'],'integer')
        self.assertEqual(endpoint.assert_host,'127.0.0.1')
        self.assertGreater(endpoint.assert_timeout,0)
        self.assertLessEqual(endpoint.assert_timeout,14)

    def test_wrong_inventory_is_hold_before_inference(self):
        for defect in ('inventory','ambiguous'):
            with self.subTest(defect=defect):
                endpoint,result=self.run_case(defect)
                self.assertIsNone(result['host']);self.assertIsNone(result['lab'])
                self.assertEqual(result['phase'],'binding')
                self.assertEqual([x[2] for x in endpoint.calls],['/v1/models'])

    def test_bad_template_prevents_completion(self):
        endpoint,result=self.run_case('template')
        self.assertIsNone(result['host']);self.assertIsNone(result['lab'])
        self.assertEqual(result['host_error'],'bad binding')
        self.assertEqual([x[2] for x in endpoint.calls],['/v1/models','/apply-template','/apply-template'])

    def test_native_fail_closed_no_chat_retry(self):
        for defect in ('http','identity','truncated','lazy','bad_row'):
            with self.subTest(defect=defect):
                endpoint,result=self.run_case(defect)
                self.assertIsNone(result['host']);self.assertIsNone(result['lab'])
                self.assertNotIn('/v1/chat/completions',[x[2] for x in endpoint.calls])
                self.assertEqual(len(endpoint.calls),5)
                if defect=='http':self.assertEqual(result['host_error'],'model status')

    def test_gpt_oss_original_chat_unchanged(self):
        endpoint,result=self.run_case(name='GPT-OSS')
        self.assertEqual((result['host'],result['lab']),(3,2))
        self.assertEqual([x[2] for x in endpoint.calls],['/v1/models','/v1/chat/completions','/v1/chat/completions'])
        self.assertNotIn('transport',result)


if __name__=='__main__':unittest.main()
