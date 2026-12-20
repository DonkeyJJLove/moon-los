import unittest

from research.r27.history_check import verify
from research.r27.factorization_f1 import enumerate_all, revalidate
from reconstruction27 import SparseKernel


class Evidence(unittest.TestCase):
    def test_tied_unknown_endpoints(self):
        counts = {1:{}, 0:{}}
        queries = [(1,3,7,1),(2,3,7,1)]
        for width in (1,2):
            self.assertEqual(SparseKernel(counts,1).query(queries,width),
                             enumerate_all(counts,queries,width))
        self.assertTrue(revalidate(counts,0))

    def test_one_shared_error_not_three_independent_votes(self):
        y = [[1,5],[2,6]]
        z = [[1,6],[2,5]]
        seq = [None]*1402 + y
        rows = [[1402,m,z,y,3,0,True] for m in "FTD"]
        counts = verify(seq,rows)
        self.assertEqual(counts["shared_errors"],1)
        self.assertEqual(counts["type_only"],3)
        for bad in (rows+rows[:1], [[1402,"D",z,y,3,1,True]], [[1402,"D",z,z,3,0,True]]):
            with self.assertRaises(ValueError):
                verify(seq,bad)
