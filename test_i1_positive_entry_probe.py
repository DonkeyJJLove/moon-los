"""I1.12 preselection and inference authorization falsification."""
import unittest
from datetime import datetime, timezone, timedelta
from research.r27 import i1_positive_entry_probe as p


class PositiveEntry(unittest.TestCase):
    def setUp(self):
        self.base=datetime(2026,1,1,tzinfo=timezone.utc)

    def alert(self,n,seconds):
        return dict(number=n,time=(self.base+timedelta(seconds=seconds)).isoformat())

    def test_rank_before_inference(self):
        rows=[self.alert(1,10),self.alert(2,20),self.alert(3,990),self.alert(4,1100)]
        result=p.rank_alerts(rows+[rows[1]], [self.base,self.base+timedelta(seconds=985)])
        self.assertEqual([n for n,_ in result],[3,1,2,4])

    def test_conflicting_window_rejected(self):
        with self.assertRaises(ValueError):
            p.rank_alerts([self.alert(1,0),self.alert(1,1)],[self.base])

    def test_fallback_is_bounded_and_newest(self):
        result=p.rank_alerts([self.alert(i,i) for i in range(50)],[])
        self.assertEqual(len(result),p.MAX_CANDIDATES)
        self.assertEqual(result[0][0],49)

    def test_horizon_gate_rejects_partial_and_order(self):
        checks={n:dict(complete=True,edge_comparison='MATCH',state='RELATION_CANDIDATE') for n in p.HORIZONS}
        self.assertTrue(p.http_gate(dict.fromkeys(p.HORIZONS),checks))
        self.assertFalse(p.http_gate({60:None,300:None},checks))
        self.assertFalse(p.http_gate(dict.fromkeys(reversed(p.HORIZONS)),checks))
        for key,value in [('complete',False),('edge_comparison','MISMATCH'),('state','HOLD')]:
            bad={n:dict(c) for n,c in checks.items()}
            bad[900][key]=value
            self.assertFalse(p.http_gate(dict.fromkeys(p.HORIZONS),bad))

    def test_900_boundary_is_excluded(self):
        rows=[self.alert(1,900),self.alert(2,-1),self.alert(3,899)]
        self.assertEqual([n for n,_ in p.rank_alerts(rows,[self.base])],[3,2,1])


if __name__=='__main__':
    unittest.main()
