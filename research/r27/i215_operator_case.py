"""R27.010-K2: one bounded operator case from existing evidence contracts.

This module joins two already separate evidence domains:

* a pinned multi-source event graph (I2.04), and
* a frozen, budgeted read-only acquisition result (K1/I2.04).

It does not create cross-domain edges. Local models may order every verified
fact exactly once; they cannot add facts, omit gaps, authorize a reaction or
identify an actor. The renderer is deterministic and Polish.
"""
from research.r27 import i204_equal_information as gate
from research.r27 import i214_consolidation as observation

SCHEMA = "R27.010-K2/operator-case/1"
SOURCE_STATES = ("complete", "empty", "missing", "unavailable", "overflow")
MODELS = ("bielik", "gpt-oss")
MAX_SOURCES = 32


def _coverage(value):
    if type(value) is not dict or not 1 <= len(value) <= MAX_SOURCES:
        raise gate.ContractError("coverage")
    out = {}
    for source, state in value.items():
        if (type(source) is not str or not source or len(source) > 128
                or state not in SOURCE_STATES):
            raise gate.ContractError("coverage value")
        out[source] = state
    return dict(sorted(out.items()))


def _graph_facts(graph):
    options = gate.reconstruction_options(graph)
    claims = [dict(claim_id=key, domain="event_graph", sentence=value["sentence"],
                   evidence_nodes=value["evidence_nodes"], relation=value["relation"])
              for key, value in sorted(options.items(), key=lambda item: int(item[0][1:]))]
    if not claims:
        claims.append(dict(
            claim_id="R0", domain="event_graph",
            sentence=("Zarejestrowano rekordy, lecz nie wykazano obsługiwanej relacji "
                      "strukturalnej ani związku przyczynowego."),
            evidence_nodes=[node["node_id"] for node in graph["nodes"]],
            relation="no_supported_relation"))
    return claims


def _packet_facts(packet):
    facts = []
    for material in packet["evidence"]:
        for index, fact in enumerate(material["facts"]):
            if (type(fact) is not dict
                    or fact.get("kind") != "bounded_artifact_observation"
                    or fact.get("assessment") != "HOLD"
                    or fact.get("actor_identified") is not False
                    or fact.get("causal_certification") is not False
                    or fact.get("history_certification") is not False):
                raise gate.ContractError("unsupported packet fact")
            facts.append(dict(
                claim_id=f"{material['candidate_id']}:{index}",
                domain="artifact_observation", source=material["source"],
                locator=material["locator"], evidence_sha256=material["evidence_sha256"],
                **fact))
    return facts


def _model_reports(packet, replies):
    if replies is None:
        return {}, "NOT_RUN"
    gate.exact(replies, MODELS, "model replies")
    reports = {
        model: gate.interpret_packet(
            packet, lambda _packet, reply=replies[model]: reply,
            expected_packet_sha256=packet["packet_sha256"])
        for model in MODELS
    }
    orders = [[(claim["candidate_id"], claim["fact_index"])
               for claim in reports[model]["claims"]] for model in MODELS]
    return reports, ("CONSENSUS" if orders[0] == orders[1] else "DISAGREEMENT")


