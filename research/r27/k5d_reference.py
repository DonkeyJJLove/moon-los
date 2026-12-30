"""Independent K5D synthetic reference; no production, host or model imports."""
from itertools import product
import unicodedata


BRIDGES = {
    "job_transfer": ("job_id", "transfer_id"),
    "transfer_object": ("transfer_id", "object_id"),
    "object_consumer": ("object_id", "consumer_id"),
}
SCOPE = ("authority_id", "generation_id")
IDENTITIES = ("job_id", "transfer_id", "object_id", "consumer_id")
BOUND_IDENTIFIERS = ("scenario_id", "session_id", "provenance_id") + SCOPE + IDENTITIES
CANDIDATE_BUDGET = 65_536


def _text(row, key):
    value = row.get(key)
    if (type(value) is not str or not value or len(value) > 160 or
            value != value.strip() or unicodedata.normalize("NFC", value) != value or
            any(unicodedata.category(char) == "Cc" for char in value)):
        return None
    return value


def _boundary_error(rows):
    """Reject dirty bridge identity rather than silently repairing or joining it."""
    for row in rows:
        if row.get("kind") != "bridge":
            continue
        for field in BOUND_IDENTIFIERS:
            if field in row and _text(row, field) is None:
                return "NONCANONICAL_IDENTIFIER"
        required = BRIDGES.get(row.get("bridge"))
        if required and any(type(row.get(field)) is str and row[field].strip()
                            for field in IDENTITIES if field not in required):
            return "UNEXPECTED_IDENTITY_FIELD"
    return None


def _result(status="HOLD", reasons=(), **values):
    result = dict(
        status=status,
        chains=[],
        candidate_bridges=0,
        accepted_bridges=0,
        effect_verified=False,
        actor_verified=False,
        rejected_model_claims=0,
        false_joins=0,
        reasons=sorted(set(reasons)),
    )
    result.update(values)
    return result


def _deduplicate(records):
    by_record = {}
    for row in records:
        if type(row) is not dict:
            return None, "MALFORMED_RECORD"
        record, stamp = row.get("record"), row.get("time")
        if type(record) is not int or type(record) is bool or record <= 0:
            return None, "MALFORMED_RECORD"
        if type(stamp) is not int or type(stamp) is bool or stamp < 0:
            return None, "MALFORMED_RECORD"
        old = by_record.get(record)
        if old is not None and old != row:
            return None, "CONFLICTING_RECORD_ID"
        by_record[record] = dict(row)
    return list(by_record.values()), None


def _scope(row):
    values = tuple(_text(row, key) for key in SCOPE)
    return values if all(values) else None


def _bridge_rows(rows):
    accepted, reasons = [], set()
    for row in rows:
        if row.get("kind") != "bridge":
            continue
        bridge = row.get("bridge")
        required = BRIDGES.get(bridge)
        if required is None:
            reasons.add("UNSUPPORTED_BRIDGE")
            continue
        if row.get("provenance_verified") is not True or not _text(row, "provenance_id"):
            reasons.add("UNVERIFIED_PROVENANCE")
            continue
        if _scope(row) is None or not all(_text(row, key) for key in required):
            reasons.add("MISSING_REQUIRED_ID")
            continue
        accepted.append(row)
    return accepted, reasons


def _matching_scope(left, right, shared):
    return _text(left, shared) == _text(right, shared) and _scope(left) == _scope(right)


