"""O4: preregistered 0/1/N component semantics on synthetic records."""
from collections import defaultdict
from itertools import permutations, product
import random
import time
import unittest

from research.r27.k5d_oracle2 import enumerate_components
from research.r27.k5d_reference import evaluate_components


FIELDS = {
    "job_transfer": ("job_id", "transfer_id"),
    "transfer_object": ("transfer_id", "object_id"),
    "object_consumer": ("object_id", "consumer_id"),
}


def word(row, field):
    value = row.get(field)
    return value if type(value) is str and value.strip() and len(value) <= 160 else None


def exact_components(records):
    """Small exact adjudicator: exhaustive triples plus identity components."""
    result = {"status": "COMPONENTS", "chains": [], "holds": [],
              "candidate_bridges": 0, "accepted_bridges": 0,
              "rejected_model_claims": 0, "false_joins": 0}
    unique = {}
    for row in records:
        unique[row["record"]] = dict(row)
    rows = tuple(unique.values())
    bridges = []
    for row in rows:
        required = FIELDS.get(row.get("bridge"))
        if (row.get("kind") == "bridge" and required and
                row.get("provenance_verified") is True and
                word(row, "provenance_id") and
                all(word(row, field) for field in
                    required + ("authority_id", "generation_id"))):
            bridges.append(row)

    # Exact transitive closure over typed identity equality.
    remaining = set(range(len(bridges)))
    components = []
    while remaining:
        component = {remaining.pop()}
        changed = True
        while changed:
            changed = False
            keys = {(field, word(bridges[index], field))
                    for index in component
                    for field in ("job_id", "transfer_id", "object_id", "consumer_id")
                    if word(bridges[index], field)}
            for index in tuple(remaining):
                row_keys = {(field, word(bridges[index], field))
                            for field in ("job_id", "transfer_id", "object_id", "consumer_id")
                            if word(bridges[index], field)}
                if keys & row_keys:
                    remaining.remove(index)
                    component.add(index)
                    changed = True
        components.append([bridges[index] for index in component])

    chains, holds, accepted = [], [], 0
    for component in components:
        reasons = set()
        scopes, generations = defaultdict(set), defaultdict(set)
        for row in component:
            scope = (word(row, "authority_id"), word(row, "generation_id"))
            for field in ("job_id", "transfer_id", "object_id", "consumer_id"):
                value = word(row, field)
                if value:
                    scopes[(field, value)].add(scope)
                    generations[(field, value)].add(scope[1])
        if any(len(values) > 1 for values in scopes.values()):
            reasons.add("BRIDGE_SCOPE_MISMATCH")
        if any(len(values) > 1 for values in generations.values()):
            reasons.add("REUSED_ID_ACROSS_GENERATIONS")

        by_kind = defaultdict(list)
        for row in component:
            by_kind[row["bridge"]].append(row)
        paths = []
        chronology_conflict = False
        for first, second, third in product(by_kind["job_transfer"],
                                            by_kind["transfer_object"],
                                            by_kind["object_consumer"]):
            scope = (word(first, "authority_id"), word(first, "generation_id"))
            if not (word(first, "transfer_id") == word(second, "transfer_id") and
                    word(second, "object_id") == word(third, "object_id") and
                    scope == (word(second, "authority_id"), word(second, "generation_id")) ==
                    (word(third, "authority_id"), word(third, "generation_id"))):
                continue
            if not (first["time"] < second["time"] < third["time"] and
                    first["record"] < second["record"] < third["record"]):
                chronology_conflict = True
                continue
            paths.append((first, second, third))
        if chronology_conflict:
            reasons.add("INVALID_BRIDGE_CHRONOLOGY")
        if len(paths) != 1 or reasons:
            reasons.add("AMBIGUOUS_CHAIN" if len(paths) > 1
                        else "MISSING_EXPLICIT_BRIDGE")
            holds.append({"records": tuple(sorted(row["record"] for row in component)),
                          "reasons": tuple(sorted(reasons))})
            continue

        chain = paths[0]
        scope = (word(chain[0], "authority_id"), word(chain[0], "generation_id"))
        object_id = word(chain[1], "object_id")
        bridge_sources = {word(row, "provenance_id") for row in chain}
        effects, actors = [], []
        for row in rows:
            if (row.get("provenance_verified") is not True or
                    word(row, "provenance_id") in bridge_sources or
                    (word(row, "authority_id"), word(row, "generation_id")) != scope or
                    word(row, "object_id") != object_id):
                continue
            if row.get("kind") == "effect" and word(row, "effect"):
                effects.append((word(row, "provenance_id"), word(row, "effect")))
            if row.get("kind") == "attribution" and word(row, "actor_id"):
                actors.append((word(row, "provenance_id"), word(row, "actor_id")))
        effect_values = {value for _, value in effects}
        actor_values = {value for _, value in actors}
        effect, actor = len(effect_values) == 1, len(actor_values) == 1
        verification = set()
        if len(effect_values) > 1:
            verification.add("CONFLICTING_EFFECT_SOURCES")
        if len(actor_values) > 1:
            verification.add("CONFLICTING_ATTRIBUTION_SOURCES")
        if not effect:
            verification.add("EFFECT_UNVERIFIED")
        if not actor:
            verification.add("ACTOR_UNVERIFIED")
        chains.append(dict(job_id=word(chain[0], "job_id"),
                           transfer_id=word(chain[0], "transfer_id"),
                           object_id=object_id,
                           consumer_id=word(chain[2], "consumer_id"),
                           authority_id=scope[0], generation_id=scope[1],
                           records=tuple(row["record"] for row in chain),
                           effect_verified=effect, actor_verified=actor,
                           reasons=tuple(sorted(verification))))
        accepted += 3

    result.update(chains=sorted(chains, key=lambda row: row["records"]),
                  holds=sorted(holds, key=lambda row: row["records"]),
                  candidate_bridges=len(bridges), accepted_bridges=accepted,
                  rejected_model_claims=sum(row.get("kind") == "model" for row in rows))
    return result


