import unittest
from evidence_graph_fix import build,pages
class EvidenceGraph(unittest.TestCase):
    def test_lossless(self):
        rows=[dict(log='System',record=i,utc='2026-12-21T10:00:00Z',data=dict(JobId='x',text='a'*300)) for i in range(100)]
        g=build(rows+[rows[0],dict(gap='Security',why='denied')])
        self.assertEqual(len(g['records']),100)
        self.assertEqual(len(g['relations'][0]['records']),100)
        self.assertEqual([x['record'] for p in pages(g,1000) for x in p],rows)
        self.assertEqual(len(g['gaps']),1)
    def test_conflict(self):
        r=dict(log='System',record=1,utc='2026-12-21T10:00:00Z')
        with self.assertRaises(ValueError):build([r,dict(r,id=2)])
    def test_oversize(self):
        g=build([dict(log='System',record=1,utc='2026-12-21T10:00:00Z',data={'x':'a'*1000})])
        with self.assertRaises(ValueError):list(pages(g,100))