def _effect_and_actor(rows, chain):
    reasons = set()
    bridge_sources = {_text(row, "provenance_id") for row in chain}
    scope = _scope(chain[0])
    object_id = _text(chain[1], "object_id")
    sessions = {_text(row, "session_id") for row in chain}
    legacy_session = sessions == {None}
    session = next(iter(sessions)) if len(sessions) == 1 and None not in sessions else None
    last_time = max(row["time"] for row in chain)
    last_record = max(row["record"] for row in chain)

    effects = []
    actors = []
    for row in rows:
        if row.get("provenance_verified") is not True:
            continue
        source = _text(row, "provenance_id")
        if not source or source in bridge_sources or _scope(row) != scope:
            continue
        if row.get("kind") not in ("effect", "attribution") or _text(row, "object_id") != object_id:
            continue
        prefix = "EFFECT" if row.get("kind") == "effect" else "ATTRIBUTION"
        if session is None and not legacy_session:
            reasons.add(prefix + "_SESSION_UNBOUND")
            continue
        if not legacy_session and _text(row, "session_id") != session:
            reasons.add(prefix + "_SESSION_MISMATCH")
            continue
        if not legacy_session and (row["time"] <= last_time or row["record"] <= last_record):
            reasons.add(prefix + "_CHRONOLOGY_INVALID")
            continue
        if row.get("kind") == "effect":
            value = _text(row, "effect")
            if value:
                effects.append((source, value))
        else:
            value = _text(row, "actor_id")
            if value:
                actors.append((source, value))

    effect_values = {value for _, value in effects}
    actor_values = {value for _, value in actors}
    effect_verified = len(effect_values) == 1 and len({source for source, _ in effects}) >= 1
    actor_verified = len(actor_values) == 1 and len({source for source, _ in actors}) >= 1
    if len(effect_values) > 1:
        reasons.add("CONFLICTING_EFFECT_SOURCES")
        effect_verified = False
    if len(actor_values) > 1:
        reasons.add("CONFLICTING_ATTRIBUTION_SOURCES")
        actor_verified = False
    if not effect_verified:
        reasons.add("EFFECT_UNVERIFIED")
    if not actor_verified:
        reasons.add("ACTOR_UNVERIFIED")
    return effect_verified, actor_verified, reasons


def evaluate_scenario(records):
    """Evaluate one frozen scenario without inferring absent identity bridges."""
    if type(records) is not list or not 1 <= len(records) <= 256:
        return _result(reasons=("INVALID_SCENARIO",))
    rows, error = _deduplicate(records)
    if error:
        return _result(reasons=(error,))
    error = _boundary_error(rows)
    if error:
        return _result(reasons=(error,))
    scenarios = {_text(row, "scenario_id") for row in rows}
    if None in scenarios or len(scenarios) != 1:
        return _result(reasons=("MIXED_SCENARIO",))

    rejected_models = sum(row.get("kind") == "model" for row in rows)
    bridges, reasons = _bridge_rows(rows)
    counts = {kind: [row for row in bridges if row.get("bridge") == kind] for kind in BRIDGES}

    # A shared identity with a different scope is an explicit conflict, not a
    # candidate for temporal or textual repair.
    for left, right, shared in (("job_transfer", "transfer_object", "transfer_id"),
                                ("transfer_object", "object_consumer", "object_id")):
        for a, b in product(counts[left], counts[right]):
            if _text(a, shared) == _text(b, shared) and _scope(a) != _scope(b):
                reasons.add("BRIDGE_SCOPE_MISMATCH")
    if "BRIDGE_SCOPE_MISMATCH" in reasons:
        return _result(reasons=reasons, candidate_bridges=len(bridges),
                       rejected_model_claims=rejected_models)

    generations = {}
    for row in bridges:
        generation = _text(row, "generation_id")
        for field in ("job_id", "transfer_id", "object_id"):
            value = _text(row, field)
            if value:
                generations.setdefault((field, value), set()).add(generation)
    if any(len(values) > 1 for values in generations.values()):
        reasons.add("REUSED_ID_ACROSS_GENERATIONS")
        return _result(reasons=reasons, candidate_bridges=len(bridges),
                       rejected_model_claims=rejected_models)

    chains = []
    chronology_conflict = False
    for first, second, third in product(counts["job_transfer"],
                                        counts["transfer_object"],
                                        counts["object_consumer"]):
        if not (_matching_scope(first, second, "transfer_id") and
                _matching_scope(second, third, "object_id")):
            continue
        if not (first["time"] < second["time"] < third["time"] and
                first["record"] < second["record"] < third["record"]):
            chronology_conflict = True
            continue
        chains.append((first, second, third))
    if chronology_conflict:
        reasons.add("INVALID_BRIDGE_CHRONOLOGY")
    if len(chains) != 1:
        reasons.add("AMBIGUOUS_CHAIN" if len(chains) > 1 else "MISSING_EXPLICIT_BRIDGE")
        return _result(reasons=reasons, candidate_bridges=len(bridges),
                       rejected_model_claims=rejected_models)

    chain = chains[0]
    effect, actor, verification_reasons = _effect_and_actor(rows, chain)
    reasons.update(verification_reasons)
    compact = dict(
        job_id=_text(chain[0], "job_id"),
        transfer_id=_text(chain[0], "transfer_id"),
        object_id=_text(chain[1], "object_id"),
        consumer_id=_text(chain[2], "consumer_id"),
        authority_id=_scope(chain[0])[0],
        generation_id=_scope(chain[0])[1],
        records=tuple(row["record"] for row in chain),
    )
    status = "VERIFIED_EFFECT_HOLD" if effect else "LOCAL_CHAIN_HOLD"
    return _result(status=status, reasons=reasons, chains=[compact],
                   candidate_bridges=len(bridges), accepted_bridges=3,
                   effect_verified=effect, actor_verified=actor,
                   rejected_model_claims=rejected_models)