def bridge(relation, record, stamp, authority, generation, **identities):
    row = dict(scenario_id="o4", kind="bridge", bridge=relation,
               record=record, time=stamp, provenance_id=f"source-{record}",
               provenance_verified=True, authority_id=authority,
               generation_id=generation)
    row.update(identities)
    return row


def chain(start, label, authority=None, generation=None):
    authority = authority or f"authority-{label}"
    generation = generation or f"generation-{label}"
    return [
        bridge("job_transfer", start, start * 10, authority, generation,
               job_id=f"job-{label}", transfer_id=f"transfer-{label}"),
        bridge("transfer_object", start + 1, start * 10 + 1, authority, generation,
               transfer_id=f"transfer-{label}", object_id=f"object-{label}"),
        bridge("object_consumer", start + 2, start * 10 + 2, authority, generation,
               object_id=f"object-{label}", consumer_id=f"consumer-{label}"),
    ]


def all_three(rows):
    return evaluate_components(rows), enumerate_components(rows), exact_components(rows)


class O4Components(unittest.TestCase):
    def assert_oracles(self, rows):
        primary, secondary, exact = all_three(rows)
        self.assertEqual(primary, exact)
        self.assertEqual(secondary, exact)
        return exact

    def test_frozen_zero_one_and_n(self):
        zero = [dict(scenario_id="o4", kind="model", record=1, time=1)]
        self.assertEqual(len(self.assert_oracles(zero)["chains"]), 0)
        self.assertEqual(len(self.assert_oracles(chain(1, "a"))["chains"]), 1)
        two = chain(1, "a") + chain(4, "b")
        self.assertEqual(len(self.assert_oracles(two)["chains"]), 2)
        three = two + chain(7, "c")
        self.assertEqual(len(self.assert_oracles(three)["chains"]), 3)

    def test_branch_and_scope_conflicts_hold_locally(self):
        branched = chain(1, "a")
        branched += [
            bridge("transfer_object", 4, 25, "authority-a", "generation-a",
                   transfer_id="transfer-a", object_id="object-alt"),
            bridge("object_consumer", 5, 35, "authority-a", "generation-a",
                   object_id="object-alt", consumer_id="consumer-alt"),
        ]
        result = self.assert_oracles(branched)
        self.assertEqual((len(result["chains"]), len(result["holds"])), (0, 1))

        conflict = chain(1, "x", "authority-x", "generation-x")
        other = chain(4, "y", "authority-y", "generation-y")
        for row in conflict + other:
            if "transfer_id" in row:
                row["transfer_id"] = "transfer-shared"
        result = self.assert_oracles(conflict + other)
        self.assertEqual((len(result["chains"]), len(result["holds"])), (0, 1))

        isolated = chain(1, "a") + chain(4, "b") + conflict + other
        # Renumber the conflict component to preserve unique record identities.
        for offset, row in enumerate(isolated[6:], 7):
            row["record"] = offset
            row["time"] = offset * 10
            row["provenance_id"] = f"source-{offset}"
        result = self.assert_oracles(isolated)
        self.assertEqual((len(result["chains"]), len(result["holds"])), (2, 1))

    def test_generation_effect_and_actor_conflicts(self):
        left = chain(1, "a", "authority-a", "generation-a")
        right = chain(4, "b", "authority-b", "generation-b")
        for row in left + right:
            if "object_id" in row:
                row["object_id"] = "object-shared"
        result = self.assert_oracles(left + right)
        self.assertEqual((len(result["chains"]), len(result["holds"])), (0, 1))

        effects = chain(1, "e") + [
            dict(scenario_id="o4", kind="effect", record=4, time=40,
                 provenance_id="effect-1", provenance_verified=True,
                 authority_id="authority-e", generation_id="generation-e",
                 object_id="object-e", effect="completed"),
            dict(scenario_id="o4", kind="effect", record=5, time=41,
                 provenance_id="effect-2", provenance_verified=True,
                 authority_id="authority-e", generation_id="generation-e",
                 object_id="object-e", effect="failed"),
        ]
        result = self.assert_oracles(effects)
        self.assertEqual(len(result["chains"]), 1)
        self.assertFalse(result["chains"][0]["effect_verified"])

        actors = chain(1, "p") + [
            dict(scenario_id="o4", kind="attribution", record=4, time=40,
                 provenance_id="actor-1", provenance_verified=True,
                 authority_id="authority-p", generation_id="generation-p",
                 object_id="object-p", actor_id="one"),
            dict(scenario_id="o4", kind="attribution", record=5, time=41,
                 provenance_id="actor-2", provenance_verified=True,
                 authority_id="authority-p", generation_id="generation-p",
                 object_id="object-p", actor_id="two"),
        ]
        result = self.assert_oracles(actors)
        self.assertEqual(len(result["chains"]), 1)
        self.assertFalse(result["chains"][0]["actor_verified"])

    def test_all_720_permutations_preserve_two_components(self):
        rows = chain(1, "a") + chain(4, "b")
        expected = exact_components(rows)
        passing = 0
        for order in permutations(rows):
            if (evaluate_components(list(order)) == expected and
                    enumerate_components(list(order)) == expected and
                    exact_components(list(order)) == expected):
                passing += 1
        self.assertEqual(passing, 720)

    def test_2048_seeded_scenarios_match_exact_adjudicator(self):
        rng = random.Random(270104)
        started = time.monotonic()
        for scenario in range(2048):
            count = rng.randrange(4)
            rows = []
            for index in range(count):
                rows.extend(chain(index * 3 + 1, f"{scenario}-{index}"))
            if not rows:
                rows = [dict(scenario_id="o4", kind="model", record=1, time=1)]
            mutation = rng.randrange(7)
            if count >= 2 and mutation == 1:
                for row in rows[:6]:
                    if "transfer_id" in row:
                        row["transfer_id"] = f"shared-transfer-{scenario}"
            elif count >= 2 and mutation == 2:
                for row in rows[:6]:
                    if "object_id" in row:
                        row["object_id"] = f"shared-object-{scenario}"
            elif count >= 1 and mutation == 3:
                next_record = max(row["record"] for row in rows) + 1
                rows.extend([
                    bridge("transfer_object", next_record, 25, "authority-" + f"{scenario}-0",
                           "generation-" + f"{scenario}-0",
                           transfer_id=f"transfer-{scenario}-0",
                           object_id=f"alternate-{scenario}"),
                    bridge("object_consumer", next_record + 1, 35,
                           "authority-" + f"{scenario}-0",
                           "generation-" + f"{scenario}-0",
                           object_id=f"alternate-{scenario}",
                           consumer_id=f"alternate-consumer-{scenario}"),
                ])
            elif count >= 1 and mutation == 4:
                rows[2]["time"] = rows[0]["time"]
            elif count >= 1 and mutation in (5, 6):
                next_record = max(row["record"] for row in rows) + 1
                kind = "effect" if mutation == 5 else "attribution"
                field = "effect" if mutation == 5 else "actor_id"
                for offset, value in enumerate(("one", "two")):
                    rows.append(dict(scenario_id="o4", kind=kind,
                                     record=next_record + offset, time=100 + offset,
                                     provenance_id=f"claim-{scenario}-{offset}",
                                     provenance_verified=True,
                                     authority_id=f"authority-{scenario}-0",
                                     generation_id=f"generation-{scenario}-0",
                                     object_id=f"object-{scenario}-0", **{field: value}))
            self.assert_oracles(rows)
        self.assertLess(time.monotonic() - started, 30.0)


if __name__ == "__main__":
    unittest.main()
