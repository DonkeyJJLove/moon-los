"""I1.10: prohibit counting the same relation or incomplete empty read twice."""
import unittest
from research.r27 import i1_replication_probe as r
from research.r27 import i1_operator_probe as op


def case(counts, edges, state=None):
    return {n: dict(actual_records=c,reference_records=c,production_edges=edges,
                    reference_edges=edges,complete=True,edge_comparison="MATCH",
                    state=state or ("RELATION_CANDIDATE" if edges else "NO_EVENTS"))
            for n,c in zip(op.HORIZONS,counts)}


class ReplicationProbe(unittest.TestCase):
    def test_exact_prior_counts(self):
        a=case(r.PRIOR_COUNTS,1)
        self.assertTrue(r.qualified_prior(a,{(1,2)}))
        self.assertFalse(r.qualified_prior(case((8,11,14),1),{(1,2)}))
        self.assertFalse(r.qualified_prior(a,{(1,2),(3,4)}))
        a[300]["complete"]=False
        self.assertFalse(r.qualified_prior(a,{(1,2)}))

    def test_endpoint_disjoint_not_just_changed_indices(self):
        old={(("BITS",1),("BITS",2))}
        self.assertFalse(r.distinct_endpoints(old,{(("BITS",1),("BITS",3))}))
        self.assertFalse(r.distinct_endpoints(old,old))
        self.assertTrue(r.distinct_endpoints(old,{(("BITS",3),("BITS",4))}))
        self.assertFalse(r.distinct_endpoints(old,set()))

    def test_record_keys_follow_first_appearance(self):
        a={"log":"BITS","record":3}
        b={"log":"BITS","record":4}
        windows={60:[b],300:[a,b],900:[a,b,{"gap":"Security","why":"empty"}]}
        self.assertEqual(r.record_edge_keys(windows,{(2,1)}),{(("BITS",3),("BITS",4))})
        with self.assertRaises(ValueError):
            r.record_edge_keys(windows,{(3,1)})

    def test_empty_needs_all_independent_complete_scopes(self):
        a=case((0,0,0),0)
        self.assertTrue(r.qualified_empty(a))
        for flag,value in (("complete",False),("actual_records",1),("reference_records",1),
                           ("edge_comparison","MISMATCH"),("state","HOLD")):
            with self.subTest(flag=flag):
                b=case((0,0,0),0);b[900][flag]=value
                self.assertFalse(r.qualified_empty(b))
        del a[900]
        self.assertFalse(r.qualified_empty(a))

    def test_preselection_budget(self):
        self.assertLessEqual(r.SEARCH_LIMIT,8)
        self.assertEqual(len(r.EMPTY_OFFSETS_HOURS),8)
        self.assertLessEqual(r.MAX_HTTP,32)
        self.assertLessEqual(r.MAX_POST,16)

if __name__=="__main__":
    unittest.main()