def _bridge_components(bridges):
    """Partition bridges by shared, typed identity without crossing fields."""
    parent = list(range(len(bridges)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left, right):
        left, right = find(left), find(right)
        if left != right:
            parent[right] = left

    seen = {}
    for index, row in enumerate(bridges):
        for field in ("job_id", "transfer_id", "object_id", "consumer_id"):
            value = _text(row, field)
            if not value:
                continue
            key = (field, value)
            if key in seen:
                union(index, seen[key])
            else:
                seen[key] = index
    grouped = {}
    for index, row in enumerate(bridges):
        grouped.setdefault(find(index), []).append(row)
    return list(grouped.values())


def evaluate_components(records):
    """Evaluate independent identity components while preserving local HOLD."""
    empty = dict(status="COMPONENTS", chains=[], holds=[], candidate_bridges=0,
                 accepted_bridges=0, rejected_model_claims=0, false_joins=0)
    if type(records) is not list or not 1 <= len(records) <= 256:
        empty["status"] = "HOLD"
        empty["holds"] = [{"records": (), "reasons": ("INVALID_SCENARIO",)}]
        return empty
    rows, error = _deduplicate(records)
    if error:
        empty["status"] = "HOLD"
        empty["holds"] = [{"records": (), "reasons": (error,)}]
        return empty
    error = _boundary_error(rows)
    if error:
        empty["status"] = "HOLD"
        empty["holds"] = [{"records": (), "reasons": (error,)}]
        return empty
    scenarios = {_text(row, "scenario_id") for row in rows}
    if None in scenarios or len(scenarios) != 1:
        empty["status"] = "HOLD"
        empty["holds"] = [{"records": (), "reasons": ("MIXED_SCENARIO",)}]
        return empty

    rejected_models = sum(row.get("kind") == "model" for row in rows)
    bridges, global_reasons = _bridge_rows(rows)
    chains, holds = [], []
    accepted = 0
    for component in _bridge_components(bridges):
        reasons = set(global_reasons)
        scopes_by_identity = {}
        generations_by_identity = {}
        for row in component:
            for field in ("job_id", "transfer_id", "object_id", "consumer_id"):
                value = _text(row, field)
                if value:
                    key = (field, value)
                    scopes_by_identity.setdefault(key, set()).add(_scope(row))
                    generations_by_identity.setdefault(key, set()).add(
                        _text(row, "generation_id"))
        if any(len(values) > 1 for values in scopes_by_identity.values()):
            reasons.add("BRIDGE_SCOPE_MISMATCH")
        if any(len(values) > 1 for values in generations_by_identity.values()):
            reasons.add("REUSED_ID_ACROSS_GENERATIONS")

        counts = {kind: [row for row in component if row.get("bridge") == kind]
                  for kind in BRIDGES}
        # Count only complete, scope-preserving join candidates.  This is an
        # exact cardinality bound and does not materialize the Cartesian
        # product rejected by O8.
        first_by_transfer = {}
        third_by_object = {}
        for row in counts["job_transfer"]:
            key = (_scope(row), _text(row, "transfer_id"))
            first_by_transfer.setdefault(key, []).append(row)
        for row in counts["object_consumer"]:
            key = (_scope(row), _text(row, "object_id"))
            third_by_object.setdefault(key, []).append(row)
        candidate_count = 0
        for row in counts["transfer_object"]:
            scope = _scope(row)
            candidate_count += (
                len(first_by_transfer.get((scope, _text(row, "transfer_id")), ())) *
                len(third_by_object.get((scope, _text(row, "object_id")), ())))
        if candidate_count > CANDIDATE_BUDGET:
            reasons.add("CANDIDATE_BUDGET_EXCEEDED")
            holds.append({"records": tuple(sorted(row["record"] for row in component)),
                          "reasons": tuple(sorted(reasons))})
            continue
        paths = []
        chronology_conflict = False
        for second in counts["transfer_object"]:
            scope = _scope(second)
            firsts = first_by_transfer.get(
                (scope, _text(second, "transfer_id")), ())
            thirds = third_by_object.get(
                (scope, _text(second, "object_id")), ())
            for first in firsts:
                for third in thirds:
                    if not (first["time"] < second["time"] < third["time"] and
                            first["record"] < second["record"] < third["record"]):
                        chronology_conflict = True
                        continue
                    paths.append((first, second, third))
        if chronology_conflict:
            reasons.add("INVALID_BRIDGE_CHRONOLOGY")
        if len(paths) != 1 or any(reason in reasons for reason in (
                "BRIDGE_SCOPE_MISMATCH", "REUSED_ID_ACROSS_GENERATIONS",
                "INVALID_BRIDGE_CHRONOLOGY")):
            reasons.add("AMBIGUOUS_CHAIN" if len(paths) > 1
                        else "MISSING_EXPLICIT_BRIDGE")
            holds.append({"records": tuple(sorted(row["record"] for row in component)),
                          "reasons": tuple(sorted(reasons))})
            continue

        chain = paths[0]
        effect, actor, verification_reasons = _effect_and_actor(rows, chain)
        chain_sessions = {_text(row, "session_id") for row in chain}
        chain_session = (next(iter(chain_sessions))
                         if len(chain_sessions) == 1 and None not in chain_sessions
                         else None)
        compact = dict(
            job_id=_text(chain[0], "job_id"),
            transfer_id=_text(chain[0], "transfer_id"),
            object_id=_text(chain[1], "object_id"),
            consumer_id=_text(chain[2], "consumer_id"),
            authority_id=_scope(chain[0])[0],
            generation_id=_scope(chain[0])[1],
            records=tuple(row["record"] for row in chain),
            effect_verified=effect,
            actor_verified=actor,
            reasons=tuple(sorted(verification_reasons)),
        )
        if chain_session is not None:
            compact["session_id"] = chain_session
        chains.append(compact)
        accepted += 3

    empty.update(chains=sorted(chains, key=lambda row: row["records"]),
                 holds=sorted(holds, key=lambda row: row["records"]),
                 candidate_bridges=len(bridges), accepted_bridges=accepted,
                 rejected_model_claims=rejected_models)
    return empty
