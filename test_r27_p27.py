import json
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

P = runpy.run_path(str(Path(__file__).parent / "research/r27/evidence/R27.003-P27-runner.py"))
L = P["L"]


def simulated():
    return [dict(model=m, case=k, group=g, arm=a, expected=L.oracle(f),
                 observed=L.VALID if a=="last" else L.oracle(f), ms=1,
                 completion_status="COMPLETE", usage=dict(prompt_tokens=5, completion_tokens=1))
            for k,f in P["fixtures"]().items() for m in P["MODELS"]
            for g in P["GROUPS"] for a in P["ARMS"]]


class P27(unittest.TestCase):
    def test_order_and_control(self):
        cells = P["schedule"](P["validate"]())
        self.assertEqual(len(set(cells)), 400)
        for i in range(0,400,2):
            self.assertEqual(cells[i][:3], cells[i+1][:3])
            self.assertNotEqual(cells[i][3], cells[i+1][3])
        self.assertEqual(sum(r[3]=="last" for r in cells[::2]),100)

    def test_actual_payload(self):
        with patch.object(L,"request",side_effect=TimeoutError) as send:
            with self.assertRaises(TimeoutError):
                P["generate"](18772,"bielik","{}")
            body = send.call_args.args[2]
            self.assertEqual((body["seed"],body["temperature"],body["max_tokens"]),(2700942,0,1024))
            self.assertEqual(send.call_count,1)

    def test_primary_and_missing(self):
        rows = simulated()
        score = P["summarize"]
        self.assertEqual(score(rows)["H1"],"VERIFIED")
        for group, expected in zip(P["GROUPS"],("PARTIAL","FALSIFIED")):
            for r in rows:
                if r["group"]==group:
                    r["observed"]=L.VALID
            self.assertEqual(score(rows)["H1"],expected)
        self.assertEqual(score(rows[1:])["H1"],"UNKNOWN")
        with self.assertRaises(ValueError):
            score(rows+rows[:1])
        rows[0]["usage"]["prompt_tokens"]=9
        self.assertEqual(score(rows)["H1"],"UNKNOWN")

    def test_mismatch_prevents_matrix_and_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)/"trial"
            with patch.object(L,"request",side_effect=[{"data":[{"id":m}]} for m in P["MODELS"]]), \
                 patch.object(L,"token_count",side_effect=[50,51]), \
                 patch.object(L,"invoke",return_value=dict(observed=L.HOLD, completion_status="COMPLETE",
                     raw_response=json.dumps({"choices":[{"message":{"content":'{"decision":"HOLD"}'}}]}),
                     usage={},ms=1)) as invoke:
                with self.assertRaisesRegex(ValueError,"match"):
                    P["run"](folder)
                with self.assertRaises(FileExistsError):
                    P["run"](folder)
                self.assertEqual(invoke.call_count,2)
                self.assertEqual(json.loads((folder/"live.json").read_bytes())["status"],"UNKNOWN")
                self.assertEqual(json.loads((folder/"receipt.json").read_bytes())["rows"],0)
