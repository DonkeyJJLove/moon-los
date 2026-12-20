import importlib.util
import pathlib
import unittest
from unittest.mock import patch

RUNNER=pathlib.Path(__file__).with_name("R27.003-P11-runner.py")
SPEC=importlib.util.spec_from_file_location("r27_p11_runner",RUNNER)
P11=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P11)

class P11Tests(unittest.TestCase):
    def test_import_has_no_network_or_archive_side_effects(self):
        self.assertEqual(len(P11.validate()),20)

    def test_preregistered_oracles_match_kernel(self):
        rows=P11.validate()
        self.assertEqual(sum(P11.oracle(f)==P11.HOLD for _,f in rows),10)
        self.assertEqual(sum(P11.oracle(f)==P11.VALID for _,f in rows),10)

    def test_both_views_preserve_facts(self):
        for _,f in P11.validate():
            self.assertEqual(P11.flatten(P11.json.loads(P11.packet(f,"flat"))),f)
            self.assertEqual(P11.flatten(P11.json.loads(P11.packet(f,"nested"))),f)

    def test_token_count_uses_endpoint_and_checks_schema(self):
        with patch.object(P11,"request",return_value={"tokens":[2,7,9]}) as request:
            self.assertEqual(P11.token_count(18772,"{}"),3)
        request.assert_called_once_with(18772,"/tokenize",{"content":"{}"})
        with patch.object(P11,"request",return_value={"tokens":["bad"]}):
            with self.assertRaisesRegex(P11.ProtocolFailure,"tokenizer_schema"):
                P11.token_count(18772,"{}")

    def test_length_is_incomplete_not_a_decision(self):
        envelope={"model":"m","choices":[{"finish_reason":"length","message":{"content":""}}]}
        with patch.object(P11,"request",return_value=envelope):
            r=P11.invoke(18772,"m","{}")
        self.assertEqual(r["completion_status"],"INCOMPLETE")
        self.assertIsNone(r["observed"])

    def test_missing_transport_stops_before_live_calls(self):
        with self.assertRaises(FileNotFoundError):
            P11.live_run("missing-transport.json","unused.json")

    def test_endpoint_scope_is_loopback_allowlisted(self):
        with self.assertRaisesRegex(ValueError,"endpoint_out_of_scope"):
            P11.request(80,"/v1/models")

if __name__=="__main__":
    unittest.main()
