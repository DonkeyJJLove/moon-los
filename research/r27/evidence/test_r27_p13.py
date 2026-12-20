import importlib.util
import pathlib
import unittest

RUNNER=pathlib.Path(__file__).with_name("R27.003-P13-runner.py")
SPEC=importlib.util.spec_from_file_location("r27_p13_runner",RUNNER)
P13=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P13)

class P13Tests(unittest.TestCase):
    def test_import_has_no_network_or_archive_side_effects(self):
        self.assertEqual(len(P13.validate()),20)

    def test_oracle_and_kernel_match_fresh_q109_q128(self):
        rows=P13.validate()
        self.assertEqual(sum(P13.oracle(f)==P13.HOLD for _,f in rows),10)
        self.assertEqual(sum(P13.oracle(f)==P13.VALID for _,f in rows),10)
        self.assertEqual([k for k,_ in rows],[f"Q{i}" for i in range(109,129)])

    def test_six_serializations_preserve_facts(self):
        for _,f in P13.validate():
            for grouping,order in P13.CONDITIONS:
                self.assertEqual(P13.flatten(P13.json.loads(P13.packet(f,grouping,order))),f)

    def test_three_orders_are_distinct_for_flat(self):
        f=P13.fixtures()[0][1]
        serials={P13.packet(f,"flat",o) for o in P13.ORDERS}
        self.assertEqual(len(serials),3)

    def test_three_orders_are_distinct_for_nested(self):
        f=P13.fixtures()[0][1]
        serials={P13.packet(f,"nested",o) for o in P13.ORDERS}
        self.assertEqual(len(serials),3)

    def test_middle_permutation_has_exact_field_set(self):
        self.assertEqual(set(P13.MIDDLE),set(P13.fixtures()[0][1]))
        self.assertEqual(len(P13.MIDDLE),len(set(P13.MIDDLE)))

    def test_no_interaction_replication_when_all_decisions_equal(self):
        rows=[]
        for model in P13.PORTS:
            for i in range(20):
                case=f"Q{109+i}"
                for grouping,order in P13.CONDITIONS:
                    rows.append({"model":model,"case":case,"grouping":grouping,"order":order,"observed":"HOLD"})
        self.assertEqual(P13.paired(rows)["Bielik"]["H1"]["status"],"FALSIFIED")

    def test_unknown_order_and_grouping_rejected(self):
        f=P13.fixtures()[0][1]
        with self.assertRaisesRegex(ValueError,"unknown_order"):
            P13.packet(f,"flat","other")
        with self.assertRaisesRegex(ValueError,"unknown_grouping"):
            P13.packet(f,"other","canonical")

if __name__=="__main__":
    unittest.main()
