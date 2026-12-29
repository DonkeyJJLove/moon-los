"""O6: preregistered canonical identifier boundaries for K5D components."""
import copy
import random
import time
import unicodedata
import unittest

from research.r27.k5d_oracle2 import enumerate_components
from research.r27.k5d_reference import evaluate_components
from test_k5d_o4_components import exact_components
from test_k5d_o5_adversarial import chain, global_hold


IDENTITIES = ("job_id", "transfer_id", "object_id", "consumer_id")
BOUND = ("scenario_id", "provenance_id", "authority_id", "generation_id") + IDENTITIES
REQUIRED = {
    "job_transfer": ("job_id", "transfer_id"),
    "transfer_object": ("transfer_id", "object_id"),
    "object_consumer": ("object_id", "consumer_id"),
}


def canonical(value):
    return (type(value) is str and 0 < len(value) <= 160 and
            value == value.strip() and unicodedata.normalize("NFC", value) == value and
            not any(unicodedata.category(char) == "Cc" for char in value))


def exact_o6(records):
    """Independent boundary arbiter followed by the exhaustive O4 join."""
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
    rows = list(unique.values())
    scenarios = {row.get("scenario_id") for row in rows}
    if len(scenarios) != 1 or not canonical(next(iter(scenarios))):
        return global_hold("MIXED_SCENARIO")
    for row in rows:
        if row.get("kind") != "bridge":
            continue
        if any(field in row and not canonical(row[field]) for field in BOUND):
            return global_hold("NONCANONICAL_IDENTIFIER")
        required = REQUIRED.get(row.get("bridge"))
        if required and any(type(row.get(field)) is str and row[field].strip()
                            for field in IDENTITIES if field not in required):
            return global_hold("UNEXPECTED_IDENTITY_FIELD")
    return exact_components(rows)


def all_three(rows):
    return evaluate_components(rows), enumerate_components(rows), exact_o6(rows)


def replace_shared(rows, field, values):
    changed = 0
    for row in rows:
        if field in row:
            row[field] = values[min(changed, len(values) - 1)]
            changed += 1
    return rows


def generated_cases(seed=270106, total=4096):
    rng = random.Random(seed)
    for scenario in range(total):
        count = rng.randrange(7)
        rows = sum((chain(index, f"o6-{scenario}-{index}")
                    for index in range(count)), [])
        if not rows:
            rows = [dict(scenario_id="o5", kind="model", record=1, time=1)]
            yield rows
            continue
        mutation = rng.randrange(9)
        if mutation == 1:
            rows[0]["job_id"] = " job-dirty "
        elif mutation == 2:
            dirty = unicodedata.normalize("NFD", "obiekt-é")
            replace_shared(rows[:3], "object_id", [dirty, dirty])
        elif mutation == 3:
            rows[0]["provenance_id"] += "\u0007"
        elif mutation == 4:
            rows[0]["consumer_id"] = "unexpected-consumer"
        elif mutation == 5:
            replace_shared(rows[:3], "transfer_id", ["Transfer-X", "transfer-x"])
        elif mutation == 6:
            replace_shared(rows[:3], "object_id", ["object-a", "оbject-a"])
        elif mutation == 7:
            rows.append(copy.deepcopy(rows[rng.randrange(len(rows))]))
        elif mutation == 8:
            for row in rows[:3]:
                for field in IDENTITIES:
                    if field in row:
                        row[field] += "-zażółć"
        rng.shuffle(rows)
        yield rows


class O6CanonicalIdentifiers(unittest.TestCase):
    def assert_oracles(self, rows):
        primary, secondary, exact = all_three(rows)
        self.assertEqual(primary, exact)
        self.assertEqual(secondary, exact)
        return exact

    def test_whitespace_and_control_fail_closed(self):
        for field, value in (("job_id", " job "),
                             ("provenance_id", "source\tbad")):
            rows = chain(0, "dirty")
            rows[0][field] = value
            self.assertEqual(self.assert_oracles(rows),
                             global_hold("NONCANONICAL_IDENTIFIER"))

    def test_nfc_unicode_is_accepted(self):
        rows = chain(0, "zażółć-gęślą")
        result = self.assert_oracles(rows)
        self.assertEqual((len(result["chains"]), len(result["holds"])), (1, 0))

    def test_nfd_fails_closed_without_repair(self):
        rows = chain(0, "nfd")
        dirty = unicodedata.normalize("NFD", "obiekt-é")
        replace_shared(rows, "object_id", [dirty, dirty])
        self.assertEqual(self.assert_oracles(rows),
                         global_hold("NONCANONICAL_IDENTIFIER"))

    def test_case_variants_and_homoglyphs_never_join(self):
        rows = replace_shared(chain(0, "case"), "transfer_id",
                              ["Transfer-X", "transfer-x"])
        self.assertEqual(len(self.assert_oracles(rows)["chains"]), 0)
        rows = replace_shared(chain(0, "glyph"), "object_id",
                              ["object-a", "оbject-a"])
        self.assertEqual(len(self.assert_oracles(rows)["chains"]), 0)

    def test_unexpected_identity_field_is_global_hold(self):
        rows = chain(0, "extra")
        rows[0]["consumer_id"] = "consumer-extra"
        self.assertEqual(self.assert_oracles(rows),
                         global_hold("UNEXPECTED_IDENTITY_FIELD"))

    def test_1024_n4_permutations_are_stable(self):
        rows = sum((chain(index, f"o6-p-{index}") for index in range(4)), [])
        expected = exact_o6(rows)
        rng = random.Random(270106)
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
