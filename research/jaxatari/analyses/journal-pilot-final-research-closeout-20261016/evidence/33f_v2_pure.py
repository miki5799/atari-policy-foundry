"""Exact source-selected v2 pure functions; no v2 launcher/source gate is imported."""
import math
import statistics

def require(value, message):
    if not value:
        raise ValueError(message)


def study_configuration(exported, c):
    """Explicit study selection over the unchanged exporter's game defaults.

    Root must use and freeze these selected values for eventual real run
    configs; the disabled previews exercise this same pure configuration step.
    No launcher, context probe or provider request is invoked here.
    """
    selected = dict(exported)
    selected.update(model=c["model"]["model"], reasoning_effort=c["model"]["reasoning_effort"])
    require(selected["model"] == "gpt-6.1-sol" and selected["reasoning_effort"] == "xhigh",
            "Declared journal-v2 model/reasoning selection")
    return selected


def typed_seeds(seeds):
    return (isinstance(seeds, list) and len(seeds) == 4 and len(set(seeds)) == 4 and
            all(type(seed) is int and 0 <= seed < 2**32 for seed in seeds))


def reduce_planned(c, records, allocations, scoring):
    """Pure reduction. Actual allocation/identity evidence is a separate input.

    Every planned slot is emitted, including absent runs. The frozen native
    helper recomputes panel eligibility; declared status/mean and legacy mean
    fields cannot promote a prefix to primary. Reporting errors stay independent.
    """
    slots = c["design"]["planned_learners"]
    require(len(slots) == 6 and len({s["learner_slot"] for s in slots}) == 6,
            "Exactly six unique predeclared learner slots")
    planned = {s["learner_slot"]: s for s in slots}
    seen = {}
    for record in records:
        key = record["learner_slot"]
        require(key in planned and key not in seen, "Unknown or duplicate learner slot")
        seen[key] = record
    require(set(allocations) <= {"B1", "B2", "B3"}, "Unknown allocation block")
    used = set()
    used_runs = set()
    for block, allocation in allocations.items():
        seeds = allocation["seeds"]
        require(allocation.get("state") == "allocated" and typed_seeds(seeds) and
                not used.intersection(seeds), "Typed disjoint allocated private panels")
        require(isinstance(allocation.get("root_reservation_sha256"), str) and
                len(allocation["root_reservation_sha256"]) == 64 and
                set(allocation["root_reservation_sha256"]) <= set("0123456789abcdef"),
                "Explicit allocation receipt digest")
        runs = allocation.get("actual_run_ids", {})
        require(set(runs) == {"control", "journal_instruction"} and
                all(type(run) is str and run for run in runs.values()) and
                len(set(runs.values())) == 2 and not used_runs.intersection(runs.values()),
                "Two distinct allocated run IDs per block, no reuse across blocks")
        used.update(seeds)
        used_runs.update(runs.values())
    rows = []
    for slot in slots:
        row = {**slot, "record_status": "missing", "primary_mean": None,
               "score_eligible": False, "planned_denominator": 4}
        record = seen.get(slot["learner_slot"])
        if record is None:
            rows.append(row)
            continue
        row.update(record_status="present", lifecycle_status=record.get("lifecycle_status", "unknown"),
                   reported_actual_run_id=record.get("actual_run_id"),
                   costs=record.get("costs"), original_errors=record.get("errors", []))
        final = record.get("final")
        allocation = allocations.get(slot["block"])
        if not isinstance(final, dict) or allocation is None:
            row["incomplete_reason"] = "No final artifact or block allocation"
            rows.append(row)
            continue
        declared = final.get("scoring", {})
        panel = allocation["seeds"]
        require(record.get("actual_run_id") == allocation["actual_run_ids"][slot["arm"]],
                "Actual run must match its predeclared learner slot")
        row.update(state="allocated-record", actual_run_id=record["actual_run_id"],
                   root_reservation_sha256=allocation["root_reservation_sha256"])
        expected = c["common_composition"]["scoring_contract"]
        require(declared.get("contract") == expected and declared.get("expected_seeds") == panel,
                "Final contract/panel must match predeclared allocation")
        recomputed = scoring.scored_panel(final.get("episodes", []), expected_seeds=panel,
            native_frame_horizon=200000, max_decisions=50000, action_repeat=4,
            frozen_policy_unchanged=final.get("runtime_and_policy_unchanged") is True,
            learner_status=final.get("learner_status", "unknown"),
            reporting_errors=final.get("reporting_errors", []))
        score = recomputed["scoring"]
        for key in ("status", "primary_mean", "valid_n", "planned_denominator",
                    "invalid_or_unrecorded", "panel_identity_complete"):
            require(type(declared.get(key)) is type(score[key]) and declared[key] == score[key],
                    "Declared/recomputed scoring mismatch: " + key)
        complete = score["status"] == "complete"
        value = score["primary_mean"]
        require(not complete or type(value) in (int, float) and math.isfinite(value),
                "Complete primary must be finite numeric")
        row.update(score_eligible=complete, primary_mean=value if complete else None,
                   valid_n=score["valid_n"], missing_or_invalid_n=score["invalid_or_unrecorded"],
                   gameplay_status=recomputed["gameplay_status"],
                   reporting_status=recomputed["reporting_status"],
                   reporting_errors=recomputed["reporting_errors"],
                   natural_subset=recomputed["natural_returns"],
                   available_case_mean=score["available_case_mean"])
        rows.append(row)
    pairs = []
    for block in ("B1", "B2", "B3"):
        pair = [r for r in rows if r["block"] == block]
        a = next(r for r in pair if r["arm"] == "control")
        b = next(r for r in pair if r["arm"] == "journal_instruction")
        complete = a["score_eligible"] and b["score_eligible"]
        pairs.append({"block": block, "complete": complete,
                      "difference": b["primary_mean"] - a["primary_mean"] if complete else None})
    differences = [p["difference"] for p in pairs if p["complete"]]
    return {"planned_learner_n": 6, "recorded_learner_n": len(seen),
        "missing_learner_n": 6 - len(seen), "eligible_learner_n": sum(r["score_eligible"] for r in rows),
        "planned_pair_n": 3, "complete_pair_n": len(differences), "learners": rows, "pairs": pairs,
        "primary_mean_paired_difference": statistics.mean(differences) if len(differences) == 3 else None,
        "available_complete_pair_mean": statistics.mean(differences) if differences else None,
        "available_pair_scope": "Descriptive complete-pair subset; missingness may select results; never full-study primary.",
        "statistical_unit": "independent learner pair; final episodes are nested, no powered superiority claim"}


