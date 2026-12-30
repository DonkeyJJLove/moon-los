"""O9 falsification harness: budget the indexed full join, not a Cartesian product."""
from collections import Counter, defaultdict
import random
import time
import unittest

try:
    import resource
except ImportError:  # Windows has no POSIX resource module.
    resource = None

from research.r27.k5d_oracle2 import enumerate_components
from research.r27.k5d_reference import evaluate_components
from research.r27.k5d_o8_dense_budget import dense_rows
from test_k5d_o4_components import FIELDS, chain, word
from test_k5d_o5_adversarial import global_hold
from test_k5d_o6_canonical_ids import exact_o6


CANDIDATE_BUDGET = 65_536


def sparse_rows(size=85, scenario="o9"):
    """One connected component with size**3 raw but exactly one full join."""
    rows = []
    common = dict(scenario_id=scenario, kind="bridge",
                  provenance_verified=True, authority_id="authority-sparse",
                  generation_id="generation-sparse")
    for index in range(size):
        record = index + 1
        rows.append(dict(common, bridge="job_transfer", record=record,
                         time=record, provenance_id=f"jt-{index}",
                         job_id="job-component", transfer_id=f"transfer-{index}"))
    for index in range(size):
        record = size + index + 1
        rows.append(dict(common, bridge="transfer_object", record=record,
                         time=record, provenance_id=f"to-{index}",
                         transfer_id=f"transfer-{index}", object_id=f"object-{index}"))
    for index in range(size):
        record = 2 * size + index + 1
        object_id = "object-0" if index == 0 else f"orphan-{index}"
        rows.append(dict(common, bridge="object_consumer", record=record,
                         time=record, provenance_id=f"oc-{index}",
                         object_id=object_id, consumer_id="consumer-component"))
    return rows


def _components(bridges):
    """Independent fixed-point components over typed identities."""
    remaining = set(range(len(bridges)))
    result = []
    while remaining:
        indexes = {remaining.pop()}
        changed = True
        while changed:
            changed = False
            keys = {(field, word(bridges[index], field))
                    for index in indexes
                    for field in ("job_id", "transfer_id", "object_id", "consumer_id")
                    if word(bridges[index], field)}
            for index in tuple(remaining):
                row_keys = {(field, word(bridges[index], field))
                            for field in ("job_id", "transfer_id", "object_id", "consumer_id")
                            if word(bridges[index], field)}
                if keys & row_keys:
                    remaining.remove(index)
                    indexes.add(index)
                    changed = True
        result.append([bridges[index] for index in indexes])
    return result


def normalized_candidates(component):
    """Independent exact cardinality of the full identity/scope join."""
    left = Counter()
    right = Counter()
    for row in component:
        scope = (word(row, "authority_id"), word(row, "generation_id"))
        if row.get("bridge") == "job_transfer":
            left[(scope, word(row, "transfer_id"))] += 1
        elif row.get("bridge") == "object_consumer":
            right[(scope, word(row, "object_id"))] += 1
    total = 0
    for row in component:
        if row.get("bridge") != "transfer_object":
            continue
        scope = (word(row, "authority_id"), word(row, "generation_id"))
        total += (left[(scope, word(row, "transfer_id"))] *
                  right[(scope, word(row, "object_id"))])
    return total


def exact_o9(records):
    """Independent normalized precheck, then the frozen O6 adjudicator."""
    if type(records) is not list or not 1 <= len(records) <= 256:
        return global_hold("INVALID_SCENARIO")
    bridges = []
    for row in records:
        required = FIELDS.get(row.get("bridge")) if type(row) is dict else None
        if (type(row) is dict and row.get("kind") == "bridge" and required and
                row.get("provenance_verified") is True and word(row, "provenance_id") and
                all(word(row, field) for field in
                    required + ("authority_id", "generation_id"))):
            bridges.append(row)

    oversized, removed = [], set()
    for component in _components(bridges):
        if normalized_candidates(component) > CANDIDATE_BUDGET:
            oversized.append(component)
            removed.update(row["record"] for row in component)

    safe = [row for row in records if row.get("record") not in removed]
    # An empty remainder is valid here: every bridge belonged to a local
    # oversized component.  Calling the scenario-level O6 arbiter with []
    # would manufacture an unrelated global INVALID_SCENARIO hold.
    result = (exact_o6(safe) if safe else {
        "status": "COMPONENTS", "chains": [], "holds": [],
        "candidate_bridges": 0, "accepted_bridges": 0,
        "rejected_model_claims": 0, "false_joins": 0,
    })
    for component in oversized:
        result["holds"].append({
            "records": tuple(sorted(row["record"] for row in component)),
            "reasons": ("CANDIDATE_BUDGET_EXCEEDED",),
        })
        result["candidate_bridges"] += len(component)
    result["holds"] = sorted(result["holds"], key=lambda row: row["records"])
    return result


def all_three(rows):
    return evaluate_components(rows), enumerate_components(rows), exact_o9(rows)


class O9SparseJoin(unittest.TestCase):
    def assert_oracles(self, rows):
        primary, secondary, exact = all_three(rows)
        self.assertEqual(primary, exact)
        self.assertEqual(secondary, exact)
        return exact

    def test_sparse_255_has_one_chain_without_hold(self):
        rows = sparse_rows()
        self.assertEqual(normalized_candidates(rows), 1)
        result = self.assert_oracles(rows)
        self.assertEqual((len(result["chains"]), len(result["holds"])), (1, 0))

    def test_dense_o8_still_fails_closed(self):
        rows = dense_rows()
        self.assertEqual(normalized_candidates([row for row in rows
                                                if row.get("kind") == "bridge"]),
                         65_600)
        result = self.assert_oracles(rows)
        self.assertEqual(result["holds"][0]["reasons"],
                         ("CANDIDATE_BUDGET_EXCEEDED",))

    def test_64000_boundary_preserves_o8(self):
        result = self.assert_oracles(dense_rows(40, 40, 40))
        self.assertNotIn("CANDIDATE_BUDGET_EXCEEDED",
                         result["holds"][0]["reasons"])

    def test_mixed_components_remain_local(self):
        sparse = sparse_rows(60, scenario="o4")
        valid = chain(200, "isolated")
        rows = sparse + valid
        result = self.assert_oracles(rows)
        self.assertEqual((len(result["chains"]), len(result["holds"])), (2, 0))

    def test_128_permutations_are_stable(self):
        rows = sparse_rows()
        expected = exact_o9(rows)
        rng = random.Random(270109)
        for _ in range(128):
            order = list(rows)
            rng.shuffle(order)
            self.assertTrue(all(result == expected for result in all_three(order)))

    def test_256_supported_and_257_rejected(self):
        rows = sparse_rows()
        rows.append(dict(scenario_id="o9", kind="model", record=256,
                         time=256, claim="rejected"))
        self.assert_oracles(rows)
        rows.append(dict(scenario_id="o9", kind="model", record=257,
                         time=257, claim="overflow"))
        self.assertEqual(all_three(rows), (global_hold("INVALID_SCENARIO"),) * 3)

    def test_resource_probe(self):
        if resource is None:
            self.skipTest("POSIX resource metrics unavailable")
        for rows in (sparse_rows(), dense_rows()):
            for evaluator in (evaluate_components, enumerate_components, exact_o9):
                started = time.monotonic()
                evaluator(rows)
                self.assertLess(time.monotonic() - started, 1.0)
        self.assertLess(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                        64 * 1024)


if __name__ == "__main__":
    unittest.main()
