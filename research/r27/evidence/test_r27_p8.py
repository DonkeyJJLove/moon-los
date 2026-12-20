import importlib.util
import pathlib
import unittest
from unittest.mock import patch

RUNNER = pathlib.Path(__file__).with_name("R27.003-P8-runner.py")
SPEC = importlib.util.spec_from_file_location("r27_p8_runner", RUNNER)
P8 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P8)


class P8Tests(unittest.TestCase):
    def test_import_has_no_network_or_archive_side_effects(self):
        self.assertEqual(len(P8.validate_fixtures()), 6)

    def test_fixture_oracle_and_neutral_layout(self):
        rows = P8.validate_fixtures()
        self.assertEqual([P8.oracle(f) for _, f in rows],
                         [P8.HOLD, P8.VALID, P8.HOLD, P8.VALID, P8.VALID, P8.HOLD])
        self.assertEqual(P8.flatten(__import__("json").loads(P8.neutral_packet(rows[0][1]))), rows[0][1])

    def test_length_is_incomplete_not_protocol_failure(self):
        envelope = {"model":"m", "choices":[{"finish_reason":"length",
                    "message":{"content":""}}], "usage":{"completion_tokens":512}}
        with patch.object(P8, "request", return_value=envelope):
            result = P8.invoke(18772, "m", "{}")
        self.assertEqual(result["completion_status"], "INCOMPLETE")
        self.assertIsNone(result["observed"])

    def test_transport_gate_stops_before_live_calls(self):
        with self.assertRaisesRegex(ValueError, "transport_preflight_not_verified"):
            P8.live_run("missing-transport.json", "unused.json")

    def test_endpoint_scope_is_loopback_allowlisted(self):
        with self.assertRaisesRegex(ValueError, "endpoint_out_of_scope"):
            P8.request(80, "/v1/models")


if __name__ == "__main__":
    unittest.main()
