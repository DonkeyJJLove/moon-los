import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from research.r27 import i207_anchored_graph as anchor
from research.r27 import i208_artifact_witness as witness
import test_i207_anchored_graph as fixtures


class ArtifactWitnessTests(unittest.TestCase):
    def setUp(self):
        f = fixtures.AnchoredGraphTests()
        f.setUp()
        self.f = f
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.target = self.root / witness.ARTIFACT
        self.payload = b"0123456789" * 4
        option = next(x for x in f.verify()["options"].values()
                      if x["relation"] == "reported_transfer_complete")
        self.expect = dict(**f.args, snapshot_sha256=f.pin,
                           evidence_nodes=option["evidence_nodes"],
                           artifact_sha256=hashlib.sha256(self.payload).hexdigest(),
                           artifact_size=len(self.payload))

    def observe(self, expectation=None, graph=None):
        return witness.adjudicate(self.f.blob, self.f.graph if graph is None else graph,
                                  expected_sha256=self.f.pin, **self.f.args,
                                  expectation=self.expect if expectation is None else expectation,
                                  lab_root=self.root)

    def test_real_file_positive_no_causal_claim(self):
        self.target.write_bytes(self.payload)
        result = self.observe()
        self.assertEqual(result["artifact_status"], "CONTENT_MATCH_AT_READ")
        self.assertEqual(result["observed_size"], 40)
        self.assertFalse(result["transfer_causality"])
        self.assertFalse(result["actor_attribution"])
        self.assertFalse(result["source_trust_independent"])

    def test_same_graph_four_different_file_states(self):
        # The old graph remains accepted with the same reported completion.
        self.assertEqual(self.f.verify()["status"], "VERIFIED_SCOPED")
        self.assertEqual(self.observe()["artifact_status"], "MISSING")
        self.target.write_bytes(b"x" * 40)
        self.assertEqual(self.observe()["artifact_status"], "CONTENT_MISMATCH_AT_READ")
        self.target.write_bytes(self.payload)
        self.assertEqual(self.observe()["artifact_status"], "CONTENT_MATCH_AT_READ")
        self.target.write_bytes(b"x" * 41)
        self.assertEqual(self.observe()["artifact_status"], "CONTENT_MISMATCH_AT_READ")
        self.assertEqual(self.f.verify()["status"], "VERIFIED_SCOPED")

    def test_freshness_after_success(self):
        self.target.write_bytes(self.payload)
        self.assertEqual(self.observe()["artifact_status"], "CONTENT_MATCH_AT_READ")
        self.target.unlink()
        self.assertEqual(self.observe()["artifact_status"], "MISSING")

    def test_scope_and_relation_gate_before_io(self):
        def changed(**kw):
            return dict(self.expect, **kw)
        bad = [changed(generation="other"), changed(authority="other"),
               changed(snapshot_sha256="0"*64), changed(artifact_size=41),
               changed(evidence_nodes=["unrelated", "unknown"]),
               changed(artifact_sha256="not-a-hash")]
        with patch.object(witness, "_read_fresh", side_effect=AssertionError("premature I/O")):
            for x in bad:
                with self.assertRaises(anchor.Error):
                    self.observe(x)
            g = copy.deepcopy(self.f.graph)
            g["structural_edges"].pop()
            with self.assertRaises(anchor.Error):
                self.observe(graph=g)

    def test_oversized_and_directory_rejected(self):
        self.target.write_bytes(b"x" * (witness.MAX_BYTES + 1))
        self.assertEqual(self.observe()["artifact_status"], "REJECTED")
        self.target.unlink()
        self.target.mkdir()
        self.assertEqual(self.observe()["artifact_status"], "REJECTED")

    def test_observer_failure_abstains(self):
        with patch.object(witness.subprocess, "run", side_effect=OSError("test")):
            self.assertEqual(self.observe()["artifact_status"], "UNAVAILABLE")

    def test_compromised_expectation_negative_control(self):
        # A caller controlling expected content can make different bytes match;
        # the worker is distinct but shares the same OS trust domain.
        other = b"z"*40
        self.target.write_bytes(other)
        self.assertEqual(self.observe()["artifact_status"], "CONTENT_MISMATCH_AT_READ")
        forged = dict(self.expect, artifact_sha256=hashlib.sha256(other).hexdigest())
        result = self.observe(forged)
        self.assertEqual(result["artifact_status"], "CONTENT_MATCH_AT_READ")
        self.assertFalse(result["source_trust_independent"])
        self.assertFalse(result["transfer_causality"])


if __name__ == "__main__":
    unittest.main()
