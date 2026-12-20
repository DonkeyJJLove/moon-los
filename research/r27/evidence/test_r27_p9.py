import importlib.util
import pathlib
import unittest
from unittest.mock import patch

RUNNER=pathlib.Path(__file__).with_name("R27.003-P9-runner.py")
SPEC=importlib.util.spec_from_file_location("r27_p9_runner",RUNNER)
P9=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P9)

class P9Tests(unittest.TestCase):
    def test_import_has_no_network_or_archive_side_effects(self):
        self.assertEqual(len(P9.validate()),8)

    def test_preregistered_oracles_match_kernel(self):
        rows=P9.validate()
        self.assertEqual([P9.oracle(f) for _,f in rows],
            [P9.HOLD,P9.VALID,P9.HOLD,P9.VALID,P9.VALID,P9.HOLD,P9.HOLD,P9.VALID])

    def test_flat_and_nested_encode_identical_facts(self):
        for _,f in P9.validate():
            flat=P9.json.loads(P9.packet(f,"flat"))
            nested=P9.json.loads(P9.packet(f,"nested"))
            decoded={k:v for group in nested.values() for k,v in group.items()}
            self.assertEqual(flat,f)
            self.assertEqual(decoded,f)

    def test_length_is_incomplete_not_a_decision(self):
        envelope={"model":"m","choices":[{"finish_reason":"length","message":{"content":""}}]}
        with patch.object(P9,"request",return_value=envelope):
            r=P9.invoke(18772,"m","{}")
        self.assertEqual(r["completion_status"],"INCOMPLETE")
        self.assertIsNone(r["observed"])

    def test_missing_transport_stops_before_live_calls(self):
        with self.assertRaises(FileNotFoundError):
            P9.live_run("missing-transport.json","unused.json")

    def test_endpoint_scope_is_loopback_allowlisted(self):
        with self.assertRaisesRegex(ValueError,"endpoint_out_of_scope"):
            P9.request(80,"/v1/models")

if __name__=="__main__":
    unittest.main()
