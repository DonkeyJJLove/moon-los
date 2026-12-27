"""R27: bounded, advisory observations of one artifact generation.

Research-only. The trusted adapter supplies normalized kernel observations,
not model claims. This module neither accesses a path nor attributes an actor.
Ticks are monotonic within ONE observation session, not global wall time.
"""
from research.r27.i204_equal_information import ContractError, digest, exact, SHA256

SCHEMA = "R27.010-I2.04-CONSOLIDATION/1"
MAX_EVENTS = 1024
MAX_EXTRA_READS = 32
KINDS = ("modify", "attrib", "replace", "other")


def _text(x):
    return type(x) is str and 0 < len(x) <= 128


def _nat(x):
    return type(x) is int and 0 <= x < 2**63


def _scope(x):
    exact(x, ("session", "object", "generation"), "scope")
    if not all(_text(v) for v in x.values()):
        raise ContractError("scope value")


def _sample(x, scope):
    exact(x, ("scope", "tick", "state", "sha256", "identity", "metadata"), "sample")
    _scope(x["scope"])
    if x["scope"] != scope or not _nat(x["tick"]):
        raise ContractError("sample scope/time")
    if x["state"] == "observed":
        if (type(x["sha256"]) is not str or SHA256.fullmatch(x["sha256"]) is None
                or not _text(x["identity"]) or not _text(x["metadata"])):
            raise ContractError("sample fields")
    elif x["state"] not in ("missing", "unavailable", "unstable") or any(
            x[k] is not None for k in ("sha256", "identity", "metadata")):
        raise ContractError("sample state")
    return x


def _event(x, scope):
    exact(x, ("sequence", "scope", "tick", "kind"), "event")
    _scope(x["scope"])
    if not _nat(x["sequence"]) or not _nat(x["tick"]) or x["kind"] not in KINDS:
        raise ContractError("event fields")
    return x["scope"] == scope


def collect(scope, before, events, read_final, read_extra, *, coverage, extra_budget):
    """Single bounded path for live adapters and recorded inputs.

    No scenario/expected outcome is accepted. A trusted event iterator yields
    normalized notifications; read_extra() reads only the prebound object.
    Both callbacks are read-only by contract, not sandboxed by this module.
    coverage refers to the adapter's own stream; it cannot prove completeness
    of system activity. The caller must enforce time/byte limits at the adapter.
    """
    _scope(scope)
    _sample(before, scope)
    if coverage not in ("reported_complete", "missing", "overflow", "unknown"):
        raise ContractError("coverage")
    if not _nat(extra_budget) or extra_budget > MAX_EXTRA_READS:
        raise ContractError("extra budget")
    if not callable(read_final) or not callable(read_extra):
        raise ContractError("reader")
    # Freeze all ingress material by canonical copy before external callbacks.
    import copy
    scope, before = copy.deepcopy(scope), copy.deepcopy(before)
    previous_sequence = None
    previous_tick = max_seen_tick = before["tick"]
    matching, other, attempts, issues = [], 0, [], set()
    if coverage != "reported_complete":
        issues.add("stream_" + coverage)
    latest_sample_tick = before["tick"]
    seen = 0

    def read(callback, minimum):
        try:
            row = copy.deepcopy(callback())
            _sample(row, scope)
            if row["tick"] < minimum:
                issues.add("sample_time_conflict")
                return None
            if row["state"] != "observed":
                issues.add("sample_" + row["state"])
            return row
        except Exception:
            issues.add("read_invalid_or_failed")
            return None

    if before["state"] != "observed":
        issues.add("before_" + before["state"])

    # The read policy is independent of labels, expected hashes and model prose.
    try:
        for raw in events:
            if seen == MAX_EVENTS:
                issues.add("event_cap")
                break
            seen += 1
            event = copy.deepcopy(raw)
            same = _event(event, scope)
            if event["scope"]["session"] != scope["session"]:
                issues.add("stream_session_conflict")
                other += 1
                continue
            if previous_sequence is not None and event["sequence"] != previous_sequence + 1:
                issues.add("sequence_gap_or_duplicate")
            if event["tick"] < previous_tick:
                issues.add("event_time_conflict")
            previous_sequence, previous_tick = event["sequence"], event["tick"]
            max_seen_tick = max(max_seen_tick, event["tick"])
            if not same:
                if (event["scope"]["session"], event["scope"]["object"]) == (
                        scope["session"], scope["object"]):
                    issues.add("generation_conflict")
                other += 1
                continue
            matching.append(event)
            if event["kind"] != "other":
                if len(attempts) >= extra_budget:
                    issues.add("extra_budget_exhausted")
                    continue
                sample = read(read_extra, max(max_seen_tick, latest_sample_tick))
                attempts.append(dict(sequence=event["sequence"], sample=sample))
                if sample is not None:
                    latest_sample_tick = sample["tick"]
    except Exception:
        issues.add("event_invalid_or_failed")

    final = read(read_final, max(max_seen_tick, latest_sample_tick))
    observed = [x for x in [before, *(a["sample"] for a in attempts), final]
                if x is not None and x["state"] == "observed"]
    hashes = {x["sha256"] for x in observed}
    identities = {x["identity"] for x in observed}
    metadata = {x["metadata"] for x in observed}
    if len(identities) > 1:
        issues.add("object_identity_changed")
    if not observed:
        verdict = "NO_OBSERVED_CONTENT"
    elif len(hashes) > 1 and len(identities) == 1:
        verdict = "DIFFERENT_CONTENT_SAMPLED"
    elif len(identities) > 1:
        verdict = "DIFFERENT_OBJECT_IDENTITIES_SAMPLED"
    elif len(observed) >= 2:
        verdict = "SAME_CONTENT_AT_SAMPLED_INSTANTS"
    else:
        verdict = "ONE_CONTENT_SAMPLE"
    # A sampled change can coexist with uncertainty. Never close a case or infer
    # a transfer, causal link, process, absence of writes, or actor from this.
    report = dict(schema=SCHEMA, scope=scope, before=before, final=final,
                  events=matching, unrelated_events=other, stream_events_seen=seen,
                  extra_attempts=attempts, extra_read_count=len(attempts),
                  extra_budget=extra_budget, coverage=coverage,
                  content_observation=verdict,
                  metadata_difference_observed=len(metadata) > 1,
                  notification_observed=bool(matching), limitations=sorted(issues),
                  assessment="HOLD", authority="advisory_only",
                  actor_identified=False, causal_certification=False,
                  history_certification=False)
    return dict(report, report_sha256=digest(report))


