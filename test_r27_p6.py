"""Safety and deterministic checks for the R27.003-P6 runner."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

RUNNER = Path(__file__).parent / "research" / "r27" / "evidence" / "R27.003-P6-runner.py"
SPEC = importlib.util.spec_from_file_location("r27_p6_runner", RUNNER)
P6 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P6)


class P6Runner(unittest.TestCase):
    def test_import_has_no_network_or_inference(self):
        self.assertEqual(len(P6.fixtures()), 6)
        self.assertTrue(callable(P6.live_run))

    def test_preregistered_oracle_labels(self):
        cases = P6.validate_fixtures()
        self.assertEqual(
            [P6.oracle(facts) for _, facts in cases],
            [P6.HOLD, P6.VALID, P6.HOLD, P6.VALID, P6.HOLD, P6.VALID],
        )

    def test_all_layouts_preserve_exact_facts_and_hide_labels(self):
        for case, facts in P6.fixtures():
            for layout in P6.LAYOUTS:
                packet = P6.render(facts, layout)
                self.assertEqual(P6.flatten(json.loads(packet)), facts)
                self.assertNotIn(case, packet)
                self.assertNotIn(P6.oracle(facts), packet)

    def test_transport_failure_is_saved_and_stops_before_second_model(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "transport.json"
            with patch.object(P6, "model_id", side_effect=P6.TransportFailure("offline", "offline")) as mocked:
                result = P6.transport_check(output)
            self.assertEqual(mocked.call_count, 1)
            self.assertEqual(result["status"], "UNKNOWN")
            self.assertEqual(len(result["rows"]), 1)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["status"], "UNKNOWN")

    def test_live_requires_verified_transport_before_network(self):
        with tempfile.TemporaryDirectory() as folder:
            transport = Path(folder) / "transport.json"
            output = Path(folder) / "live.json"
            transport.write_text(json.dumps({"iteration": "R27.003-P6", "mode": "transport-check",
                                             "status": "UNKNOWN", "rows": []}), encoding="utf-8")
            with patch.object(P6, "request") as mocked:
                with self.assertRaises(ValueError):
                    P6.live_run(transport, output)
            mocked.assert_not_called()


if __name__ == "__main__":
    unittest.main()