def build_case(graph, coverage, blob, arm, result, artifacts, *,
               expected_blob_sha256, expected_budget_units, model_replies=None):
    """Build a reproducible HOLD report; callbacks have run before this call."""
    graph_claims = _graph_facts(graph)  # validates the graph and its digest
    if gate.load_record(blob)["graph_sha256"] != graph["graph_sha256"]:
        raise gate.ContractError("graph / frozen record binding")
    sources = _coverage(coverage)
    packet = gate.evidence_packet(
        blob, arm, result, artifacts,
        expected_blob_sha256=expected_blob_sha256,
        expected_budget_units=expected_budget_units)
    reports, model_status = _model_reports(packet, model_replies)
    artifact_claims = _packet_facts(packet)

    gaps = [dict(source=source, state=state) for source, state in sources.items()
            if state not in ("complete", "empty")]
    structural = len(graph["structural_edges"])
    associations = len(graph["associations"])
    unresolved = len(packet["unavailable"])
    if gaps:
        next_check = "Przywróć i potwierdź ciągłość wskazanych źródeł, nie uzupełniając luk zerami."
    elif unresolved:
        next_check = "Powtórz niedostępne odczyty wyłącznie w nowej, jawnie oznaczonej sesji."
    elif not structural:
        next_check = "Pozyskaj niezależny identyfikator generacji lub skutku dla tej samej sprawy."
    else:
        next_check = "Zweryfikuj skutek w niezależnym źródle; relacja strukturalna nie dowodzi przyczyny."

    core = dict(
        schema=SCHEMA, graph_sha256=graph["graph_sha256"],
        packet_sha256=packet["packet_sha256"], coverage=sources,
        observed_nodes=len(graph["nodes"]), structural_edges=structural,
        noncausal_associations=associations, graph_claims=graph_claims,
        artifact_claims=artifact_claims, unavailable_candidates=packet["unavailable"],
        gaps=gaps, model_status=model_status,
        model_reports=reports, authority="advisory_only", decision="HOLD",
        actor_identified=False, causal_certification=False,
        automatic_reaction=False, next_check=next_check)
    return dict(core, case_sha256=gate.digest(core))


def operator_report(case):
    """Render only a valid case; never ask a model to write factual prose."""
    if type(case) is not dict:
        raise gate.ContractError("case")
    core = dict(case)
    claimed = core.pop("case_sha256", None)
    if (core.get("schema") != SCHEMA or gate.digest(core) != claimed
            or core.get("decision") != "HOLD"
            or core.get("authority") != "advisory_only"
            or core.get("actor_identified") is not False
            or core.get("causal_certification") is not False
            or core.get("automatic_reaction") is not False):
        raise gate.ContractError("case binding")
    event_lines = [claim["sentence"] for claim in core["graph_claims"]]
    artifact_lines = []
    for claim in core["artifact_claims"]:
        pseudo = dict(
            schema=observation.SCHEMA, scope={}, before={}, final=None, events=[],
            unrelated_events=0, stream_events_seen=0, extra_attempts=[],
            extra_read_count=claim["extra_read_count"], extra_budget=0,
            coverage=claim["coverage"],
            content_observation=claim["content_observation"],
            metadata_difference_observed=claim["metadata_difference_observed"],
            notification_observed=claim["notification_observed"],
            limitations=claim["limitations"], assessment="HOLD",
            authority="advisory_only", actor_identified=False,
            causal_certification=False, history_certification=False)
        # i214's sentence table is fixed; report_sha256 is not needed here.
        statements = {
            "NO_OBSERVED_CONTENT": "Nie uzyskano próbki treści.",
            "ONE_CONTENT_SAMPLE": "Uzyskano jedną próbkę treści; brak porównania.",
            "DIFFERENT_CONTENT_SAMPLED": "W próbkach tej samej zgłoszonej tożsamości wykryto różną treść.",
            "DIFFERENT_OBJECT_IDENTITIES_SAMPLED": "Próbki mają różne zgłoszone tożsamości obiektu.",
            "SAME_CONTENT_AT_SAMPLED_INSTANTS": "W odczytanych chwilach treść była taka sama; stan między odczytami pozostaje nieznany.",
        }
        if pseudo["content_observation"] not in statements:
            raise gate.ContractError("observation statement")
        artifact_lines.append(statements[pseudo["content_observation"]])
    gap_lines = [f"{row['source']}: {row['state']}" for row in core["gaps"]]
    return dict(
        title="Raport dochodzenia — ustalenia i braki",
        established=event_lines + artifact_lines,
        gaps=gap_lines,
        model_role=("Modele uporządkowały wszystkie zweryfikowane fakty; nie nadały im nowych znaczeń."
                    if core["model_status"] in ("CONSENSUS", "DISAGREEMENT") else
                    "Modele nie zostały wywołane."),
        decision="HOLD — brak podstaw do automatycznej reakcji lub identyfikacji wykonawcy.",
        next_check=core["next_check"], case_sha256=claimed)
