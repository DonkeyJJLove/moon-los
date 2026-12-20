import unittest
import json
from pathlib import Path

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

    def test_published_p27_decisions_and_costs(self):
        path = Path(__file__).parent / "research/r27/evidence/R27.003-P27.json"
        doc = json.loads(path.read_bytes())
        self.assertEqual(doc["complete"],2*doc["matched_pairs"])
        self.assertEqual(doc["receipt"]["rows"],400)
        for token in ("prompt_tokens","completion_tokens"):
            self.assertEqual(sum(pair[arm][token] for pair in doc["metrics"].values()
                                 for arm in ("last","first")),doc["totals"][token])
        for pair in doc["metrics"].values():
            self.assertEqual(pair["last"]["prompt_tokens"],pair["first"]["prompt_tokens"])
            for arm,bits in pair["bits"].items():
                self.assertRegex(bits,r"^[01]{50}$")
                fa,fh = bits[::2].count("1"),bits[1::2].count("0")
                cell = pair[arm]
                self.assertEqual((cell["FA"],cell["FH"],cell["exact"],cell["BER"]),
                                 (fa,fh,50-fa-fh,(fa+fh)/50))
            self.assertEqual(pair["changes"],sum(a!=b for a,b in
                             zip(pair["bits"]["first"],pair["bits"]["last"])))

    def test_historical_totals_do_not_triple_count(self):
        path = Path(__file__).parent / "research/r27/evidence/R27-E01-20261221.json"
        data = json.loads(path.read_bytes())["R27004_007"]
        panels = list(data["replay"]["panels"].values())
        self.assertEqual(sum(p["Dsel"] for p in panels),data["shared_accepted"])
        self.assertEqual(sum(p["shared_errors"] for p in panels),data["shared_wrong"])
        self.assertEqual(sum(p[m+"_types"]-p[m+"_ok"] for p in panels for m in "PFTD"),
                         data["correct_types_wrong_trajectory"])
