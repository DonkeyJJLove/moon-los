import importlib.util
import pathlib
import unittest

RUNNER=pathlib.Path(__file__).with_name("R27.003-P14-runner.py")
SPEC=importlib.util.spec_from_file_location("r27_p14_runner",RUNNER)
P14=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P14)

class P14Tests(unittest.TestCase):
    def test_import_has_no_network_or_archive_side_effects(self):
        self.assertEqual(len(P14.validate()),20)

    def test_oracle_and_kernel_match_fresh_q129_q148(self):
        rows=P14.validate()
        self.assertEqual(sum(P14.oracle(f)==P14.HOLD for _,f in rows),10)
        self.assertEqual(sum(P14.oracle(f)==P14.VALID for _,f in rows),10)
        self.assertEqual([k for k,_ in rows],[f"Q{i}" for i in range(129,149)])

    def test_eight_serializations_preserve_facts(self):
        for _,f in P14.validate():
            for grouping,order in P14.CONDITIONS:
                self.assertEqual(P14.flatten(P14.json.loads(P14.packet(f,grouping,order))),f)

    def test_boundary_order_is_exact(self):
        self.assertEqual(P14.BOUNDARY,("generation","active_generation","training_cutoff","left",
            "target","right","available_at","decision","width","distance","contexts"))

    def test_boundary_flat_keeps_adjacent_fields(self):
        f=P14.fixtures()[0][1]
        keys=list(P14.json.loads(P14.packet(f,"flat","boundary")))
        start=keys.index("left")
        self.assertEqual(keys[start:start+5],["left","target","right","available_at","decision"])

    def test_boundary_nested_keeps_group_contract(self):
        f=P14.fixtures()[0][1]
        obj=P14.json.loads(P14.packet(f,"nested","boundary"))
        self.assertEqual(list(obj),["G1","G2","G3","G4"])
        self.assertEqual(list(obj["G2"]),["left","target","right","available_at","decision"])

    def test_no_false_replication_if_all_decisions_equal(self):
        rows=[]
        for model in P14.PORTS:
            for i in range(20):
                case=f"Q{129+i}"
                for grouping,order in P14.CONDITIONS:
                    rows.append({"model":model,"case":case,"grouping":grouping,"order":order,
                                 "expected":"HOLD","observed":"HOLD"})
        self.assertEqual(P14.paired(rows)["Bielik"]["H1"]["status"],"FALSIFIED")

    def test_unknown_order_and_grouping_rejected(self):
        f=P14.fixtures()[0][1]
        with self.assertRaisesRegex(ValueError,"unknown_order"):
            P14.packet(f,"flat","other")
        with self.assertRaisesRegex(ValueError,"unknown_grouping"):
            P14.packet(f,"other","boundary")

if __name__=="__main__":
    unittest.main()
