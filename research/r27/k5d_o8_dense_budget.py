"""O8 falsification harness: fail closed before dense Cartesian enumeration."""
from collections import defaultdict
import random
import time
import unittest

try:
    import resource
except ImportError:  # Windows has no POSIX resource module.
    resource = None

from research.r27.k5d_oracle2 import enumerate_components
from research.r27.k5d_reference import evaluate_components
from test_k5d_o4_components import FIELDS, chain, word
from test_k5d_o5_adversarial import global_hold
from test_k5d_o6_canonical_ids import exact_o6


CANDIDATE_BUDGET = 65_536


def dense_rows(a=41, b=40, c=40, total=250, scenario="o4"):
    rows = []
    record = 1
    common = dict(scenario_id=scenario, kind="bridge",
                  provenance_verified=True, authority_id="authority-dense",
                  generation_id="generation-dense")
    for index in range(a):
        rows.append(dict(common, bridge="job_transfer", record=record,
                         time=record, provenance_id=f"jt-{index}",
                         job_id=f"job-{index}", transfer_id="transfer-dense"))
        record += 1
    for index in range(b):
        rows.append(dict(common, bridge="transfer_object", record=record,
                         time=record, provenance_id=f"to-{index}",
                         transfer_id="transfer-dense", object_id="object-dense"))
        record += 1
    for index in range(c):
        rows.append(dict(common, bridge="object_consumer", record=record,
                         time=record, provenance_id=f"oc-{index}",
                         object_id="object-dense", consumer_id=f"consumer-{index}"))
        record += 1
    while len(rows) < total:
        rows.append(dict(scenario_id=scenario, kind="model", record=record,
                         time=record, claim=f"rejected-{record}"))
        record += 1
    return rows


def _components(bridges):
    """Independent transitive closure over typed identities."""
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


def exact_o8(records):
    """Independent budget precheck, then the frozen O6 adjudicator."""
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
        counts = defaultdict(int)
        for row in component:
            counts[row["bridge"]] += 1
        candidates = (counts["job_transfer"] * counts["transfer_object"] *
                      counts["object_consumer"])
        if candidates > CANDIDATE_BUDGET:
            oversized.append(component)
            removed.update(row["record"] for row in component)

    safe = [row for row in records if row.get("record") not in removed]
    result = exact_o6(safe)
    for component in oversized:
        result["holds"].append({
            "records": tuple(sorted(row["record"] for row in component)),
            "reasons": ("CANDIDATE_BUDGET_EXCEEDED",),
        })
        result["candidate_bridges"] += len(component)
    result["holds"] = sorted(result["holds"], key=lambda row: row["records"])
    return result


def all_three(rows):
    return evaluate_components(rows), enumerate_components(rows), exact_o8(rows)


class O8DenseBudget(unittest.TestCase):
    def assert_oracles(self, rows):
        primary, secondary, exact = all_three(rows)
        self.assertEqual(primary, exact)
        self.assertEqual(secondary, exact)
        return exact

    def test_dense_250_fails_closed_before_enumeration(self):
        rows = dense_rows()
        for evaluator in (evaluate_components, enumerate_components, exact_o8):
            started = time.monotonic()
            result = evaluator(rows)
            self.assertLess(time.monotonic() - started, 1.0)
            self.assertEqual(result["holds"][0]["reasons"],
                             ("CANDIDATE_BUDGET_EXCEEDED",))
        self.assert_oracles(rows)

    def test_64000_boundary_preserves_existing_semantics(self):
        result = self.assert_oracles(dense_rows(40, 40, 40))
        self.assertNotIn("CANDIDATE_BUDGET_EXCEEDED",
                         result["holds"][0]["reasons"])

    def test_mixed_component_hold_is_local(self):
        dense = dense_rows(total=121)
        valid = chain(200, "isolated")
        rows = dense + valid
        next_record = 203
        while len(rows) < 250:
            rows.append(dict(scenario_id="o4", kind="model", record=next_record,
                             time=next_record, claim=f"rejected-{next_record}"))
            next_record += 1
        result = self.assert_oracles(rows)
        self.assertEqual((len(result["chains"]), len(result["holds"])), (1, 1))
        self.assertEqual(result["holds"][0]["reasons"],
                         ("CANDIDATE_BUDGET_EXCEEDED",))

    def test_256_permutations_are_stable(self):
        rows = dense_rows()
        expected = exact_o8(rows)
        rng = random.Random(270108)
        for _ in range(256):
            order = list(rows)
            rng.shuffle(order)
            self.assertTrue(all(result == expected for result in all_three(order)))

    def test_256_is_supported_and_257_is_global_hold(self):
        rows = dense_rows(total=256)
        self.assert_oracles(rows)
        rows.append(dict(scenario_id="o4", kind="model", record=257,
                         time=257, claim="overflow"))
        self.assertEqual(all_three(rows), (global_hold("INVALID_SCENARIO"),) * 3)

    def test_resource_probe(self):
        if resource is None:
            self.skipTest("POSIX resource metrics unavailable")
        started = time.monotonic()
        for evaluator in (evaluate_components, enumerate_components, exact_o8):
            evaluator(dense_rows())
        wall = time.monotonic() - started
        rss_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        self.assertLess(wall, 3.0)
        self.assertLess(rss_kib, 64 * 1024)


if __name__ == "__main__":
    unittest.main()
