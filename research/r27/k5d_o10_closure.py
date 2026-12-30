"""O10 closure: exact budget edge, chronology conflict and sparse components."""
import random
import time
import unittest

try:
    import resource
except ImportError:  # Windows has no POSIX resource module.
    resource = None

from research.r27.k5d_oracle2 import enumerate_components
from research.r27.k5d_reference import evaluate_components
from research.r27.k5d_o9_sparse_join import exact_o9, normalized_candidates
from test_k5d_o4_components import bridge, chain


def boundary_rows(extra=False):
    """One connected component with 65,536 or 65,537 exact full joins."""
    rows = []
    authority, generation = "authority-o10", "generation-o10"
    record = 1

    # 64 * 16 * 64 = 65,536 matches under the first transfer/object pair.
    for index in range(64):
        rows.append(bridge("job_transfer", record, record, authority, generation,
                           job_id="job-o10", transfer_id="transfer-main"))
        rows[-1]["scenario_id"] = "o10"
        rows[-1]["provenance_id"] = f"jt-main-{index}"
        record += 1
    for index in range(16):
        rows.append(bridge("transfer_object", record, record, authority, generation,
                           transfer_id="transfer-main", object_id="object-main"))
        rows[-1]["scenario_id"] = "o10"
        rows[-1]["provenance_id"] = f"to-main-{index}"
        record += 1
    for index in range(64):
        rows.append(bridge("object_consumer", record, record, authority, generation,
                           object_id="object-main", consumer_id="consumer-o10"))
        rows[-1]["scenario_id"] = "o10"
        rows[-1]["provenance_id"] = f"oc-main-{index}"
        record += 1

    if extra:
        # A second key group is in the same component through job/consumer IDs,
        # but contributes exactly one additional full join and no cross-join.
        additions = (
            ("job_transfer", dict(job_id="job-o10", transfer_id="transfer-extra")),
            ("transfer_object", dict(transfer_id="transfer-extra",
                                     object_id="object-extra")),
            ("object_consumer", dict(object_id="object-extra",
                                     consumer_id="consumer-o10")),
        )
        # Preserve chronology: insert the extra rows into their relation bands.
        jt = bridge(additions[0][0], 145, 65, authority, generation, **additions[0][1])
        to = bridge(additions[1][0], 146, 81, authority, generation, **additions[1][1])
        oc = bridge(additions[2][0], 147, 146, authority, generation, **additions[2][1])
        for index, row in enumerate((jt, to, oc), 1):
            row["scenario_id"] = "o10"
            row["provenance_id"] = f"extra-{index}"
        rows.extend((jt, to, oc))
    return rows


def chronology_rows():
    rows = chain(1, "chronology")
    rows.extend([
        bridge("transfer_object", 4, 5, "authority-chronology",
               "generation-chronology", transfer_id="transfer-chronology",
               object_id="object-late"),
        bridge("object_consumer", 5, 50, "authority-chronology",
               "generation-chronology", object_id="object-late",
               consumer_id="consumer-late"),
    ])
    return rows


def component_rows(count=64):
    rows = []
    for index in range(count):
        rows.extend(chain(3 * index + 1, f"component-{index}"))
    return rows


def all_three(rows):
    return evaluate_components(rows), enumerate_components(rows), exact_o9(rows)


class O10Closure(unittest.TestCase):
    def assert_oracles(self, rows):
        primary, secondary, exact = all_three(rows)
        self.assertEqual(primary, exact)
        self.assertEqual(secondary, exact)
        return exact

    def test_exact_budget_boundary_is_not_resource_hold(self):
        rows = boundary_rows()
        self.assertEqual(normalized_candidates(rows), 65_536)
        result = self.assert_oracles(rows)
        self.assertNotIn("CANDIDATE_BUDGET_EXCEEDED",
                         {reason for hold in result["holds"]
                          for reason in hold["reasons"]})

    def test_one_over_budget_holds_the_component(self):
        rows = boundary_rows(extra=True)
        self.assertEqual(normalized_candidates(rows), 65_537)
        result = self.assert_oracles(rows)
        self.assertEqual(len(result["holds"]), 1)
        self.assertIn("CANDIDATE_BUDGET_EXCEEDED",
                      result["holds"][0]["reasons"])

    def test_chronology_conflict_fails_closed(self):
        result = self.assert_oracles(chronology_rows())
        self.assertEqual((len(result["chains"]), len(result["holds"])), (0, 1))
        self.assertIn("INVALID_BRIDGE_CHRONOLOGY",
                      result["holds"][0]["reasons"])

    def test_64_sparse_components_remain_independent(self):
        result = self.assert_oracles(component_rows())
        self.assertEqual((len(result["chains"]), len(result["holds"])), (64, 0))
        self.assertEqual(result["accepted_bridges"], 192)

    def test_64_frozen_permutations(self):
        rng = random.Random(271010)
        for source in (boundary_rows(), component_rows()):
            expected = exact_o9(source)
            for _ in range(32):
                rows = list(source)
                rng.shuffle(rows)
                self.assertTrue(all(result == expected for result in all_three(rows)))

    def test_resource_gate(self):
        for rows in (boundary_rows(), boundary_rows(extra=True), component_rows()):
            for evaluator in (evaluate_components, enumerate_components, exact_o9):
                started = time.monotonic()
                evaluator(rows)
                self.assertLess(time.monotonic() - started, 1.0)
        if resource is not None:
            self.assertLess(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                            64 * 1024)


if __name__ == "__main__":
    unittest.main()
