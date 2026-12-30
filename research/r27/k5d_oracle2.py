"""Second K5D oracle: an independent relational join over synthetic rows."""
from collections import defaultdict
import unicodedata


REQUIRED = {
    "job_transfer": ("job_id", "transfer_id"),
    "transfer_object": ("transfer_id", "object_id"),
    "object_consumer": ("object_id", "consumer_id"),
}
IDENTITIES = ("job_id", "transfer_id", "object_id", "consumer_id")
BOUND_IDENTIFIERS = ("scenario_id", "session_id", "provenance_id", "authority_id",
                      "generation_id") + IDENTITIES
CANDIDATE_BUDGET = 65_536


def _word(row, name):
    value = row.get(name)
    if (not isinstance(value, str) or not value or len(value) > 160 or
            value != value.strip() or unicodedata.normalize("NFC", value) != value or
            any(unicodedata.category(char) == "Cc" for char in value)):
        return None
    return value


def _boundary_error(rows):
    for row in rows:
        if row.get("kind") != "bridge":
            continue
        for field in BOUND_IDENTIFIERS:
            if field in row and _word(row, field) is None:
                return "NONCANONICAL_IDENTIFIER"
        required = REQUIRED.get(row.get("bridge"))
        if required and any(isinstance(row.get(field), str) and row[field].strip()
                            for field in IDENTITIES if field not in required):
            return "UNEXPECTED_IDENTITY_FIELD"
    return None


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
    error = _boundary_error(rows)
    if error:
        return _hold(error.lower().replace("_", "-"))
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


def _component_indexes(rows):
    parent = list(range(len(rows)))

    def root(index):
        if parent[index] != index:
            parent[index] = root(parent[index])
        return parent[index]

    owners = {}
    for index, row in enumerate(rows):
        for field in ("job_id", "transfer_id", "object_id", "consumer_id"):
            value = _word(row, field)
            if not value:
                continue
            key = (field, value)
            if key in owners:
                left, right = root(index), root(owners[key])
                if left != right:
                    parent[right] = left
            else:
                owners[key] = index
    result = defaultdict(list)
    for index, row in enumerate(rows):
        result[root(index)].append(row)
    return tuple(result.values())


