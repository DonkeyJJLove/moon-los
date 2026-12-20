import importlib.util
import pathlib
import unittest

RUNNER=pathlib.Path(__file__).with_name("R27.003-P15-runner.py")
SPEC=importlib.util.spec_from_file_location("r27_p15_runner",RUNNER)
P15=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P15)

class P15Tests(unittest.TestCase):
    def test_import_has_no_network_or_archive_side_effects(self):
        self.assertEqual(len(P15.validate()),20)

    def test_oracle_and_kernel_match_fresh_q149_q168(self):
        rows=P15.validate()
        self.assertEqual(sum(P15.oracle(f)==P15.HOLD for _,f in rows),10)
        self.assertEqual(sum(P15.oracle(f)==P15.VALID for _,f in rows),10)
        self.assertEqual([k for k,_ in rows],[f"Q{i}" for i in range(149,169)])

    def test_four_serializations_preserve_facts(self):
        for _,f in P15.validate():
            for grouping,view in P15.CONDITIONS:
                self.assertEqual(P15.P14.flatten(P15.json.loads(P15.packet(f,grouping,view))),f)

    def test_middle_and_boundary_are_the_registered_views(self):
        f=P15.fixtures()[0][1]
        self.assertEqual(P15.packet(f,"flat","middle"),P15.P14.packet(f,"flat","middle"))
        self.assertEqual(P15.packet(f,"nested","boundary"),P15.P14.packet(f,"nested","boundary"))

    def test_ber_is_balanced_class_error(self):
        rows=[]
        for case,f in P15.fixtures():
            rows.append({"model":"Bielik","case":case,"grouping":"flat","view":"middle",
                         "expected":P15.oracle(f),"observed":"HOLD","status":"VERIFIED",
                         "completion_status":"COMPLETE"})
        c=P15.counts(rows,"Bielik","flat","middle")
        self.assertEqual(c["false_accept_invalid"],0)
        self.assertEqual(c["false_hold_valid"],10)
        self.assertEqual(c["BER"],0.5)

    def test_incomplete_primary_cell_cannot_verify_hypothesis(self):
        rows=[]
        for model in P15.PORTS:
            for case,f in P15.fixtures():
                for grouping,view in P15.CONDITIONS:
                    rows.append({"model":model,"case":case,"grouping":grouping,"view":view,
                        "expected":P15.oracle(f),"observed":"HOLD","status":"VERIFIED",
                        "completion_status":"COMPLETE"})
        rows[0]["completion_status"]="INCOMPLETE"
        h=P15.paired(rows)["Bielik"]["H1"]
        self.assertFalse(h["all_primary_cells_complete"])
        self.assertEqual(h["status"],"PARTIAL")

    def test_unknown_view_and_grouping_rejected(self):
        f=P15.fixtures()[0][1]
        with self.assertRaisesRegex(ValueError,"unknown_order"):
            P15.packet(f,"flat","other")
        with self.assertRaisesRegex(ValueError,"unknown_grouping"):
            P15.packet(f,"other","middle")

    def test_all_equal_decisions_falsify_crossover(self):
        rows=[]
        for model in P15.PORTS:
            for case,f in P15.fixtures():
                for grouping,view in P15.CONDITIONS:
                    rows.append({"model":model,"case":case,"grouping":grouping,"view":view,
                        "expected":P15.oracle(f),"observed":"HOLD","status":"VERIFIED",
                        "completion_status":"COMPLETE"})
        self.assertEqual(P15.paired(rows)["Bielik"]["H1"]["status"],"FALSIFIED")

if __name__=="__main__":
    unittest.main()
