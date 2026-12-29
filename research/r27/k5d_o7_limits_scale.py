"""O7 falsification harness: K5D identifier limits and 8–16 component scale."""
import copy
import random
import statistics
import time
import unittest

from research.r27.k5d_oracle2 import enumerate_components
from research.r27.k5d_reference import evaluate_components
from test_k5d_o5_adversarial import chain, global_hold
from test_k5d_o6_canonical_ids import exact_o6


INVALID_VALUES = (None, True, 7, ["job"], {"job": "id"})


def all_three(rows):
    return evaluate_components(rows), enumerate_components(rows), exact_o6(rows)


def components(count, prefix="o7"):
    return sum((chain(index, f"{prefix}-{index}") for index in range(count)), [])


def set_job_id(rows, value):
    for row in rows:
        if "job_id" in row:
            row["job_id"] = copy.deepcopy(value)
    return rows


def generated_cases(seed=270107, total=4096):
    rng = random.Random(seed)
    for scenario in range(total):
        count = rng.randrange(17)
        rows = components(count, f"g-{scenario}")
        if not rows:
            rows = [dict(scenario_id="o5", kind="model", record=1, time=1)]
            yield rows
            continue
        mutation = rng.randrange(9)
        if mutation == 1:
            set_job_id(rows[:3], "j" * 159)
        elif mutation == 2:
            set_job_id(rows[:3], "j" * 160)
        elif mutation == 3:
            set_job_id(rows[:3], "j" * 161)
        elif 4 <= mutation <= 8:
            set_job_id(rows[:3], INVALID_VALUES[mutation - 4])
        rng.shuffle(rows)
        yield rows


class O7LimitsScale(unittest.TestCase):
    def assert_oracles(self, rows):
        primary, secondary, exact = all_three(rows)
        self.assertEqual(primary, exact)
        self.assertEqual(secondary, exact)
        return exact

    def test_exact_length_159_and_160_are_accepted(self):
        for length in (159, 160):
            result = self.assert_oracles(set_job_id(chain(0, f"l-{length}"),
                                                    "j" * length))
            self.assertEqual((len(result["chains"]), len(result["holds"])),
                             (1, 0))

    def test_length_161_fails_closed(self):
        rows = set_job_id(chain(0, "l-161"), "j" * 161)
        self.assertEqual(self.assert_oracles(rows),
                         global_hold("NONCANONICAL_IDENTIFIER"))

    def test_invalid_identity_types_fail_closed(self):
        for value in INVALID_VALUES:
            with self.subTest(value=repr(value)):
                rows = set_job_id(chain(0, "invalid-type"), value)
                self.assertEqual(self.assert_oracles(rows),
                                 global_hold("NONCANONICAL_IDENTIFIER"))

    def test_eight_and_sixteen_components_remain_disjoint(self):
        for count in (8, 16):
            result = self.assert_oracles(components(count, f"n-{count}"))
            self.assertEqual((len(result["chains"]), len(result["holds"])),
                             (count, 0))
            self.assertEqual(result["false_joins"], 0)

    def test_1024_n16_permutations_are_stable(self):
        rows = components(16, "p16")
        expected = exact_o6(rows)
        rng = random.Random(270107)
        passing = 0
        for _ in range(1024):
            order = list(rows)
            rng.shuffle(order)
            if all(result == expected for result in all_three(order)):
                passing += 1
        self.assertEqual(passing, 1024)

    def test_4096_generated_scenarios_match(self):
        started = time.monotonic()
        for rows in generated_cases():
            result = self.assert_oracles(rows)
            self.assertEqual(result["false_joins"], 0)
        self.assertLess(time.monotonic() - started, 45.0)

    def test_cpu_scaling_n16_over_n8_is_bounded(self):
        samples = {8: [], 16: []}
        frozen = {count: components(count, f"cost-{count}")
                  for count in samples}
        all_three(frozen[8])
        all_three(frozen[16])
        for _ in range(7):
            for count in (8, 16):
                started = time.process_time()
                for _ in range(200):
                    all_three(frozen[count])
                samples[count].append(time.process_time() - started)
        ratio = statistics.median(samples[16]) / statistics.median(samples[8])
        self.assertLessEqual(ratio, 3.0)


if __name__ == "__main__":
    unittest.main()
