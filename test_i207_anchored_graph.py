import copy
import hashlib
import unittest
from unittest.mock import patch
import test_i204_equal_information as fixtures
from research.r27 import i204_equal_information as engine
from research.r27 import i207_anchored_graph as a


class AnchoredGraphTests(unittest.TestCase):
    def setUp(self):
        f = fixtures.I204TransferIsolationTests()
        self.rows = [f.event(59,1,"A","T"), f.event(60,2,"A","T"),
                     f.event(59,3,"B","T"), f.event(60,4,"B","T",hr=1)]
        self.args = dict(authority="synthetic-source", generation="g1")
        self.blob = a.freeze_snapshot(self.rows, **self.args)
        self.pin = hashlib.sha256(self.blob).hexdigest()
        self.graph = engine.build_multisource_graph([engine.extract_bits_event(x) for x in self.rows])

    def verify(self, graph=None, blob=None, pin=None, **args):
        return a.verify_graph(self.blob if blob is None else blob, self.graph if graph is None else graph,
                              expected_sha256=self.pin if pin is None else pin, **dict(self.args, **args))

    def test_positive_and_reference(self):
        result = self.verify()
        self.assertEqual(result["status"], "VERIFIED_SCOPED")
        self.assertEqual(sum(x["relation"] == "reported_transfer_complete" for x in result["options"].values()), 1)
        self.assertFalse(result["causal_certification"])

    def test_four_rehashed_mutations(self):
        def rehash(g):
            g["graph_sha256"] = engine.digest({k:v for k,v in g.items() if k != "graph_sha256"})
            return g
        variants = []
        g=copy.deepcopy(self.graph); edge=dict(g["structural_edges"][0]); edge["target"]=g["nodes"][2]["node_id"];g["structural_edges"].append(edge);variants.append(g)
        g=copy.deepcopy(self.graph);g["structural_edges"].pop();variants.append(g)
        g=copy.deepcopy(self.graph);g["nodes"][3]["hr"]=0;variants.append(g)
        g=copy.deepcopy(self.graph);g["nodes"][1]["xml_sha256"]="0"*64;variants.append(g)
        for g in variants:
            rehash(g)
            # Old renderer still accepts these; new boundary must not.
            engine.reconstruction_options(g)
            with self.assertRaises(a.Error): self.verify(g)
            with self.assertRaises(a.Error):
                a.anchored_model_reconstruction(self.blob,g,expected_sha256=self.pin,
                                                **self.args,transport=lambda *x: self.fail("HTTP before verification"))

    def test_external_pin_scope_and_new_generation(self):
        changed=a.freeze_snapshot(self.rows[::-1],**self.args)
        with self.assertRaises(a.Error): self.verify(blob=changed)
        with self.assertRaises(a.Error): self.verify(generation="g2")
        with self.assertRaises(a.Error): self.verify(authority="different")
        new=a.freeze_snapshot(self.rows,authority=self.args["authority"],generation="g2")
        with self.assertRaises(a.Error): self.verify(blob=new,pin=hashlib.sha256(new).hexdigest())
        # A caller controlling the anchor can authorize another coherent snapshot.
        self.assertEqual(self.verify(blob=new,pin=hashlib.sha256(new).hexdigest(),generation="g2")["status"],"VERIFIED_SCOPED")

    def test_common_production_error_reference_detects(self):
        original=engine.build_multisource_graph
        def wrong(*args,**kwargs):
            g=original(*args,**kwargs);g["structural_edges"].pop()
            g["graph_sha256"]=engine.digest({k:v for k,v in g.items() if k!="graph_sha256"})
            return g
        forged=wrong([engine.extract_bits_event(x) for x in self.rows])
        with patch.object(engine,"build_multisource_graph",wrong):
            with self.assertRaisesRegex(a.Error,"reference disagreement"): self.verify(forged)

    def test_multi_source_and_equal_time(self):
        f=fixtures.I204MultisourceTests()
        raw=[f.event(3,10,"2026-01-01T00:00:00Z","<Data Name='jobId'>A</Data>",pid=100,activity="A"),
             f.event(16403,11,"2026-01-01T00:00:00.0000001Z","<Data Name='jobId'>A</Data>",pid=100,activity="A"),
             f.event(4799,12,"2026-01-01T00:00:01Z","<Data Name='CallerProcessId'>100</Data>",channel="Security",provider="Microsoft-Windows-Security-Auditing",pid=4,activity="A")]
        nodes=[engine.extract_bits_event(x) for x in raw[:2]]+[engine.extract_security4799(raw[2])]
        g=engine.build_multisource_graph(nodes)
        blob=a.freeze_snapshot(raw,**self.args)
        result=self.verify(g,blob,hashlib.sha256(blob).hexdigest())
        self.assertEqual(len(result["graph"]["associations"]),2)
        self.assertEqual(len(result["graph"]["structural_edges"]),2)

    def test_transport_gate_and_no_model_authority(self):
        with patch.object(engine,"model_graph_reconstruction",return_value=dict(status="HOLD")) as m:
            out=a.anchored_model_reconstruction(self.blob,self.graph,expected_sha256=self.pin,**self.args)
            self.assertEqual(out["status"],"HOLD")
            self.assertFalse(out["causal_certification"])
            self.assertEqual(m.call_count,1)
