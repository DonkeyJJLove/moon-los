"""O5: preregistered adversarial boundaries for K5D components."""
import copy
import random
import time
import unittest

from research.r27.k5d_oracle2 import enumerate_components
from research.r27.k5d_reference import evaluate_components
from test_k5d_o4_components import exact_components


def global_hold(reason):
    return {"status": "HOLD", "chains": [],
            "holds": [{"records": (), "reasons": (reason,)}],
            "candidate_bridges": 0, "accepted_bridges": 0,
            "rejected_model_claims": 0, "false_joins": 0}


def exact_o5(records):
    """Harden the exhaustive O4 arbiter at the record/scenario boundary."""
    if type(records) is not list or not 1 <= len(records) <= 256:
        return global_hold("INVALID_SCENARIO")
    unique = {}
    for row in records:
        if type(row) is not dict:
            return global_hold("MALFORMED_RECORD")
        number, stamp = row.get("record"), row.get("time")
        if (type(number) is not int or type(number) is bool or number <= 0 or
                type(stamp) is not int or type(stamp) is bool or stamp < 0):
            return global_hold("MALFORMED_RECORD")
        if number in unique and unique[number] != row:
            return global_hold("CONFLICTING_RECORD_ID")
        unique[number] = copy.deepcopy(row)
    scenarios = {row.get("scenario_id") for row in unique.values()}
    if (None in scenarios or len(scenarios) != 1 or
            any(type(value) is not str or not value.strip() or len(value) > 160
                for value in scenarios)):
        return global_hold("MIXED_SCENARIO")
    return exact_components(list(unique.values()))


def bridge(relation, record, stamp, authority, generation, **identities):
    row = dict(scenario_id="o5", kind="bridge", bridge=relation,
               record=record, time=stamp, provenance_id=f"source-{record}",
               provenance_verified=True, authority_id=authority,
               generation_id=generation)
    row.update(identities)
    return row


def chain(index, label):
    base = index * 100 + 1
    authority, generation = f"authority-{label}", f"generation-{label}"
    return [
        bridge("job_transfer", base, base * 10, authority, generation,
               job_id=f"job-{label}", transfer_id=f"transfer-{label}"),
        bridge("transfer_object", base + 20, base * 10 + 20,
               authority, generation, transfer_id=f"transfer-{label}",
               object_id=f"object-{label}"),
        bridge("object_consumer", base + 30, base * 10 + 30,
               authority, generation, object_id=f"object-{label}",
               consumer_id=f"consumer-{label}"),
    ]


def typed_collision(count=4):
    rows = []
    fields = ("job_id", "transfer_id", "object_id", "consumer_id")
    for index in range(count):
        part = chain(index, f"typed-{index}")
        field = fields[index % len(fields)]
        for row in part:
            if field in row:
                row[field] = "same-text-different-type"
        rows.extend(part)
    return rows


def overlapping_component(index=0, label="overlap"):
    rows = chain(index, label)
    first = copy.deepcopy(rows[0])
    first["record"] += 1
    first["time"] += 1
    first["job_id"] += "-alternative"
    first["provenance_id"] += "-alternative"
    rows.append(first)
    return rows


def all_three(rows):
    return evaluate_components(rows), enumerate_components(rows), exact_o5(rows)


def generated_cases(seed=270105, total=4096):
    rng = random.Random(seed)
    for scenario in range(total):
        count = rng.randrange(7)
        rows = []
        for index in range(count):
            rows.extend(chain(index, f"{scenario}-{index}"))
        if not rows:
            rows = [dict(scenario_id="o5", kind="model", record=1, time=1)]
        mutation = rng.randrange(7)
        if count >= 4 and mutation == 0:
            fields = ("job_id", "transfer_id", "object_id", "consumer_id")
            for index in range(4):
                field = fields[index]
                for row in rows[index * 3:index * 3 + 3]:
                    if field in row:
                        row[field] = f"typed-collision-{scenario}"
        elif mutation == 1:
            rows.append(copy.deepcopy(rows[rng.randrange(len(rows))]))
        elif mutation == 2:
            duplicate = copy.deepcopy(rows[0])
            duplicate["time"] += 1
            rows.append(duplicate)
        elif count >= 1 and mutation == 3:
            extra = copy.deepcopy(rows[0])
            extra["record"] += 1
            extra["time"] += 1
            extra["job_id"] += "-alternative"
            extra["provenance_id"] += "-alternative"
            rows.append(extra)
        elif count >= 1 and mutation == 4:
            rows[2]["time"] = rows[0]["time"]
        elif count >= 1 and mutation == 5:
            bad = overlapping_component(count, f"{scenario}-conflict")
            rows.extend(bad)
        rng.shuffle(rows)
        yield rows


class O5Adversarial(unittest.TestCase):
    def assert_oracles(self, rows):
        primary, secondary, exact = all_three(rows)
        self.assertEqual(primary, exact)
        self.assertEqual(secondary, exact)
        return exact

    def test_typed_text_collisions_do_not_join(self):
        result = self.assert_oracles(typed_collision())
        self.assertEqual((len(result["chains"]), len(result["holds"])), (4, 0))
        self.assertEqual(result["false_joins"], 0)

    def test_duplicate_and_conflicting_record_ids(self):
        rows = chain(0, "duplicate")
        expected = self.assert_oracles(rows)
        self.assertEqual(self.assert_oracles(rows + [copy.deepcopy(rows[1])]), expected)
        conflicting = copy.deepcopy(rows[1])
        conflicting["time"] += 1
        result = self.assert_oracles(rows + [conflicting])
        self.assertEqual(result, global_hold("CONFLICTING_RECORD_ID"))

    def test_overlap_is_local_hold_and_four_good_survive(self):
        overlap = overlapping_component(4)
        result = self.assert_oracles(overlap)
        self.assertEqual((len(result["chains"]), len(result["holds"])), (0, 1))
        good = sum((chain(index, f"good-{index}") for index in range(4)), [])
        result = self.assert_oracles(good + overlap)
        self.assertEqual((len(result["chains"]), len(result["holds"])), (4, 1))

    def test_1024_n4_permutations_are_stable(self):
        rows = sum((chain(index, f"p-{index}") for index in range(4)), [])
        expected = exact_o5(rows)
        rng = random.Random(270105)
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
            self.assert_oracles(rows)
        self.assertLess(time.monotonic() - started, 45.0)


if __name__ == "__main__":
    unittest.main()
