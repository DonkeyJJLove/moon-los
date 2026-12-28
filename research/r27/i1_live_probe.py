"""Bounded read-only Windows acquisition comparison for R27.010-I1.

No model calls, no database, no changes to channel settings, no raw rows on stdout.
Run in a separate process: python -I -S -B i1_live_probe.py ENGINE_DIR.
"""
import base64
import collections
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import xml.etree.ElementTree as ET

CHANNELS = (
    "System", "Application", "Microsoft-Windows-Windows Defender/Operational",
    "Security", "Microsoft-Windows-Sysmon/Operational",
    "Microsoft-Windows-Bits-Client/Operational",
)
OPTIONAL = CHANNELS[4]
BITS = CHANNELS[5]
MAX_COMPARE_ROWS = 256
FIELDS = frozenset(x.lower() for x in (
    "ProcessId NewProcessId NewProcessName ParentProcessName ProcessName Image "
    "ParentImage ProcessGuid ServiceName ImagePath ObjectName TargetFilename "
    "DestAddress DestPort DestinationIp DestinationPort Application JobId JobTitle "
    "processPath ClientProcessStartKey transferId LocalName bytesTransferred fileCount "
    "param1 param2 param3"
).split())
NS = {"e": "http://schemas.microsoft.com/win/2004/08/events/event"}

# A second Windows query path: XPath and raw XML, not the production
# FilterHashtable and PowerShell field projection.
RAW = r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$start=$env:I1_START
$end=$env:I1_END
foreach($channel in 'System','Application','Microsoft-Windows-Windows Defender/Operational','Security','Microsoft-Windows-Sysmon/Operational','Microsoft-Windows-Bits-Client/Operational'){
  $condition="TimeCreated[@SystemTime >= '$start' and @SystemTime <= '$end']"
  if($channel -eq 'Security'){$condition+=" and (EventID=4688 or EventID=4689 or EventID=4663 or EventID=5156 or EventID=5157 or EventID=4697 or EventID=1102)"}
  if($channel -like '*Sysmon*'){$condition+=" and (EventID=1 or EventID=3 or EventID=5 or EventID=11 or EventID=22)"}
  $query="*[System[$condition]]"
  try{
    $records=@(Get-WinEvent -LogName $channel -FilterXPath $query -MaxEvents 513 -ErrorAction Stop)
    if($records.Count -gt 512){@{gap=$channel;why='limit'}|ConvertTo-Json -Compress}
    foreach($r in ($records|Select-Object -First 512)){
      @{log=$channel;xml=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($r.ToXml()))}|ConvertTo-Json -Compress
    }
  }catch{
    $why=switch -Wildcard ($_.FullyQualifiedErrorId){
      'NoMatchingEventsFound*' {'empty'}
      'NoMatchingLogsFound*' {'absent'}
      'LogInfoUnavailable*' {'inaccessible'}
      default {'query_error'}
    }
    @{gap=$channel;why=$why}|ConvertTo-Json -Compress
  }
}
"""
ANCHOR = r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
try{
 $r=Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Bits-Client/Operational';ID=4,60;StartTime=[datetimeoffset]::Parse($env:I1_START).LocalDateTime;EndTime=[datetimeoffset]::Parse($env:I1_END).LocalDateTime} -MaxEvents 1 -ErrorAction Stop
 if($null -ne $r){$r.TimeCreated.ToUniversalTime().ToString('o')}
}catch{}
"""


def xml_record(entry):
    if "gap" in entry:
        return entry
    root = ET.fromstring(base64.b64decode(entry["xml"], validate=True))
    system = root.find("e:System", NS)
    provider = system.find("e:Provider", NS).attrib["Name"]
    data = {}
    for value in root.findall("e:EventData/e:Data", NS):
        key = value.get("Name", "").lower()
        if key in FIELDS and (not key.startswith("param") or provider == "Service Control Manager"):
            data[key] = "".join(value.itertext())
    return {
        "log": entry["log"],
        "record": int(system.findtext("e:EventRecordID", namespaces=NS)),
        "id": int(system.findtext("e:EventID", namespaces=NS)),
        "provider": provider,
        "utc": system.find("e:TimeCreated", NS).attrib["SystemTime"],
        "data": data,
    }


def partition(rows, stamp):
    records, gaps = {}, collections.defaultdict(set)
    duplicates = False
    for row in rows:
        if "gap" in row:
            gaps[row["gap"]].add(row["why"])
            continue
        key = row["log"], row["record"]
        duplicates |= key in records
        records[key] = (
            row["id"], row["provider"], stamp(row),
            {k.lower(): v for k, v in row["data"].items()},
        )
    return records, dict(gaps), duplicates


