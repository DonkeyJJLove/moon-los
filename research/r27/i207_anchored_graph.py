"""R27 I2.04.14.07: externally pinned, read-only semantic replay.

The anchor is supplied by the caller through a separate trust boundary.
A hash or caller-provided authority/generation is not source authentication.
"""
import calendar
import hashlib
import json
import re
from xml.dom import minidom
from research.r27 import i204_equal_information as engine

SCHEMA = "I2.04.14.07/snapshot/1"
LIMIT = 128
MAX_BYTES = 4 * 1024 * 1024
BITS = "Microsoft-Windows-Bits-Client/Operational"
PROVIDER = "Microsoft-Windows-Bits-Client"
SECURITY = "Microsoft-Windows-Security-Auditing"
WINDOW_TICKS = 20_000_000
NS = "http://schemas.microsoft.com/win/2004/08/events/event"
Error = engine.ContractError


def _check_scope(authority, generation):
    if any(type(x) is not str or not re.fullmatch(r"[A-Za-z0-9._:/-]{1,128}", x)
           for x in (authority, generation)):
        raise Error("scope")


def freeze_snapshot(records, *, authority, generation):
    """Call at acquisition; keep the returned hash outside the graph writer."""
    _check_scope(authority, generation)
    if type(records) is not list or not 1 <= len(records) <= LIMIT or any(
            type(x) is not str or not 1 <= len(x) <= 65536 for x in records):
        raise Error("snapshot records")
    blob = engine.canonical(dict(schema=SCHEMA, authority=authority, generation=generation, records=records))
    if len(blob) > MAX_BYTES:
        raise Error("snapshot size")
    return blob


def _snapshot(blob, expected_sha256, authority, generation):
    _check_scope(authority, generation)
    if (type(blob) is not bytes or len(blob) > MAX_BYTES or
            type(expected_sha256) is not str or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256)
            or hashlib.sha256(blob).hexdigest() != expected_sha256):
        raise Error("external snapshot pin")
    try:
        s = json.loads(blob)
        engine.exact(s, ("schema", "authority", "generation", "records"), "snapshot")
        if s["schema"] != SCHEMA or (s["authority"], s["generation"]) != (authority, generation):
            raise Error("snapshot scope")
        if freeze_snapshot(s["records"], authority=authority, generation=generation) != blob:
            raise Error("noncanonical snapshot")
        return s["records"]
    except (ValueError, TypeError, UnicodeError) as exc:
        raise Error("invalid pinned snapshot") from exc


def _ticks(value):
    # Independent reference, no floating point conversion and no engine parser.
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,7}))?Z", value)
    if not m:
        raise Error("reference time")
    import datetime
    fields = tuple(map(int, m.groups()[:6]))
    datetime.datetime(*fields)
    return calendar.timegm(fields) * 10_000_000 + int((m[7] or "").ljust(7, "0"))


def _reference_record(xml):
    # Separate DOM implementation and explicit direct-child cardinality.
    if "<!DOCTYPE" in xml.upper() or "<!ENTITY" in xml.upper():
        raise Error("reference XML safety")
    doc = minidom.parseString(xml)
    root = doc.documentElement
    if root.localName != "Event" or root.namespaceURI != NS:
        raise Error("reference root")
    def children(parent, name):
        return [n for n in parent.childNodes if n.nodeType == n.ELEMENT_NODE and
                n.localName == name and n.namespaceURI == NS]
    def one(parent, name):
        rows = children(parent, name)
        if len(rows) != 1:
            raise Error("reference cardinality")
        return rows[0]
    def val(node):
        return "".join(n.data for n in node.childNodes if n.nodeType in (n.TEXT_NODE, n.CDATA_SECTION_NODE)) or None
    sys = one(root, "System")
    provider = one(sys, "Provider").getAttribute("Name")
    channel = val(one(sys, "Channel"))
    eid = int(val(one(sys, "EventID")))
    rid = int(val(one(sys, "EventRecordID")))
    utc = one(sys, "TimeCreated").getAttribute("SystemTime")
    pid = int(one(sys, "Execution").getAttribute("ProcessID"))
    data = {}
    for row in children(one(root, "EventData"), "Data"):
        k = row.getAttribute("Name").casefold()
        if not k or k in data:
            raise Error("reference duplicate field")
        data[k] = val(row)
    def identity(k):
        v = data.get(k)
        return v.strip().lower() if v is not None else None
    def number(k):
        v = data.get(k)
        if v is None:
            return None
        return int(v, 16) if v.lower().startswith("0x") else int(v, 10)
    r = dict(channel=channel, provider=provider, eid=eid, rid=rid, ticks=_ticks(utc),
             node=f"{channel}:{rid}", pid=pid, job=None, transfer=None, start=None,
             activity=None, caller=None)
    if (provider, channel) == (PROVIDER, BITS) and eid in (3, 4, 59, 60, 306, 310, 16403):
        versions = {3: (3, "jobid"), 4: (1, "jobid"), 59: (1, "id"), 60: (1, "id"), 16403: (0, "jobid")}
        if eid in versions:
            version, alias = versions[eid]
            if int(val(one(sys, "Version"))) != version or ("id" if alias == "jobid" else "jobid") in data:
                raise Error("reference BITS schema")
            r["job"] = identity(alias)
        if eid in (3, 16403):
            r["start"] = identity("clientprocessstartkey")
        if eid in (59, 60):
            r.update(transfer=identity("transferid"), total=number("bytestotal"),
                     count=number("bytestransferred"), hr=number("hr") if eid == 60 else None,
                     name=data.get("name"), url=data.get("url"), length=number("filelength"))
    elif (provider, channel, eid) == (SECURITY, "Security", 4799):
        r["caller"] = number("callerprocessid")
    elif (provider, channel, eid) == ("Service Control Manager", "System", 7040):
        return r  # SCM extractor has no correlation identity.
    else:
        raise Error("reference source")
    corr = children(sys, "Correlation")
    if len(corr) > 1:
        raise Error("reference correlation")
    if corr and corr[0].hasAttribute("ActivityID"):
        r["activity"] = corr[0].getAttribute("ActivityID")
    return r


