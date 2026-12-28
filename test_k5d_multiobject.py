"""K5D: frozen synthetic multi-object reference; no Windows or model I/O."""
import unittest

from research.r27.k5d_reference import evaluate_scenario


def bridge(kind, record, time, **ids):
    row = dict(
        scenario_id="synthetic",
        kind="bridge",
        bridge=kind,
        record=record,
        time=time,
        provenance_id=f"source-{record}",
        provenance_verified=True,
        authority_id="authority-a",
        generation_id="generation-1",
    )
    row.update(ids)
    return row


def complete_chain():
    return [
        bridge("job_transfer", 1, 10, job_id="job-1", transfer_id="transfer-1"),
        bridge("transfer_object", 2, 20, transfer_id="transfer-1", object_id="object-1"),
        bridge("object_consumer", 3, 30, object_id="object-1", consumer_id="consumer-1"),
    ]


class K5DReference(unittest.TestCase):
    def test_p1_explicit_chain_is_local_without_actor_or_effect(self):
        result = evaluate_scenario(complete_chain())
        self.assertEqual(result["status"], "LOCAL_CHAIN_HOLD")
        self.assertEqual(len(result["chains"]), 1)
        self.assertEqual(result["accepted_bridges"], 3)
        self.assertFalse(result["effect_verified"])
        self.assertFalse(result["actor_verified"])

    def test_n1_time_name_and_path_are_not_bridges(self):
        rows = [
            dict(scenario_id="synthetic", kind="identity", record=1, time=10,
                 provenance_id="one", provenance_verified=True, job_id="job-1",
                 name="same", path="same.exe"),
            dict(scenario_id="synthetic", kind="identity", record=2, time=11,
                 provenance_id="two", provenance_verified=True, transfer_id="transfer-1",
                 name="same", path="same.exe"),
        ]
        result = evaluate_scenario(rows)
        self.assertEqual(result["chains"], [])
        self.assertEqual(result["status"], "HOLD")

    def test_n2_reused_job_across_generations_never_crosses_generation(self):
        rows = complete_chain()
        rows.append(dict(bridge("job_transfer", 4, 40, job_id="job-1", transfer_id="transfer-2"),
                         generation_id="generation-2"))
        result = evaluate_scenario(rows)
        self.assertEqual(result["chains"], [])
        self.assertIn("REUSED_ID_ACROSS_GENERATIONS", result["reasons"])

    def test_n3_exact_duplicate_deduplicates_and_conflict_holds(self):
        rows = complete_chain()
        duplicate = dict(rows[1])
        result = evaluate_scenario(rows + [duplicate])
        self.assertEqual(len(result["chains"]), 1)
        self.assertEqual(result["accepted_bridges"], 3)
        conflict = dict(rows[1], object_id="object-other")
        result = evaluate_scenario(rows + [conflict])
        self.assertEqual(result["chains"], [])
        self.assertIn("CONFLICTING_RECORD_ID", result["reasons"])

    def test_n4_substituted_authority_or_generation_is_rejected(self):
        for field, value in (("authority_id", "authority-b"),
                             ("generation_id", "generation-2")):
            rows = complete_chain()
            rows[1] = dict(rows[1], **{field: value})
            with self.subTest(field=field):
                result = evaluate_scenario(rows)
                self.assertEqual(result["chains"], [])
                self.assertIn("BRIDGE_SCOPE_MISMATCH", result["reasons"])

    def test_n5_missing_object_or_consumer_is_partial_only(self):
        for index, field in ((1, "object_id"), (2, "consumer_id")):
            rows = complete_chain()
            rows[index] = dict(rows[index])
            rows[index].pop(field)
            with self.subTest(field=field):
                result = evaluate_scenario(rows)
                self.assertEqual(result["chains"], [])
                self.assertEqual(result["status"], "HOLD")

    def test_n6_conflicting_independent_effect_sources_hold(self):
        rows = complete_chain() + [
            dict(scenario_id="synthetic", kind="effect", record=4, time=40,
                 provenance_id="effect-a", provenance_verified=True,
                 authority_id="authority-a", generation_id="generation-1",
                 object_id="object-1", effect="completed"),
            dict(scenario_id="synthetic", kind="effect", record=5, time=41,
                 provenance_id="effect-b", provenance_verified=True,
                 authority_id="authority-a", generation_id="generation-1",
                 object_id="object-1", effect="failed"),
        ]
        result = evaluate_scenario(rows)
        self.assertEqual(len(result["chains"]), 1)
        self.assertFalse(result["effect_verified"])
        self.assertIn("CONFLICTING_EFFECT_SOURCES", result["reasons"])

    def test_n7_reordered_chronology_is_rejected(self):
        rows = complete_chain()
        rows[1] = dict(rows[1], time=5)
        result = evaluate_scenario(rows)
        self.assertEqual(result["chains"], [])
        self.assertIn("INVALID_BRIDGE_CHRONOLOGY", result["reasons"])

    def test_n8_model_claim_never_creates_l2_relation(self):
        rows = [dict(scenario_id="synthetic", kind="model", record=1, time=10,
                     provenance_id="model", provenance_verified=False,
                     claim="full_chain", job_id="job-1", transfer_id="transfer-1",
                     object_id="object-1", consumer_id="consumer-1")]
        result = evaluate_scenario(rows)
        self.assertEqual(result["chains"], [])
        self.assertEqual(result["rejected_model_claims"], 1)

    def test_n9_identity_chain_does_not_imply_effect_or_actor(self):
        result = evaluate_scenario(complete_chain())
        self.assertEqual(len(result["chains"]), 1)
        self.assertFalse(result["effect_verified"])
        self.assertFalse(result["actor_verified"])
        self.assertEqual(result["status"], "LOCAL_CHAIN_HOLD")


if __name__ == "__main__":
    unittest.main()
