import unittest
from evidence_graph_fix import layered_graph

class LayeredGraphTests(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(log='System',record=i,id=7040,utc=t) for i,t in enumerate(['2026-01-01T10:00:01Z','2026-01-01T10:00:00Z','2026-01-01T11:00:00+01:00'],1)]
    def test_time_not_structure(self):
        g=layered_graph(self.rows,[],[])
        self.assertEqual(g['L1'],[[2,3],[1]])
        self.assertEqual(g['L2'],[])
        self.assertEqual(g['L3'],[])
        self.assertEqual(len(g['L0']),3)
    def test_oracle_mismatch(self):
        self.assertEqual(layered_graph(self.rows,[(2,1)],[])['L2'],[])
        self.assertFalse(layered_graph(self.rows,[(2,1)],[])['oracle_ok'])
    def test_gap(self):
        self.assertEqual(layered_graph(self.rows,[(2,1)],[(2,1)],['missing'])['L2'],[])
    def test_agreement(self):
        self.assertEqual(layered_graph(self.rows,[(2,1)],[(2,1)])['L2'],[(2,1)])
    def test_invalid_edges(self):
        for pair in [(2,3),(1,2),(0,1),(True,1),(2,4)]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                layered_graph(self.rows,[pair],[pair])
