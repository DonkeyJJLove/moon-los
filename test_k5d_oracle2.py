"""K5D-O2: preregistered generated comparison of two independent oracles."""
import random
import time
import unittest

from research.r27.k5d_oracle2 import enumerate_chains
from research.r27.k5d_reference import evaluate_scenario


SEED = 27012027
SCENARIOS = 4096
VALID_TRANSFORMS = {0, 1, 2, 10}


def _bridge(scenario, kind, record, stamp, **identities):
    row = dict(scenario_id=scenario, kind="bridge", bridge=kind,
               record=record, time=stamp, provenance_id=f"p-{scenario}-{record}",
               provenance_verified=True, authority_id="authority-a",
               generation_id="generation-1")
    row.update(identities)
    return row


def _base(index):
    scenario = f"generated-{index}"
    return [
        _bridge(scenario, "job_transfer", 1, 10, job_id="job-1", transfer_id="transfer-1"),
        _bridge(scenario, "transfer_object", 2, 20, transfer_id="transfer-1", object_id="object-1"),
        _bridge(scenario, "object_consumer", 3, 30, object_id="object-1", consumer_id="consumer-1"),
    ]


def _case(index, transform, rng):
    rows = _base(index)
    if transform == 2:
        rows.append(dict(rows[1]))
    elif transform == 3:
        rows[1].pop("object_id")
    elif transform == 4:
        rows.append(dict(rows[1], object_id="object-conflict"))
    elif transform == 5:
        rows[1]["authority_id"] = "authority-b"
    elif transform == 6:
        rows[1]["generation_id"] = "generation-2"
    elif transform == 7:
        rows[1]["time"] = 5
    elif transform == 8:
        rows[0]["record"], rows[1]["record"] = rows[1]["record"], rows[0]["record"]
    elif transform == 9:
        scenario = rows[0]["scenario_id"]
        rows = [dict(scenario_id=scenario, kind="model", record=1, time=10,
                     provenance_id="model", provenance_verified=False,
                     job_id="job-1", transfer_id="transfer-1",
                     object_id="object-1", consumer_id="consumer-1")]
    elif transform == 10:
        scenario = rows[0]["scenario_id"]
        rows.append(dict(scenario_id=scenario, kind="identity", record=4, time=40,
                         provenance_id="decoy", provenance_verified=True,
                         name="same", path="same.exe"))
    elif transform == 11:
        scenario = rows[0]["scenario_id"]
        rows.append(dict(_bridge(scenario, "job_transfer", 4, 40,
                                 job_id="job-1", transfer_id="transfer-2"),
                         generation_id="generation-2"))
    rng.shuffle(rows)
    return rows


def _primary(result):
    chains = tuple(sorted((c["job_id"], c["transfer_id"], c["object_id"],
                           c["consumer_id"], c["authority_id"], c["generation_id"],
                           tuple(c["records"])) for c in result["chains"]))
    return ("LOCAL_CHAIN_HOLD" if chains else "HOLD", chains,
            bool(result["effect_verified"]), bool(result["actor_verified"]))


def _secondary(result):
    return (result["decision"], result["chains"], result["effect"], result["actor"])


class K5DOracle2(unittest.TestCase):
    def test_4096_generated_scenarios_match_frozen_reference(self):
        rng = random.Random(SEED)
        started = time.process_time()
        accepted = holds = 0
        for index in range(SCENARIOS):
            transform = rng.randrange(12)
            rows = _case(index, transform, rng)
            first = _primary(evaluate_scenario(rows))
            second = _secondary(enumerate_chains(rows))
            self.assertEqual(first, second,
                             msg=f"scenario={index} transform={transform} rows={rows!r}")
            expected = transform in VALID_TRANSFORMS
            self.assertEqual(bool(first[1]), expected,
                             msg=f"unexpected boundary scenario={index} transform={transform}")
            accepted += bool(first[1])
            holds += not bool(first[1])
        self.assertEqual(accepted + holds, SCENARIOS)
        self.assertGreater(accepted, 0)
        self.assertGreater(holds, 0)
        self.assertGreaterEqual(time.process_time() - started, 0.0)

    def test_input_permutations_do_not_change_either_oracle(self):
        rng = random.Random(SEED)
        baseline = _base(9999)
        expected = _primary(evaluate_scenario(baseline))
        for _ in range(120):
            rows = list(baseline)
            rng.shuffle(rows)
            self.assertEqual(_primary(evaluate_scenario(rows)), expected)
            self.assertEqual(_secondary(enumerate_chains(rows)), expected)


if __name__ == "__main__":
    unittest.main()