def compare(actual, raw, connections, oracle, stamp):
    a, ag, ad = partition(actual, stamp)
    b, bg, bd = partition(raw, stamp)
    keys_match = a.keys() == b.keys()
    payload_match = keys_match and a == b
    gaps_match = ag == bg
    coverage = set(k[0] for k in a) | set(ag)
    record_channels = {k[0] for k in a}
    complete = coverage == set(CHANNELS) and not (record_channels & set(ag)) and all(
        reasons == {"empty"} or (name == OPTIONAL and reasons == {"absent"})
        for name, reasons in ag.items()
    )
    result = {
        "actual_records": len(a), "reference_records": len(b),
        "keys_match": keys_match, "projected_payload_match": payload_match,
        "gaps_match": gaps_match, "complete": complete,
        "duplicates": bool(ad or bd), "edge_comparison": "NOT_RUN",
        "production_edges": None, "reference_edges": None, "state": "HOLD",
    }
    if not (payload_match and gaps_match and complete) or ad or bd:
        return result
    if len(a) > MAX_COMPARE_ROWS:
        result["edge_comparison"] = "ROW_BUDGET"
        return result
    # Compare endpoint identities rather than positional indices; the two
    # readers may enumerate equal-time records in different orders.
    def edges(rows, relation_fn):
        seq = [r for r in rows if "gap" not in r]
        ident = [(r["log"], r["record"]) for r in seq]
        return {(ident[i-1], ident[j-1]) for i, j in relation_fn(seq)}
    pa = edges(actual, lambda seq: connections({(r["log"], r["record"]): r for r in seq}))
    pb = edges(raw, oracle)
    result.update(production_edges=len(pa), reference_edges=len(pb),
                  edge_comparison="MATCH" if pa == pb else "MISMATCH")
    if pa == pb:
        result["state"] = "RELATION_CANDIDATE" if pa else ("NO_RELATION" if a else "NO_EVENTS")
    return result


def replay_source_loss(actual, raw, connections, oracle, stamp):
    """Fault injection in RAM, with the original independently read source frozen."""
    before = compare(actual, raw, connections, oracle, stamp)
    lost = [r for r in actual if r.get("log") != BITS and r.get("gap") != BITS]
    lost.append({"gap": BITS, "why": "inaccessible"})
    during = compare(lost, raw, connections, oracle, stamp)
    after = compare(actual, raw, connections, oracle, stamp)
    states = [r["state"] for r in (before, during, after)]
    return {"type": "in_memory_source_loss", "states": states,
            "passed": states == ["RELATION_CANDIDATE", "HOLD", "RELATION_CANDIDATE"],
            "physical_source_modified": False,
            "reference_frozen": True}


def utc_string(t):
    return t.astimezone(dt.timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def powershell(script, start, end):
    exe = pathlib.Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    return subprocess.check_output(
        [str(exe), "-NoProfile", "-NonInteractive", "-Command", script],
        env=dict(os.environ, I1_START=utc_string(start), I1_END=utc_string(end)),
        timeout=9, creationflags=subprocess.CREATE_NO_WINDOW,
        stderr=subprocess.DEVNULL,
    ).decode("utf-8-sig")


def run(engine):
    sys.path.insert(0, str(pathlib.Path(engine).resolve(strict=True)))
    import hypotheses_v2 as h
    from evidence_graph_fix import reference_connections
    from observation_time_fix import observation_stamp
    # Fix the end before reading either source. Latest complete minute,
    # and optionally the most recent BITS completion within seven days.
    end = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0) - dt.timedelta(minutes=1)
    anchors = [("recent", end)]
    try:
        anchor = powershell(ANCHOR, end - dt.timedelta(days=7), end).strip()
        if anchor:
            # Add one second to include the event at full Windows precision.
            candidate = dt.datetime.fromisoformat(anchor.replace("Z", "+00:00")) + dt.timedelta(seconds=1)
            if candidate <= end:
                anchors.append(("bits_completion", candidate))
    except Exception:
        pass
    results = []
    fault = None
    for label, t in anchors:
        for seconds in (60, 300, 900):
            try:
                actual = h.event_slice(utc_string(t), seconds)
                raw = [xml_record(json.loads(line)) for line in
                       powershell(RAW, t - dt.timedelta(seconds=seconds), t).splitlines() if line]
                result = compare(actual, raw, h.connections, reference_connections, observation_stamp)
                if fault is None and label == "bits_completion" and result["state"] == "RELATION_CANDIDATE":
                    fault = replay_source_loss(actual, raw, h.connections, reference_connections, observation_stamp)
            except Exception as exc:
                result = {"state": "HOLD", "error_type": type(exc).__name__}
            results.append(dict(anchor=label, horizon_s=seconds, **result))
    return {"schema": "R27-I1-live-acquisition/1", "windows": results, "fault_replay": fault,
            "model_calls": 0, "raw_records_exported": False, "mode": "read-only"}


if __name__ == "__main__":
    try:
        if os.name != "nt" or len(sys.argv) != 2:
            raise ValueError("Windows engine path required")
        print(json.dumps(run(sys.argv[1]), sort_keys=True))
    except Exception as exc:
        # Never emit exception arguments, record payloads, or local paths.
        print(json.dumps({"state": "HOLD", "error_type": type(exc).__name__}))
        sys.exit(1)
