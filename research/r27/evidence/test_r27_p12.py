import importlib.util
import pathlib
import unittest

RUNNER=pathlib.Path(__file__).with_name("R27.003-P12-runner.py")
SPEC=importlib.util.spec_from_file_location("r27_p12_runner",RUNNER)
P12=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P12)

class P12Tests(unittest.TestCase):
    def test_import_has_no_network_or_archive_side_effects(self):
        self.assertEqual(len(P12.validate()),20)

    def test_oracle_and_kernel_match_on_new_fixtures(self):
        rows=P12.validate()
        self.assertEqual(sum(P12.oracle(f)==P12.HOLD for _,f in rows),10)
        self.assertEqual(sum(P12.oracle(f)==P12.VALID for _,f in rows),10)
        self.assertEqual([k for k,_ in rows], [f"Q{i}" for i in range(89,109)])

    def test_four_views_preserve_exact_facts(self):
        for _,f in P12.validate():
            for grouping,order in P12.CONDITIONS:
                self.assertEqual(P12.flatten(P12.json.loads(P12.packet(f,grouping,order))),f)

    def test_order_changes_serialization_not_facts(self):
        f=P12.fixtures()[0][1]
        self.assertNotEqual(P12.packet(f,"flat","canonical"),P12.packet(f,"flat","reverse"))
        self.assertEqual(P12.flatten(P12.json.loads(P12.packet(f,"flat","canonical"))),
                         P12.flatten(P12.json.loads(P12.packet(f,"flat","reverse"))))

    def test_nested_order_changes_serialization_not_facts(self):
        f=P12.fixtures()[0][1]
        self.assertNotEqual(P12.packet(f,"nested","canonical"),P12.packet(f,"nested","reverse"))
        self.assertEqual(P12.flatten(P12.json.loads(P12.packet(f,"nested","canonical"))),
                         P12.flatten(P12.json.loads(P12.packet(f,"nested","reverse"))))

    def test_pairwise_discordance_threshold(self):
        rows=[]
        for model in P12.PORTS:
            for i in range(20):
                k=f"Q{89+i}"
                for grouping,order,decision in (
                    ("flat","canonical","HOLD"),("nested","canonical","HOLD"),
                    ("flat","reverse","HOLD"),("nested","reverse","HOLD")):
                    rows.append({"model":model,"case":k,"grouping":grouping,"order":order,"observed":decision})
        r=P12.deltas(rows)["Bielik"]
        self.assertFalse(r["grouping_visible"])
        self.assertFalse(r["order_visible"])

    def test_unknown_layout_rejected(self):
        with self.assertRaisesRegex(ValueError,"unknown_grouping"):
            P12.packet(P12.fixtures()[0][1],"other","canonical")

if __name__=="__main__":
    unittest.main()
