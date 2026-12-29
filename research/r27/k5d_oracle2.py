"""Second K5D oracle: an independent relational join over synthetic rows."""
from collections import defaultdict


REQUIRED = {
    "job_transfer": ("job_id", "transfer_id"),
    "transfer_object": ("transfer_id", "object_id"),
    "object_consumer": ("object_id", "consumer_id"),
}


def _word(row, name):
    value = row.get(name)
    return value if isinstance(value, str) and value.strip() and len(value) <= 160 else None


def _hold(reason):
    return {"decision": "HOLD", "chains": (), "effect": False,
            "actor": False, "reason": reason}


def enumerate_chains(records):
    """Return canonical chain signatures without using the primary reference."""
    if not isinstance(records, list) or not 1 <= len(records) <= 256:
        return _hold("invalid-scenario")

    unique = {}
    for row in records:
        if not isinstance(row, dict):
            return _hold("malformed")
        number, stamp = row.get("record"), row.get("time")
        if (not isinstance(number, int) or isinstance(number, bool) or number <= 0 or
                not isinstance(stamp, int) or isinstance(stamp, bool) or stamp < 0):
            return _hold("malformed")
        if number in unique and unique[number] != row:
            return _hold("record-conflict")
        unique[number] = dict(row)
    rows = tuple(unique.values())
    scenarios = {_word(row, "scenario_id") for row in rows}
    if None in scenarios or len(scenarios) != 1:
        return _hold("scenario-conflict")

    relations = defaultdict(list)
    for row in rows:
        relation = row.get("bridge")
        fields = REQUIRED.get(relation)
        if (row.get("kind") != "bridge" or fields is None or
                row.get("provenance_verified") is not True or
                not _word(row, "provenance_id")):
            continue
        names = fields + ("authority_id", "generation_id")
        values = tuple(_word(row, field) for field in names)
        if all(values):
            relations[relation].append((values, row["time"], row["record"], row))

    # One identity cannot silently move between generations.
    generations = defaultdict(set)
    for entries in relations.values():
        for _, _, _, row in entries:
            generation = _word(row, "generation_id")
            for name in ("job_id", "transfer_id", "object_id"):
                value = _word(row, name)
                if value:
                    generations[(name, value)].add(generation)
    if any(len(values) > 1 for values in generations.values()):
        return _hold("generation-reuse")

    # A shared identity under two scopes is a conflict even if another path
    # might otherwise look complete.
    for left, right, shared in (("job_transfer", "transfer_object", "transfer_id"),
                                ("transfer_object", "object_consumer", "object_id")):
        for _, _, _, a in relations[left]:
            for _, _, _, b in relations[right]:
                if (_word(a, shared) == _word(b, shared) and
                        (_word(a, "authority_id"), _word(a, "generation_id")) !=
                        (_word(b, "authority_id"), _word(b, "generation_id"))):
                    return _hold("scope-conflict")

    joined = set()
    for _, t1, r1, first in relations["job_transfer"]:
        for _, t2, r2, second in relations["transfer_object"]:
            scope = (_word(first, "authority_id"), _word(first, "generation_id"))
            if (_word(first, "transfer_id") != _word(second, "transfer_id") or
                    scope != (_word(second, "authority_id"), _word(second, "generation_id"))):
                continue
            for _, t3, r3, third in relations["object_consumer"]:
                if (_word(second, "object_id") != _word(third, "object_id") or
                        scope != (_word(third, "authority_id"), _word(third, "generation_id"))):
                    continue
                if not (t1 < t2 < t3 and r1 < r2 < r3):
                    continue
                joined.add((_word(first, "job_id"), _word(first, "transfer_id"),
                            _word(second, "object_id"), _word(third, "consumer_id"),
                            scope[0], scope[1], (r1, r2, r3)))

    if len(joined) != 1:
        return _hold("missing-or-ambiguous")
    return {"decision": "LOCAL_CHAIN_HOLD", "chains": tuple(sorted(joined)),
            "effect": False, "actor": False, "reason": "local-only"}
