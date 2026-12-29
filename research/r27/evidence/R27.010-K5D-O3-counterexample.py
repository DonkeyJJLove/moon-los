"""Frozen K5D-O3 metamorphic counterexample; public synthetic data only."""
import itertools
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from research.r27.k5d_oracle2 import enumerate_chains
from research.r27.k5d_reference import evaluate_scenario


def bridge(kind, record, stamp, authority, generation, **ids):
    row = dict(scenario_id="o3", kind="bridge", bridge=kind, record=record,
               time=stamp, provenance_id=f"source-{record}",
               provenance_verified=True, authority_id=authority,
               generation_id=generation)
    row.update(ids)
    return row


def chain(offset, label, authority, generation):
    return [
        bridge("job_transfer", offset + 1, offset * 10 + 10, authority, generation,
               job_id=f"job-{label}", transfer_id=f"transfer-{label}"),
        bridge("transfer_object", offset + 2, offset * 10 + 20, authority, generation,
               transfer_id=f"transfer-{label}", object_id=f"object-{label}"),
        bridge("object_consumer", offset + 3, offset * 10 + 30, authority, generation,
               object_id=f"object-{label}", consumer_id=f"consumer-{label}"),
    ]


def primary_count(rows):
    return len(evaluate_scenario(rows)["chains"])


def secondary_count(rows):
    return len(enumerate_chains(rows)["chains"])


def main():
    started = time.process_time()
    left = chain(0, "a", "authority-a", "generation-a")
    right = chain(3, "b", "authority-b", "generation-b")
    union = left + right

    results = {}
    results["D1"] = dict(
        component_counts=[primary_count(left), primary_count(right)],
        primary_union=primary_count(union),
        secondary_union=secondary_count(union),
        expected_union=2,
    )
    results["D1"]["pass"] = (
        results["D1"]["component_counts"] == [1, 1] and
        results["D1"]["primary_union"] == 2 and
        results["D1"]["secondary_union"] == 2
    )

    shared = chain(3, "b", "authority-b", "generation-b")
    shared[0]["transfer_id"] = "transfer-a"
    shared[1]["transfer_id"] = "transfer-a"
    results["D2"] = dict(primary=primary_count(left + shared),
                         secondary=secondary_count(left + shared), expected=0)
    results["D2"]["pass"] = results["D2"]["primary"] == results["D2"]["secondary"] == 0

    reused = chain(3, "b", "authority-b", "generation-b")
    reused[1]["object_id"] = "object-a"
    reused[2]["object_id"] = "object-a"
    results["D3"] = dict(primary=primary_count(left + reused),
                         secondary=secondary_count(left + reused), expected=0)
    results["D3"]["pass"] = results["D3"]["primary"] == results["D3"]["secondary"] == 0

    effects = left + [
        dict(scenario_id="o3", kind="effect", record=7, time=40,
             provenance_id="effect-a", provenance_verified=True,
             authority_id="authority-a", generation_id="generation-a",
             object_id="object-a", effect="completed"),
        dict(scenario_id="o3", kind="effect", record=8, time=41,
             provenance_id="effect-b", provenance_verified=True,
             authority_id="authority-a", generation_id="generation-a",
             object_id="object-a", effect="failed"),
    ]
    effect_result = evaluate_scenario(effects)
    results["E1"] = dict(chains=len(effect_result["chains"]),
                         effect=effect_result["effect_verified"])
    results["E1"]["pass"] = (
        results["E1"]["chains"] == 1 and results["E1"]["effect"] is False
    )

    actors = left + [
        dict(scenario_id="o3", kind="attribution", record=7, time=40,
             provenance_id="actor-a", provenance_verified=True,
             authority_id="authority-a", generation_id="generation-a",
             object_id="object-a", actor_id="actor-one"),
        dict(scenario_id="o3", kind="attribution", record=8, time=41,
             provenance_id="actor-b", provenance_verified=True,
             authority_id="authority-a", generation_id="generation-a",
             object_id="object-a", actor_id="actor-two"),
    ]
    actor_result = evaluate_scenario(actors)
    results["A1"] = dict(chains=len(actor_result["chains"]),
                         actor=actor_result["actor_verified"])
    results["A1"]["pass"] = (
        results["A1"]["chains"] == 1 and results["A1"]["actor"] is False
    )

    invariant = 0
    for rows in itertools.permutations(union):
        if primary_count(list(rows)) == secondary_count(list(rows)) == 2:
            invariant += 1
    results["P1"] = {"permutations": 720, "passing": invariant,
                     "expected": 720, "pass": invariant == 720}

    passed = sum(value["pass"] for value in results.values())
    report = dict(status="VERIFIED" if passed == len(results) else "FALSIFIED",
                  passed=passed, total=len(results), results=results,
                  cpu_ms=round((time.process_time() - started) * 1000, 3),
                  model_calls=0, http_requests=0, host_reads=0)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report["status"] == "VERIFIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
