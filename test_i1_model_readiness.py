"""I1.07: dual-model readiness, scoped to the opt-in candidate mode."""
import json
import unittest
from unittest.mock import patch

import hypotheses_v2 as h
from test_condition_change_fix import bits, core
from test_i1_candidate_only import covered


def two_pairs():
    original = bits()
    another = [dict(x, record=x['record']+2,
                    utc=x['utc'].replace('09:00:0','09:00:1'),
                    data={'jobId':'another'}) for x in original]
    return original + another


class Transport:
    def __init__(self, problem=None):
        self.problem = problem
        self.calls = []
    def __call__(self, port, method, path, timeout, body=None):
        name = next(n for n, p in h.PORTS.items() if p == port)
        self.calls.append((name, method))
        if method == 'GET':
            if name == 'Bielik':
                if self.problem == 'refused':
                    raise ConnectionRefusedError('synthetic')
                if self.problem == 'timeout':
                    raise TimeoutError('synthetic')
                if self.problem == 'malformed':
                    return {'data': [None]}
                if self.problem == 'duplicate':
                    return {'data': [{'id': h.MODELS[name]}]*2}
                if self.problem == 'wrong':
                    return {'data': [{'id': 'wrong'}]}
            return {'data': [{'id': h.MODELS[name]}]}
        packet = json.loads(body['messages'][1]['content'])['dane']
        pair = packet['relation_options']['1']
        data = dict(relation='1', claim='job_completion', dowody=pair,
                    wniosek='test', alternatywa='test', falsyfikacja='test')
        return dict(model='wrong' if self.problem=='response_identity' and name=='Bielik' else h.MODELS[name],
                    choices=[dict(finish_reason='stop',message={'content': json.dumps(data)})])


class ModelReadiness(unittest.TestCase):
    def run_case(self, transport, fetch=lambda *_: bits(), *, explicit_coverage=True):
        with patch.object(h, 'request', transport):
            return h.investigate(core, fetch=(lambda *a: covered(fetch(*a))) if explicit_coverage else fetch, candidate_only=True)
    def test_refused_model_blocks_all_inference(self):
        t = Transport('refused')
        result = self.run_case(t)
        self.assertTrue(result.startswith('HOLD'))
        self.assertCountEqual(t.calls, [('Bielik','GET'),('GPT-OSS','GET')])
        self.assertIn('connection_refused', result)
        self.assertIn('Relacje strukturalne: [(1, 2)]',result)
    def test_late_source_loss_blocks_even_inventory(self):
        t = Transport()
        def fetch(_utc, seconds):
            return bits() if seconds != 900 else bits()+[{'gap':'Security','why':'inaccessible'}]
        self.assertTrue(self.run_case(t,fetch).startswith('HOLD'))
        self.assertEqual(t.calls, [])
    def test_healthy_inventory_once_across_distinct_pairs(self):
        t = Transport()
        result = self.run_case(t,lambda *_:two_pairs())
        self.assertTrue(result.startswith('POTWIERDZONE RELACJE'),result[:140])
        self.assertEqual(sum(m=='GET' for _,m in t.calls),2)
        self.assertEqual(sum(m=='POST' for _,m in t.calls),4)
        self.assertIn('Verified consensus: [(1, 2), (3, 4)]',result)
    def test_missing_identity_ambiguous_malformed_timeout(self):
        for problem,category in [('wrong','identity_mismatch'),('duplicate','identity_mismatch'),
                                 ('malformed','invalid_inventory'),('timeout','timeout')]:
            with self.subTest(problem=problem):
                t=Transport(problem)
                result=self.run_case(t)
                self.assertTrue(result.startswith('HOLD'))
                self.assertIn(category,result)
                self.assertTrue(all(m=='GET' for _,m in t.calls))
    def test_no_candidate_no_inventory(self):
        t=Transport()
        result=self.run_case(t,lambda *_:bits()[:1])
        self.assertTrue(result.startswith('BRAK POTWIERDZONEJ RELACJI'))
        self.assertEqual(t.calls,[])
    def test_silently_omitted_mandatory_source_holds_without_get(self):
        t=Transport()
        result=self.run_case(t,explicit_coverage=False)
        self.assertTrue(result.startswith('HOLD'))
        self.assertIn('missing source coverage Security',result)
        self.assertEqual(t.calls,[])
    def test_conflicting_source_status_holds_without_get(self):
        t=Transport()
        result=self.run_case(t,lambda *_:bits()+[{'gap':'Microsoft-Windows-Bits-Client/Operational','why':'empty'}])
        self.assertTrue(result.startswith('HOLD'))
        self.assertIn('conflicting source coverage',result)
        self.assertEqual(t.calls,[])
    def test_response_identity_still_checked(self):
        t=Transport('response_identity')
        result=self.run_case(t)
        self.assertTrue(result.startswith('HOLD'))
        self.assertIn('Verified consensus: []',result)
