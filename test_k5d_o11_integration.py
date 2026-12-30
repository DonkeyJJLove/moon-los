"""O11: session-bound integration of a local chain with independent effect."""
from itertools import permutations
import unittest

from research.r27.k5d_oracle2 import enumerate_components
from research.r27.k5d_reference import evaluate_components, evaluate_scenario


def bridge(kind, record, time, **ids):
    row = dict(scenario_id="o11", session_id="session-a", kind="bridge",
               bridge=kind, record=record, time=time,
               provenance_id=f"bridge-{record}", provenance_verified=True,
               authority_id="authority-a", generation_id="generation-a")
    row.update(ids)
    return row


def chain():
    return [
        bridge("job_transfer", 1, 10, job_id="job-a", transfer_id="transfer-a"),
        bridge("transfer_object", 2, 20, transfer_id="transfer-a", object_id="object-a"),
        bridge("object_consumer", 3, 30, object_id="object-a", consumer_id="consumer-a"),
    ]


def effect(**changes):
    row = dict(scenario_id="o11", session_id="session-a", kind="effect",
               record=4, time=40, provenance_id="effect-independent",
               provenance_verified=True, authority_id="authority-a",
               generation_id="generation-a", object_id="object-a",
               effect="completed")
    row.update(changes)
    return row


def exact_effect(rows):
    """Independent frozen O11 projection, deliberately not using K5D helpers."""
    bridges = [row for row in rows if row.get("kind") == "bridge"]
    if len(bridges) != 3:
        return False
    ordered = sorted(bridges, key=lambda row: row["record"])
    if [row.get("bridge") for row in ordered] != [
            "job_transfer", "transfer_object", "object_consumer"]:
        return False
    if not (ordered[0]["transfer_id"] == ordered[1]["transfer_id"] and
            ordered[1]["object_id"] == ordered[2]["object_id"]):
        return False
    keys = ("scenario_id", "session_id", "authority_id", "generation_id")
    if any(not ordered[0].get(key) or
           len({row.get(key) for row in ordered}) != 1 for key in keys):
        return False
    sources = {row.get("provenance_id") for row in ordered}
    candidates = []
    for row in rows:
        if row.get("kind") != "effect" or row.get("provenance_verified") is not True:
            continue
        if any(row.get(key) != ordered[0].get(key) for key in keys):
            continue
        if row.get("object_id") != ordered[1].get("object_id"):
            continue
        if row.get("provenance_id") in sources:
            continue
        if row.get("time", -1) <= max(item["time"] for item in ordered):
            continue
        if row.get("record", -1) <= max(item["record"] for item in ordered):
            continue
        candidates.append(row.get("effect"))
    return len(set(candidates)) == 1 and bool(candidates[0]) if candidates else False


class O11Integration(unittest.TestCase):
    def assert_effect(self, rows, expected, reason=None):
        direct = evaluate_scenario(rows)
        primary = evaluate_components(rows)
        secondary = enumerate_components(rows)
        self.assertEqual(primary, secondary)
        self.assertEqual(exact_effect(rows), expected)
        self.assertEqual(direct["effect_verified"], expected)
        self.assertEqual(primary["chains"][0]["effect_verified"], expected)
        if reason:
            self.assertIn(reason, direct["reasons"])
            self.assertIn(reason, primary["chains"][0]["reasons"])

    def test_p1_complete_chain_and_later_independent_effect(self):
        self.assert_effect(chain() + [effect()], True)

    def test_n1_missing_independent_effect_holds(self):
        self.assert_effect(chain(), False, "EFFECT_UNVERIFIED")

    def test_n2_stale_effect_is_not_promoted(self):
        self.assert_effect(chain() + [effect(record=4, time=5)], False,
                           "EFFECT_CHRONOLOGY_INVALID")

    def test_n3_cross_session_effect_is_not_promoted(self):
        self.assert_effect(chain() + [effect(session_id="session-b")], False,
                           "EFFECT_SESSION_MISMATCH")

    def test_n4_missing_session_holds_without_legacy_join(self):
        rows = chain() + [effect()]
        rows[1] = dict(rows[1])
        rows[1].pop("session_id")
        self.assert_effect(rows, False, "EFFECT_SESSION_UNBOUND")

    def test_order_is_invariant(self):
        rows = chain() + [effect()]
        passing = 0
        for order in permutations(rows):
            sample = list(order)
            if (evaluate_scenario(sample)["effect_verified"] and
                    evaluate_components(sample) == enumerate_components(sample) and
                    exact_effect(sample)):
                passing += 1
        self.assertEqual(passing, 24)


if __name__ == "__main__":
    unittest.main()
