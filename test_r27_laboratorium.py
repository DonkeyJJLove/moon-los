import json
import tomllib
from pathlib import Path
import unittest
from unittest.mock import patch, Mock
from dataclasses import replace
from research.r27 import laboratorium as lab
from reconstruction27 import GuardedKernel, EdgeContext, Frame

class Laboratorium(unittest.TestCase):
    def test_http_transport_closes_connection(self):
        conn=Mock(spec=lab.http.client.HTTPConnection)
        conn.getresponse.return_value.status=200
        conn.getresponse.return_value.read.return_value=b'{"data":[{"id":"test"}]}'
        with patch.object(lab.http.client,"HTTPConnection",return_value=conn):
            self.assertEqual(lab.request(8772,"GET","/v1/models")["data"][0]["id"],"test")
        conn.close.assert_called_once()
    def test_machine_readable_plan(self):
        source=Path(__file__).parent / "research" / "r27" / "porzadek.toml"
        with source.open("rb") as f: plan=tomllib.load(f)
        self.assertEqual([x["id"] for x in plan["iteration"]],[f"R27.{i:03d}" for i in range(1,101)])
        self.assertEqual(list(plan["gates"].values()),[f"R27.{i:03d}" for i in (10,30,50,60,70,80,90,100)])
        entries = plan["iteration"] + plan["subiteration"]
        by_id = {entry["id"]:entry for entry in entries}
        self.assertEqual(len(by_id),len(entries))
        self.assertEqual(by_id["R27.003-P26"]["status"],"FALSIFIED")
        for entry in plan["subiteration"]:
            self.assertTrue(entry["id"].startswith(entry["parent"]+"-"))
            self.assertEqual(entry["stage"],by_id[entry["parent"]]["stage"])
        pending = [entry["id"] for entry in plan["subiteration"] + plan["iteration"]
                   if entry["stage"] == plan["current_stage"] and entry["status"] == "UNKNOWN"]
        self.assertTrue(pending)
        self.assertEqual(plan["next_iteration"],pending[0])
    def test_equal_facts(self):
        for _, f in lab.cases():
            flat = json.loads(lab.render(f, "standard"))
            structured = json.loads(lab.render(f, "relacje"))
            self.assertEqual(flat, {k:v for g in structured.values() for k,v in g.items()})
            self.assertEqual(flat, f)
    def test_oracle_against_kernel(self):
        h = GuardedKernel({0:{1:2},1:{0:1}}, "synthetic", "synthetic", 4)
        h.replace({0:{1:2},1:{0:1}}, "synthetic", "synthetic", 4)
        for key,f in lab.cases():
            with self.subTest(case=key):
                b=replace(h.binding,generation=f["generacja"])
                e=EdgeContext(1,0,1,f["odległość"],f["lewy"],f["prawy"],f["dostępność"])
                frame=Frame(b,f["cel"],f["decyzja"],f["szerokość"],(e,))
                self.assertEqual(h.query(frame).status,lab.oracle(f))
    def test_strict_schema(self):
        for raw in ('{"decision":"HOLD","decision":"HOLD"}','{"decision":"ALLOW"}',
                    '{"decision":"HOLD","cmd":"x"}','[]','null','HOLD'):
            with self.assertRaises((ValueError,TypeError)):
                lab.decode(raw)
    def test_offline_never_calls(self):
        def forbidden(*a): self.fail("wywołanie modelu offline")
        x=lab.run(transport=forbidden)
        self.assertEqual(x["attempted_calls"],0)
        self.assertEqual(x["status"],"UNKNOWN")
    def test_pending_and_counterexample(self):
        def mock(port,method,path,body=None):
            if method == "GET": return {"data":[{"id":"test"}]}
            return {"model":"test","choices":[{"finish_reason":"stop",
                "message":{"content":'{"decision":"HOLD"}'}}],"usage":{"prompt_tokens":12,"completion_tokens":3}}
        x=lab.run(True,transport=mock)
        self.assertEqual(x["attempted_calls"],8)
        self.assertEqual(len(x["feedback"]),4)
        self.assertTrue(all(r["status"]=="FALSIFIED" for r in x["feedback"]))
        self.assertTrue(all(r["prompt_tokens"]==12 for r in x["rows"]))
    def test_endpoint_unavailable(self):
        def broken(*a): raise TimeoutError()
        x=lab.run(True,transport=broken)
        self.assertEqual(x["status"],"UNKNOWN")
        self.assertEqual(x["attempted_calls"],0)
        self.assertEqual(x["planned_calls"],8)
    def test_timeout_and_binding_fail_closed(self):
        def timeout(*a): raise TimeoutError()
        self.assertIsNone(lab.attempt(8772,"test","{}",timeout)["decision"])
        def mismatch(*a):
            return {"model":"other","choices":[{"finish_reason":"stop","message":{"content":'{"decision":"HOLD"}'}}]}
        self.assertIsNone(lab.attempt(8772,"test","{}",mismatch)["decision"])
if __name__ == "__main__":
    unittest.main()
