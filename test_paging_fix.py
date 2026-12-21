import unittest
import hypotheses_v2 as h
class PagingIntegration(unittest.TestCase):
    def test_both_models_receive_all(self):
        rows=[dict(log='System',record=i,utc='2026-12-21T10:00:00Z',id=1,provider='test',data={'x':'a'*300}) for i in range(100)]
        seen={n:set() for n in h.MODELS}
        def ask(n,p,prev,t):
            seen[n].update(p['E'])
            return dict(claim="no_relation",start_E=0,skutek_E=0,wniosek='test',alternatywa='test',falsyfikacja='test',dowody=list(p['E']))
        h.investigate(dict(utc='2026-12-21T10:00:00Z',rules=[],sources=[]),lambda *a:rows,ask)
        for v in seen.values():self.assertEqual(v,set(range(1,101)))
