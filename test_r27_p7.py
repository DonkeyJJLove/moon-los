"""Deterministic and fail-stop checks for the R27.003-P7 runner."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

RUNNER = Path(__file__).parent / "research" / "r27" / "evidence" / "R27.003-P7-runner.py"
SPEC = importlib.util.spec_from_file_location("r27_p7_runner", RUNNER)
P7 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P7)


class P7Runner(unittest.TestCase):
    def test_import_has_no_network_or_inference(self):
        self.assertEqual(len(P7.fixtures()), 6)
        self.assertEqual(P7.BUDGETS, (256, 512))

    def test_oracle_and_neutral_layout(self):
        rows = P7.validate_fixtures()
        self.assertEqual(
            [P7.oracle(facts) for _, facts in rows],
            [P7.HOLD, P7.VALID, P7.HOLD, P7.VALID, P7.HOLD, P7.VALID],
        )
        for case, facts in rows:
            packet = P7.neutral_packet(facts)
            self.assertEqual(P7.flatten(json.loads(packet)), facts)
            self.assertNotIn(case, packet)
            self.assertNotIn(P7.oracle(facts), packet)

    def test_finish_length_is_measured_incomplete_not_schema_failure(self):
        envelope = {
            "model": "m",
            "choices": [{"finish_reason": "length",
                         "message": {"content": "", "reasoning_content": "private"}}],
            "usage": {"prompt_tokens": 226, "completion_tokens": 256},
        }
        with patch.object(P7, "request", return_value=envelope):
            result = P7.invoke(18772, "m", "{}", 256)
        self.assertEqual(result["completion_status"], "INCOMPLETE")
        self.assertIsNone(result["observed"])
        self.assertEqual(result["finish_reason"], "length")

    def test_transport_failure_is_saved_and_stops(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "transport.json"
            with patch.object(P7, "get_model_id",
                              side_effect=P7.ProtocolFailure("offline", "offline")) as mocked:
                result = P7.transport_check(output)
            self.assertEqual(mocked.call_count, 1)
            self.assertEqual(result["status"], "UNKNOWN")
            self.assertEqual(len(result["rows"]), 1)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["status"], "UNKNOWN")

    def test_live_requires_verified_transport_before_network(self):
        with tempfile.TemporaryDirectory() as folder:
            transport = Path(folder) / "transport.json"
            output = Path(folder) / "live.json"
            transport.write_text(json.dumps({"iteration": "R27.003-P7",
                                             "mode": "transport-check",
                                             "status": "UNKNOWN", "rows": []}), encoding="utf-8")
            with patch.object(P7, "request") as mocked:
                with self.assertRaises(ValueError):
                    P7.live_run(transport, output)
            mocked.assert_not_called()


if __name__ == "__main__":
    unittest.main()
