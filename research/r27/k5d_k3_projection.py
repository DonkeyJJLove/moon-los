"""O13 fail-closed mapping from the O12 result to synthetic K5C/K3 text."""
from research.r27.k5d_report_adapter import build_report


SCHEMA = "moon-r27-k5d-k3-projection/1"


def _validated_base(report):
    if type(report) is not str or not report:
        raise ValueError("K3 report required")
    if "K3 | RAPORT OPERATORSKI" not in report:
        raise ValueError("K3 form required")
    if "Decyzja K3: HOLD" not in report:
        raise ValueError("global K3 HOLD required")
    return report


def append_to_k3(report, records):
    """Append an O12 section without changing the existing global K3 HOLD."""
    base = _validated_base(report)
    projection = build_report(records)
    partial = projection["decision"] == "VERIFIED_EFFECT"
    lines = ["K5D | SYNTEZA SESYJNA"]
    if partial:
        case = projection["case"]
        lines.extend([
            "USTALENIE CZĄSTKOWE | skutek związany z jawną sesją",
            "Wynik O12: VERIFIED_EFFECT; nie zamyka alarmu i nie potwierdza aktora.",
            "Sesja: %s | obiekt: %s" % (
                case["session_id"], case["object_id"]),
            "Zakres: authority=%s | generation=%s | rekordy=%s" % (
                case["authority_id"], case["generation_id"],
                ",".join(str(value) for value in case["records"])),
            "Ustalono wyłącznie zgodność łańcucha i późniejszego skutku w tej samej sesji.",
        ])
    else:
        reasons = ", ".join(projection["reasons"]) or "UNRESOLVED"
        lines.extend([
            "HOLD | projekcja sesyjna nierozstrzygnięta",
            "Wynik O12: HOLD | przyczyny: " + reasons,
            "Nie ustalono sesyjnie związanego skutku; brak podstaw do awansu ustalenia.",
        ])
    lines.extend([
        "Działanie: NONE | aktor: nieustalony.",
        "Decyzja globalna K3: HOLD — bez automatycznej reakcji; "
        "przyczyna, intencja i wykonawca całego alarmu pozostają nieustalone.",
    ])
    return {
        "schema": SCHEMA,
        "decision": "HOLD",
        "action": "NONE",
        "actor": None,
        "partial_finding": partial,
        "projection": projection,
        "text": base + "\n\n" + "\n".join(lines),
    }