def enumerate_components(records):
    """Set-oriented multi-component oracle; does not import the reference."""
    result = {"status": "COMPONENTS", "chains": [], "holds": [],
              "candidate_bridges": 0, "accepted_bridges": 0,
              "rejected_model_claims": 0, "false_joins": 0}
    if not isinstance(records, list) or not 1 <= len(records) <= 256:
        result.update(status="HOLD", holds=[{"records": (),
                                             "reasons": ("INVALID_SCENARIO",)}])
        return result
    unique = {}
    for row in records:
        if not isinstance(row, dict):
            result.update(status="HOLD", holds=[{"records": (),
                                                 "reasons": ("MALFORMED_RECORD",)}])
            return result
        number, stamp = row.get("record"), row.get("time")
        if (not isinstance(number, int) or isinstance(number, bool) or number <= 0 or
                not isinstance(stamp, int) or isinstance(stamp, bool) or stamp < 0):
            result.update(status="HOLD", holds=[{"records": (),
                                                 "reasons": ("MALFORMED_RECORD",)}])
            return result
        if number in unique and unique[number] != row:
            result.update(status="HOLD", holds=[{"records": (),
                                                 "reasons": ("CONFLICTING_RECORD_ID",)}])
            return result
        unique[number] = dict(row)
    rows = tuple(unique.values())
    error = _boundary_error(rows)
    if error:
        result.update(status="HOLD", holds=[{"records": (),
                                             "reasons": (error,)}])
        return result
    scenarios = {_word(row, "scenario_id") for row in rows}
    if None in scenarios or len(scenarios) != 1:
        result.update(status="HOLD", holds=[{"records": (),
                                             "reasons": ("MIXED_SCENARIO",)}])
        return result

    bridge_rows = []
    for row in rows:
        relation = row.get("bridge")
        fields = REQUIRED.get(relation)
        if (row.get("kind") != "bridge" or fields is None or
                row.get("provenance_verified") is not True or
                not _word(row, "provenance_id")):
            continue
        if all(_word(row, field) for field in
               fields + ("authority_id", "generation_id")):
            bridge_rows.append(row)

    chains, holds, accepted = [], [], 0
    for component in _component_indexes(bridge_rows):
        reasons = set()
        identity_scopes = defaultdict(set)
        identity_generations = defaultdict(set)
        for row in component:
            scope = (_word(row, "authority_id"), _word(row, "generation_id"))
            for field in ("job_id", "transfer_id", "object_id", "consumer_id"):
                value = _word(row, field)
                if value:
                    identity_scopes[(field, value)].add(scope)
                    identity_generations[(field, value)].add(scope[1])
        if any(len(values) > 1 for values in identity_scopes.values()):
            reasons.add("BRIDGE_SCOPE_MISMATCH")
        if any(len(values) > 1 for values in identity_generations.values()):
            reasons.add("REUSED_ID_ACROSS_GENERATIONS")

        relations = defaultdict(list)
        for row in component:
            relations[row.get("bridge")].append(row)
        # Independently normalize the budget by the cardinality of the full
        # typed join.  Multiplicities are counted without constructing tuples.
        left_counts = defaultdict(int)
        right_counts = defaultdict(int)
        for row in relations["job_transfer"]:
            scope = (_word(row, "authority_id"), _word(row, "generation_id"))
            left_counts[(scope, _word(row, "transfer_id"))] += 1
        for row in relations["object_consumer"]:
            scope = (_word(row, "authority_id"), _word(row, "generation_id"))
            right_counts[(scope, _word(row, "object_id"))] += 1
        candidate_count = sum(
            left_counts[((_word(row, "authority_id"),
                          _word(row, "generation_id")),
                         _word(row, "transfer_id"))] *
            right_counts[((_word(row, "authority_id"),
                           _word(row, "generation_id")),
                          _word(row, "object_id"))]
            for row in relations["transfer_object"])
        if candidate_count > CANDIDATE_BUDGET:
            reasons.add("CANDIDATE_BUDGET_EXCEEDED")
            holds.append({"records": tuple(sorted(row["record"] for row in component)),
                          "reasons": tuple(sorted(reasons))})
            continue
        found = set()
        chronology_conflict = False
        source_by_signature = {}
        left_rows = defaultdict(list)
        right_rows = defaultdict(list)
        for row in relations["job_transfer"]:
            scope = (_word(row, "authority_id"), _word(row, "generation_id"))
            left_rows[(scope, _word(row, "transfer_id"))].append(row)
        for row in relations["object_consumer"]:
            scope = (_word(row, "authority_id"), _word(row, "generation_id"))
            right_rows[(scope, _word(row, "object_id"))].append(row)
        for second in relations["transfer_object"]:
            scope = (_word(second, "authority_id"), _word(second, "generation_id"))
            for first in left_rows[(scope, _word(second, "transfer_id"))]:
                for third in right_rows[(scope, _word(second, "object_id"))]:
                    if not (first["time"] < second["time"] < third["time"] and
                            first["record"] < second["record"] < third["record"]):
                        chronology_conflict = True
                        continue
                    signature = (_word(first, "job_id"), _word(first, "transfer_id"),
                                 _word(second, "object_id"), _word(third, "consumer_id"),
                                 scope[0], scope[1],
                                 (first["record"], second["record"], third["record"]))
                    found.add(signature)
                    source_by_signature[signature] = (first, second, third)
        if chronology_conflict:
            reasons.add("INVALID_BRIDGE_CHRONOLOGY")
        if len(found) != 1 or reasons:
            reasons.add("AMBIGUOUS_CHAIN" if len(found) > 1
                        else "MISSING_EXPLICIT_BRIDGE")
            holds.append({"records": tuple(sorted(row["record"] for row in component)),
                          "reasons": tuple(sorted(reasons))})
            continue

        signature = next(iter(found))
        chain_rows = source_by_signature[signature]
        bridge_sources = {_word(row, "provenance_id") for row in chain_rows}
        object_id, scope = signature[2], (signature[4], signature[5])
        sessions = {_word(row, "session_id") for row in chain_rows}
        legacy_session = sessions == {None}
        session = next(iter(sessions)) if len(sessions) == 1 and None not in sessions else None
        last_time = max(row["time"] for row in chain_rows)
        last_record = max(row["record"] for row in chain_rows)
        effects, actors = [], []
        verification_reasons = set()
        for row in rows:
            source = _word(row, "provenance_id")
            row_scope = (_word(row, "authority_id"), _word(row, "generation_id"))
            if (row.get("provenance_verified") is not True or not source or
                    source in bridge_sources or row_scope != scope or
                    _word(row, "object_id") != object_id):
                continue
            if row.get("kind") not in ("effect", "attribution"):
                continue
            prefix = "EFFECT" if row.get("kind") == "effect" else "ATTRIBUTION"
            if session is None and not legacy_session:
                verification_reasons.add(prefix + "_SESSION_UNBOUND")
                continue
            if not legacy_session and _word(row, "session_id") != session:
                verification_reasons.add(prefix + "_SESSION_MISMATCH")
                continue
            if not legacy_session and (row["time"] <= last_time or row["record"] <= last_record):
                verification_reasons.add(prefix + "_CHRONOLOGY_INVALID")
                continue
            if row.get("kind") == "effect" and _word(row, "effect"):
                effects.append((source, _word(row, "effect")))
            if row.get("kind") == "attribution" and _word(row, "actor_id"):
                actors.append((source, _word(row, "actor_id")))
        effect_values = {value for _, value in effects}
        actor_values = {value for _, value in actors}
        effect = len(effect_values) == 1
        actor = len(actor_values) == 1
        if len(effect_values) > 1:
            verification_reasons.add("CONFLICTING_EFFECT_SOURCES")
        if len(actor_values) > 1:
            verification_reasons.add("CONFLICTING_ATTRIBUTION_SOURCES")
        if not effect:
            verification_reasons.add("EFFECT_UNVERIFIED")
        if not actor:
            verification_reasons.add("ACTOR_UNVERIFIED")
        compact = dict(job_id=signature[0], transfer_id=signature[1],
                       object_id=signature[2], consumer_id=signature[3],
                       authority_id=signature[4], generation_id=signature[5],
                       records=signature[6], effect_verified=effect,
                       actor_verified=actor,
                       reasons=tuple(sorted(verification_reasons)))
        if session is not None and not legacy_session:
            compact["session_id"] = session
        chains.append(compact)
        accepted += 3

    result.update(chains=sorted(chains, key=lambda row: row["records"]),
                  holds=sorted(holds, key=lambda row: row["records"]),
                  candidate_bridges=len(bridge_rows), accepted_bridges=accepted,
                  rejected_model_claims=sum(row.get("kind") == "model" for row in rows))
    return result