def _reference(records):
    """Pairwise nearest-next reference; not the production grouping algorithm."""
    rows = sorted((_reference_record(x) for x in records),
                  key=lambda n: (n["ticks"], n["channel"], n["rid"]))
    edges, effects, associations = [], [], []
    repeated = {a["job"] for a in rows if a["eid"] == 3 and a["job"] and
                sum(b["eid"] == 3 and b["job"] == a["job"] for b in rows) > 1}
    def scope(n, field):
        value = n[field]
        if value is None or (field in ("job", "transfer") and n["job"] in repeated):
            return None
        key = (n["provider"], n["channel"], value)
        return key + (n["job"],) if field == "transfer" and n["job"] else (
            None if field == "transfer" else key)
    for i, a in enumerate(rows):
        for field, relation in (("job", "same_job_id"), ("transfer", "same_transfer_id"),
                                ("start", "same_client_process_start_key"), ("activity", "same_activity_id")):
            key = scope(a, field)
            if key is not None:
                b = next((b for b in rows[i+1:] if scope(b, field) == key), None)
                if b is not None:
                    pin = hashlib.sha256(json.dumps(list(key), ensure_ascii=False,
                        separators=(",", ":"), sort_keys=True).encode()).hexdigest()
                    edges.append((a["node"], b["node"], relation, pin))
        if a["channel"] == BITS:
            for b in rows:
                delta = abs(a["ticks"] - b["ticks"])
                if b["channel"] == "Security" and b["caller"] == a["pid"] and delta <= WINDOW_TICKS:
                    associations.append((a["node"], b["node"], a["pid"], round(delta / 10_000_000, 6), False, False))
        if a["eid"] != 59 or a["channel"] != BITS or not a["job"] or not a["transfer"] or a["job"] in repeated:
            continue
        pair = [b for b in rows if b["channel"] == BITS and b["eid"] in (59,60) and
                (b["job"], b["transfer"]) == (a["job"], a["transfer"])]
        if len(pair) != 2 or pair[0] != a:
            continue
        b = pair[1]
        if (b["eid"] == 60 and a["ticks"] < b["ticks"] and b["hr"] == 0 and
                a["total"] is not None and a["total"] > 0 and a["count"] is not None and
                0 <= a["count"] <= a["total"] == b["total"] == b["count"] and
                all(a[k] is None or b[k] is None or a[k] == b[k] for k in ("name", "url", "length"))):
            effects.append((a["node"], b["node"]))
    return sorted(edges), sorted(associations), sorted(effects)


def _replay(records):
    # Select by the independent source projection, then parse again with the production extractor.
    nodes = []
    for xml in records:
        source = _reference_record(xml)
        parser = {BITS: engine.extract_bits_event, "Security": engine.extract_security4799,
                  "System": engine.extract_scm7040}[source["channel"]]
        nodes.append(parser(xml))
    return engine.build_multisource_graph(nodes, pid_window_seconds=2.0)


def verify_graph(blob, candidate, *, expected_sha256, authority, generation):
    """Never use claims from an unverified caller-provided graph."""
    records = _snapshot(blob, expected_sha256, authority, generation)
    try:
        replay = _replay(records)
        if type(candidate) is not dict or engine.canonical(candidate) != engine.canonical(replay):
            raise Error("graph differs from pinned replay")
        options = engine.reconstruction_options(replay)
        edges = sorted((x["source"], x["target"], x["relation"], x["value_sha256"]) for x in replay["structural_edges"])
        associations = sorted((x["source"], x["target"], x["pid"], x["delta_seconds"], x["certified_identity"], x["causal"])
                              for x in replay["associations"])
        effects = sorted(tuple(x["evidence_nodes"]) for x in options.values() if x["relation"] == "reported_transfer_complete")
        if (edges, associations, effects) != _reference(records):
            raise Error("independent semantic reference disagreement")
        return dict(status="VERIFIED_SCOPED", snapshot_sha256=expected_sha256, authority=authority,
                    generation=generation, graph_sha256=replay["graph_sha256"], graph=replay,
                    options=options, causal_certification=False)
    except Error:
        raise
    except Exception as exc:
        raise Error("semantic replay failed closed") from exc


def anchored_model_reconstruction(blob, candidate, *, expected_sha256, authority, generation, transport=None):
    verified = verify_graph(blob, candidate, expected_sha256=expected_sha256,
                            authority=authority, generation=generation)
    result = engine.model_graph_reconstruction(verified["graph"], transport=transport)
    return dict(result, snapshot_sha256=expected_sha256, graph_sha256=verified["graph_sha256"],
                verification=verified["status"], causal_certification=False)
