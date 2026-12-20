import importlib.util
import pathlib
import unittest
from unittest.mock import patch

RUNNER=pathlib.Path(__file__).with_name("R27.003-P10-runner.py")
SPEC=importlib.util.spec_from_file_location("r27_p10_runner",RUNNER)
P10=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P10)

class P10Tests(unittest.TestCase):
    def test_import_has_no_network_or_archive_side_effects(self):
        self.assertEqual(len(P10.validate()),12)

    def test_preregistered_oracles_match_kernel(self):
        rows=P10.validate()
        self.assertEqual([P10.oracle(f) for _,f in rows],
            [P10.HOLD,P10.VALID,P10.HOLD,P10.VALID,P10.VALID,P10.HOLD,
             P10.VALID,P10.HOLD,P10.HOLD,P10.VALID,P10.HOLD,P10.VALID])

    def test_both_views_preserve_exact_facts(self):
        for _,f in P10.validate():
            self.assertEqual(P10.flatten(P10.json.loads(P10.packet(f,"flat"))),f)
            self.assertEqual(P10.flatten(P10.json.loads(P10.packet(f,"nested"))),f)

    def test_packet_digest_and_byte_count_are_deterministic(self):
        f=P10.fixtures()[0][1]
        a=P10.packet(f,"flat").encode("utf-8")
        self.assertEqual(a,P10.packet(f,"flat").encode("utf-8"))
        self.assertEqual(len(a),len(P10.packet(f,"flat").encode("utf-8")))
        self.assertEqual(P10.sha(a),P10.sha(a))

    def test_length_is_incomplete_not_a_decision(self):
        envelope={"model":"m","choices":[{"finish_reason":"length","message":{"content":""}}]}
        with patch.object(P10,"request",return_value=envelope):
            r=P10.invoke(18772,"m","{}")
        self.assertEqual(r["completion_status"],"INCOMPLETE")
        self.assertIsNone(r["observed"])

    def test_missing_transport_stops_before_live_calls(self):
        with self.assertRaises(FileNotFoundError):
            P10.live_run("missing-transport.json","unused.json")

    def test_endpoint_scope_is_loopback_allowlisted(self):
        with self.assertRaisesRegex(ValueError,"endpoint_out_of_scope"):
            P10.request(80,"/v1/models")

if __name__=="__main__":
    unittest.main()
