import base64
import unittest
from copy import deepcopy

from research.r27 import i1_live_probe as probe
from evidence_graph_fix import reference_connections
from hypotheses_v2 import connections
from observation_time_fix import observation_stamp


def rows(*events):
    present = {e["log"] for e in events}
    return list(events) + [{"gap": ch, "why": "absent" if ch == probe.OPTIONAL else "empty"}
                           for ch in probe.CHANNELS if ch not in present]


def event(record, ident, fields, channel=probe.BITS):
    return {"log": channel, "record": record, "id": ident,
            "utc": f"2026-12-26T00:00:0{record}Z",
            "provider": "Microsoft-Windows-Bits-Client", "data": fields}


def compare(a, b):
    return probe.compare(a, b, connections, reference_connections, observation_stamp)


class LiveProbe(unittest.TestCase):
    def test_empty_and_unrelated(self):
        self.assertEqual(compare(rows(), rows())["state"], "NO_EVENTS")
        x = rows(event(1, 3, {"JobId": "A"}))
        self.assertEqual(compare(x, deepcopy(x))["state"], "NO_RELATION")

    def test_relations_by_identity_despite_enumeration(self):
        a = rows(event(1, 3, {"JobId": "A"}), event(2, 4, {"JobId": "A"}))
        b = deepcopy(a)
        b.reverse()
        self.assertEqual(compare(a, b)["state"], "RELATION_CANDIDATE")
        self.assertEqual(compare(a, b)["production_edges"], 1)

    def test_loss_then_recovery_only_as_in_memory_fault(self):
        good = rows(event(1, 3, {"JobId": "A"}), event(2, 4, {"JobId": "A"}))
        lost = [r for r in good if r.get("log") != probe.BITS] + [{"gap": probe.BITS, "why": "inaccessible"}]
        self.assertEqual(compare(good, good)["state"], "RELATION_CANDIDATE")
        self.assertEqual(compare(lost, good)["state"], "HOLD")
        self.assertEqual(compare(good, good)["state"], "RELATION_CANDIDATE")
        replay = probe.replay_source_loss(good, good, connections, reference_connections, observation_stamp)
        self.assertTrue(replay["passed"])
        self.assertFalse(replay["physical_source_modified"])

    def test_equal_keys_but_changed_payload(self):
        a = rows(event(1, 3, {"JobId": "A"}))
        b = deepcopy(a)
        b[0]["data"]["JobId"] = "B"
        result = compare(a, b)
        self.assertTrue(result["keys_match"])
        self.assertFalse(result["projected_payload_match"])
        self.assertEqual(result["state"], "HOLD")

    def test_missing_channel_and_duplicates_fail_closed(self):
        a = rows()
        self.assertEqual(compare(a[:-1], a[:-1])["state"], "HOLD")
        b = rows(event(1, 3, {"JobId": "A"}))
        self.assertEqual(compare(b+[b[0]], b+[b[0]])["state"], "HOLD")
        self.assertEqual(compare(b+[{"gap":probe.BITS,"why":"empty"}], b+[{"gap":probe.BITS,"why":"empty"}])["state"], "HOLD")

    def test_raw_xml_projection(self):
        xml = '<Event xmlns="http://schemas.microsoft.com/win/2004/08/events/event"><System><Provider Name="Microsoft-Windows-Bits-Client"/><EventID>3</EventID><EventRecordID>1</EventRecordID><TimeCreated SystemTime="2026-12-26T00:00:01.0000000Z"/></System><EventData><Data Name="JobId">A</Data><Data Name="Unknown">private</Data></EventData></Event>'
        result = probe.xml_record({"log":probe.BITS,"xml":base64.b64encode(xml.encode()).decode()})
        self.assertEqual(result["data"], {"jobid":"A"})
        self.assertEqual(compare(rows(event(1,3,{"JobId":"A"})),rows(result))["state"],"NO_RELATION")


if __name__ == "__main__":
    unittest.main()