def evidence_material(report, *, source, locator):
    """Existing I2.04 evidence_packet adapter; no new execution or authority.

    Source/locator are prebound by the integrating reader, not the model.
    The digest binds serialization, not the truth of upstream observations.
    """
    if not _text(source) or not _text(locator) or type(report) is not dict:
        raise ContractError("material fields")
    core = dict(report)
    pin = core.pop("report_sha256", None)
    if (core.get("schema") != SCHEMA or core.get("authority") != "advisory_only"
            or core.get("assessment") != "HOLD"
            or any(core.get(k) is not False for k in
                   ("actor_identified", "causal_certification", "history_certification"))
            or digest(core) != pin):
        raise ContractError("report binding")
    # Avoid passing unbounded raw incident detail to model callers. Retain the
    # report digest as the locator into the local research trace.
    facts = [dict(kind="bounded_artifact_observation", report_sha256=pin,
                  content_observation=core["content_observation"],
                  metadata_difference_observed=core["metadata_difference_observed"],
                  notification_observed=core["notification_observed"],
                  coverage=core["coverage"], limitations=core["limitations"],
                  extra_read_count=core["extra_read_count"],
                  assessment="HOLD", actor_identified=False,
                  causal_certification=False, history_certification=False)]
    material = dict(source=source, locator=locator, facts=facts)
    return material, dict(status="observed", evidence_sha256=digest(material))


def operator_summary(report):
    """Fixed Polish renderer for a validated local report, not model prose."""
    material, _ = evidence_material(report, source="local-observer", locator="report")
    f = material["facts"][0]
    statements = {
        "NO_OBSERVED_CONTENT": "Nie uzyskano próbki treści.",
        "ONE_CONTENT_SAMPLE": "Uzyskano jedną próbkę treści; brak porównania.",
        "DIFFERENT_CONTENT_SAMPLED": "Próbki tej samej zgłoszonej tożsamości zawierają różną treść.",
        "DIFFERENT_OBJECT_IDENTITIES_SAMPLED": "Próbki dotyczą różnych zgłoszonych tożsamości obiektu.",
        "SAME_CONTENT_AT_SAMPLED_INSTANTS": "W odczytanych chwilach treść była taka sama; zmiany między odczytami pozostają możliwe.",
    }
    return dict(
        observation=statements[f["content_observation"]],
        notification=("Odebrano powiadomienia dla wskazanego obiektu."
                      if f["notification_observed"] else
                      "Nie odebrano powiadomień dla wskazanego obiektu; nie dowodzi to braku operacji."),
        metadata=("Zaobserwowano różnicę metadanych." if f["metadata_difference_observed"]
                  else "Brak stwierdzonej różnicy metadanych w próbkach."),
        coverage=f["coverage"], limitations=f["limitations"], reads=f["extra_read_count"],
        decision="HOLD — nie ustalono przyczyny ani wykonawcy; brak automatycznej reakcji.",
        next_step="Sprawdź zakres i ciągłość źródła oraz niezależny dowód wykonania dla tej generacji obiektu.",
        report_sha256=f["report_sha256"],
    )
