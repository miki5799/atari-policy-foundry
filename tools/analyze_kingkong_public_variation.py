#!/usr/bin/env python3
"""Read retained six-phase King Kong evidence; stdlib only, never run a policy.

No simulator imports, discovery, seed allocation, retries or watch/poll mode.
The Root's authoritative accounting and runtime postchecks remain separate.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path

REVISION = "kingkong-public-variation-six-phase-v3-raw-alias-components"
CLIENT = "5eef3127f96284290db908b9bace1c65a1573987"
ROOT = "87585956a85fe5298f0a2e0dcf86259b05bda6a0"
BINDING_SHA = "c08c96bbdf91d90e79e7fa896bce41723c49a5a8de068707d22a9bb425c327e3"
POLICY_SHA = "cea5150c7bb9d703e93fd4ef379796464296ba913a516b63063e30c163c612be"
PHASES = (("reference-policy-R", "R", "policy"), ("reset-policy-R", "R", "policy"),
          ("replay-R", "R", "replay"), ("replay-A", "A", "replay"),
          ("repeat-replay-A", "A", "replay"), ("replay-B", "B", "replay"))
SEEDS = {"R": 100001798, "A": 100001799, "B": 100001800}
OBJECT_FIELDS = {"category", "x", "y", "width", "height", "hud", "orientation", "value"}
MAX_FRAMES = 24576
PRODUCER_COMPARISON_FIELDS = {"case_id", "common_public_observations", "first_public_difference",
    "first_bomb_difference", "first_relevant_bomb_difference_with_following_observation",
    "relevant_variation_in_scope", "end_or_length_differs"}
PRODUCER_LIMIT = "Finite public exposure proxy; not collision, feedback necessity or independent learner evidence."


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def read(path):
    raw = Path(path).read_bytes()
    value = json.loads(raw, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
    return value, hashlib.sha256(raw).hexdigest()


def integer(value, lower=0, upper=None):
    return type(value) is int and value >= lower and (upper is None or value <= upper)


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def observation(value):
    require(type(value) is dict and set(value) == {"objects", "episode_step"}, "Public observation fields")
    require(integer(value["episode_step"]) and type(value["objects"]) is list, "Public observation types")
    for item in value["objects"]:
        require(type(item) is dict and set(item) == OBJECT_FIELDS, "Public object fields")
        require(type(item["category"]) is str and type(item["hud"]) is bool, "Public object types")
        require(all(type(item[k]) is int for k in ("x", "y", "width", "height")), "Public geometry types")
        require(item["width"] >= 0 and item["height"] >= 0, "Public geometry extents")
        require(all(item[k] is None or type(item[k]) is int for k in ("orientation", "value")), "Public optional values")
    return value


def canonical(value):
    observation(value)
    return {"episode_step": value["episode_step"], "objects": sorted(value["objects"], key=encoded)}


def trace_signature(case):
    return digest({"initial": canonical(case["initial"]), "rows": [
        {**{key: row[key] for key in ("action", "reward", "terminated", "truncated", "termination_reason", "native_frames")},
         "observation_after": canonical(row["observation_after"])} for row in case["rows"]]})


def validate_case(case, index):
    name, label, mode = PHASES[index]
    require((case["case_id"], case["seed_label"], case["seed"], case["mode"]) ==
            (name, label, SEEDS[label], mode) and type(case["seed"]) is int, "Case identity/order")
    require(case["status"] in ("completed", "failed"), "Case status")
    rows = case["rows"]
    require(type(rows) is list and len(rows) <= 1024, "Case row count")
    require(case["decisions"] == len(rows) and type(case["decisions"]) is int, "Case decision accounting")
    require(type(case["cleanup_errors"]) is list, "Cleanup dimension")
    before = case["initial"]
    if before is not None:
        require(observation(before)["episode_step"] == 0, "Step-zero initial observation")
    require(before is not None or not rows, "Rows require initial observation")
    frames, total, ended = 0, 0, False
    for decision, row in enumerate(rows):
        require(not ended and type(row["decision"]) is int and row["decision"] == decision, "Row order/end")
        require(integer(row["action"], 0, 17), "Action")
        require(encoded(observation(row["observation_before"])) == encoded(before), "Input/successor chain")
        after = observation(row["observation_after"])
        require(after["episode_step"] == decision + 1, "Successor step")
        require(number(row["reward"]), "Finite reward")
        require(type(row["terminated"]) is bool and type(row["truncated"]) is bool and
                not (row["terminated"] and row["truncated"]), "End flag types/conflict")
        expected = "game_over" if row["terminated"] else "decision_guard" if row["truncated"] else None
        require(row["termination_reason"] == expected, "End reason")
        require(integer(row["native_frames"], 1, 4), "Native step accounting")
        require(row["terminated"] or row["native_frames"] == 4, "Only natural terminal step may be partial")
        require(not row["truncated"] or decision == 1023, "Exact declared horizon")
        frames += row["native_frames"]
        total += row["reward"]
        require(type(row["case_native_frames"]) is int and row["case_native_frames"] == frames, "Cumulative case frames")
        ended = row["terminated"] or row["truncated"]
        before = after
    require(case["actions"] == [r["action"] for r in rows] and all(type(a) is int for a in case["actions"]), "Executed action record")
    require(number(case["observed_prefix_return"]) and case["observed_prefix_return"] == total, "Prefix return")
    require(integer(case["native_frames"], frames, 4096), "Case cost")
    # A response may have been charged/observed before failing validation and
    # becoming a retained row. It is a partial effect, never a completed return.
    require(case["native_frames"] - frames <= (0 if case["status"] == "completed" else 4), "Unrowed known effect bound")
    computed = trace_signature(case) if case["initial"] is not None else None
    if case["status"] == "completed":
        require(rows and ended, "Completed case needs natural end or full horizon")
        end = "natural" if rows[-1]["terminated"] else "horizon"
        require(case["episode_end"] == end, "Episode end class")
        require(end != "horizon" or (len(rows) == 1024 and frames == 4096), "Complete horizon")
        require(number(case["bounded_return"]) and case["bounded_return"] == total, "Completed bounded return")
        require(case["public_trace_sha256"] == computed, "Public trace hash")
    else:
        require(case["bounded_return"] is None, "Failed prefix is not a completed return")
    return {"case_id": name, "seed": SEEDS[label], "mode": mode, "status": case["status"],
            "decisions": len(rows), "row_native_frames": frames, "known_native_frames": case["native_frames"],
            "observed_prefix_return": total, "bounded_return": case["bounded_return"],
            "episode_end": case.get("episode_end"), "last_end_flags": {k: rows[-1][k] for k in
                ("terminated", "truncated", "termination_reason")} if rows else None,
            "computed_public_trace_sha256": computed, "claimed_public_trace_sha256": case.get("public_trace_sha256"),
            "cleanup_errors": case["cleanup_errors"], "error": case.get("error"), "journal_error": case.get("journal_error")}


def observations(case):
    return [case["initial"]] + [row["observation_after"] for row in case["rows"]]


def boxes(obs, categories):
    return sorted([[o["category"], o["x"], o["y"], o["width"], o["height"]]
                   for o in obs["objects"] if o["category"] in categories], key=encoded)


def exposure(obs):
    witnesses = []
    for player in boxes(obs, {"Player"}):
        for hazard in boxes(obs, {"Bomb", "MagicBomb"}):
            _, x, y, w, h = player
            _, hx, hy, hw, hh = hazard
            dx, dy = max(x - hx - hw, hx - x - w, 0), max(y - hy - hh, hy - y - h, 0)
            if dx <= 40 and dy <= 24:
                witnesses.append({"player": player, "hazard": hazard, "dx": dx, "dy": dy})
    return witnesses


def changed_categories(a, b):
    categories = {o["category"] for o in a["objects"] + b["objects"]}
    return sorted(k for k in categories if sorted([o for o in a["objects"] if o["category"] == k], key=encoded)
                  != sorted([o for o in b["objects"] if o["category"] == k], key=encoded))


def compare(reference, other):
    left, right = observations(reference), observations(other)
    common = min(len(left), len(right))
    actions_equal = reference["actions"][:common-1] == other["actions"][:common-1]
    require(actions_equal, "Seed attribution requires equal actually executed common actions")
    public = hazard = relevant = None
    for i in range(common):
        if public is None and canonical(left[i]) != canonical(right[i]):
            public = i
        different_bombs = boxes(left[i], {"Bomb", "MagicBomb"}) != boxes(right[i], {"Bomb", "MagicBomb"})
        if different_bombs and hazard is None:
            hazard = i
        if different_bombs and relevant is None and (exposure(left[i]) or exposure(right[i])) and i + 1 < common:
            relevant = i
    report = {"case_id": other["case_id"], "common_public_observations": common,
              "common_executed_actions": common - 1, "common_executed_actions_equal": actions_equal,
              "first_public_difference": public, "first_bomb_difference": hazard,
              "first_relevant_bomb_difference_with_following_observation": relevant,
              "relevant_variation_in_scope": relevant is not None,
              "end_or_length_differs": (reference["episode_end"], len(left)) != (other["episode_end"], len(right))}
    details = {"first_public_difference_categories": changed_categories(left[public], right[public]) if public is not None else [],
               "variant_replay_repeated": other["case_id"] == "replay-A", "relevant_witness": None}
    if relevant is not None:
        details["relevant_witness"] = {"observation_index": relevant,
            "left_bombs": boxes(left[relevant], {"Bomb", "MagicBomb"}),
            "right_bombs": boxes(right[relevant], {"Bomb", "MagicBomb"}),
            "left_exposure": exposure(left[relevant]), "right_exposure": exposure(right[relevant]),
            "following_common_action": reference["actions"][relevant],
            "left_following_public_sha256": digest(canonical(left[relevant+1])),
            "right_following_public_sha256": digest(canonical(right[relevant+1]))}
    return report, details


def replay_source(actions):
    return ("class Policy:\n" f"    actions = {tuple(actions)!r}\n"
            "    def __init__(self): self.reset()\n" "    def reset(self): self.index = 0\n"
            "    def act(self, observation):\n"
            "        a = self.actions[self.index] if self.index < len(self.actions) else 0\n"
            "        self.index += 1\n" "        return a\n")


def audit_journal(rows, cases, frozen_sha):
    require([r["sequence"] for r in rows] == list(range(len(rows))) and
            all(type(r["sequence"]) is int and number(r["recorded_monotonic"]) for r in rows), "Journal sequence/types")
    require(all(a["recorded_monotonic"] <= b["recorded_monotonic"] for a, b in zip(rows, rows[1:])), "Journal time order")
    indexed = defaultdict(list)
    frozen_index = None
    for index, entry in enumerate(rows):
        kind = entry["event"]
        require(kind in {"case_started", "before_reset", "after_reset", "before_step", "after_step", "case_finished", "reference_replay_frozen"}, "Journal event kind")
        if kind == "reference_replay_frozen":
            require(frozen_index is None and entry["file_sha256"] == frozen_sha, "Journal frozen replay")
            frozen_index = index
        else:
            name = entry["case"]["case_id"] if kind in {"case_started", "case_finished"} else entry["case_id"]
            indexed[name].append((index, entry))
    require(set(indexed) == {c["case_id"] for c in cases}, "Journal case set")
    known_before = 0
    previous_case_end = -1
    for case in cases:
        entries = indexed[case["case_id"]]
        kinds = [e["event"] for _, e in entries]
        require(entries[0][0] > previous_case_end, "Journal case chronology")
        previous_case_end = entries[-1][0]
        require(kinds[0] == "case_started", "Journal case start")
        require([e["row"] for _, e in entries if e["event"] == "after_step"] == case["rows"], "Journal retained rows")
        intents = [e for _, e in entries if e["event"] == "before_step"]
        require(len(case["rows"]) <= len(intents) <= len(case["rows"]) + 1, "Journal inflight intent bound")
        for row, intent in zip(case["rows"], intents):
            require((intent["decision"], intent["action"], intent["observation_before"], intent["possible_next_native_frames"])
                    == (row["decision"], row["action"], row["observation_before"], 4), "Journal intent/response")
            require(type(intent["known_native_frames"]) is int and intent["known_native_frames"] ==
                    known_before + row["case_native_frames"] - row["native_frames"], "Journal pre-effect cost")
        for _, entry in entries:
            if entry["event"] == "after_step":
                require(type(entry["known_native_frames"]) is int and entry["known_native_frames"] ==
                        known_before + entry["row"]["case_native_frames"], "Journal post-effect cost")
        if case["status"] == "completed":
            require(kinds == ["case_started", "before_reset", "after_reset"] +
                    [kind for _ in case["rows"] for kind in ("before_step", "after_step")] + ["case_finished"], "Completed journal event order")
            require(next(e for _, e in entries if e["event"] == "after_reset")["observation"] == case["initial"], "Journal reset observation")
            reset = next(e for _, e in entries if e["event"] == "before_reset")
            require(reset["seed"] == case["seed"] and type(reset["seed"]) is int
                    and reset["promised_startup_frames"] == 0, "Journal reset seed/startup")
            summary = entries[-1][1]["case"]
            require(summary == {k: v for k, v in case.items() if k not in ("rows", "initial")}, "Journal case summary")
            settled = entries[-1][1]["budget"]
            require(settled["known_native_frames"] == known_before + case["native_frames"]
                    and settled["inflight_native_upper"] == 0 and settled["maximum"] == MAX_FRAMES,
                    "Journal case budget")
        if case["mode"] == "replay":
            require(frozen_index is not None and frozen_index < entries[0][0], "Reference persisted before replay arm")
        known_before += case["native_frames"]
    return {"records": len(rows), "frozen_replay_record_index": frozen_index, "retained_rows_and_intents_agree": True}


def analyze(result, frozen, journal, binding, *, frozen_sha):
    require(binding["source_commit"] == CLIENT and binding["seeds"] == SEEDS and binding["max_native_frames"] == MAX_FRAMES,
            "Selected binding identity")
    require(result["revision"] == REVISION and result["planned_cases"] == [p[0] for p in PHASES], "Series revision/plan")
    cases = result["cases"]
    require(type(cases) is list and len(cases) <= 6, "Series case count")
    case_reports, errors = [], []
    for i, case in enumerate(cases):
        try:
            case_reports.append(validate_case(case, i))
        except (ValueError, KeyError, TypeError) as error:
            errors.append({"case_index": i, "error": str(error)})
    require(result["missing_cases"] == [p[0] for p in PHASES[len(cases):]], "Missing case accounting")
    budget = result["budget"]
    require(integer(budget["known_native_frames"], 0, MAX_FRAMES) and integer(budget["inflight_native_upper"], 0, 4)
            and budget["maximum"] == MAX_FRAMES and type(budget["maximum"]) is int
            and budget["known_native_frames"] + budget["inflight_native_upper"] <= MAX_FRAMES, "Series frame ceiling")
    require(budget["known_native_frames"] == sum(c["native_frames"] for c in cases), "Series/case known frame sum")
    output = {"status": "evidence-invalid" if errors else "prefix-preserved", "case_reports": case_reports,
              "case_validation_errors": errors, "source_status": result["status"], "source_error": result.get("error"),
              "budget": budget, "missing_cases": result["missing_cases"], "reproduction": {}, "comparisons": [],
              "journal": None, "all_six_case_evidence_valid": False}
    if errors:
        return output
    if cases and cases[0]["status"] == "completed":
        reference = cases[0]
        require(result["replay_frozen"] is True and result["frozen_replay_sha256"] == frozen_sha, "Frozen replay file hash")
        require(frozen["revision"] == REVISION and frozen["source_policy_sha256"] == POLICY_SHA
                and frozen["reference_case"] == reference["case_id"]
                and frozen["reference_public_trace_sha256"] == trace_signature(reference)
                and frozen["actions"] == reference["actions"] and frozen["padding_action"] == 0
                and frozen["source"] == replay_source(reference["actions"]), "Immutable original reference replay")
        for case in cases[2:]:
            require(case["actions"] == [reference["actions"][i] if i < len(reference["actions"]) else 0
                                        for i in range(len(case["actions"]))], "Actual replay actions/NOOP padding")
    output["journal"] = audit_journal(journal, cases, frozen_sha)
    if result["status"] != "completed":
        return output
    require(len(cases) == 6 and all(c["status"] == "completed" and not c["cleanup_errors"] and not c.get("journal_error") for c in cases)
            and budget["inflight_native_upper"] == 0, "Completed series needs six valid cases/no pending effect")
    r_hashes = [trace_signature(c) for c in cases[:3]]
    a_hashes = [trace_signature(c) for c in cases[3:5]]
    require(len(set(r_hashes)) == 1 and len(set(a_hashes)) == 1, "Exact R/A canonical public trace reproduction")
    output["reproduction"] = {"R_policy_reset_replay_equal": True, "A_replay_repeat_equal": True,
        "R_trace_sha256": r_hashes[0], "A_trace_sha256": a_hashes[0],
        "R_ordered_public_inputs_equal": all(observations(cases[0]) == observations(c) for c in cases[1:3]),
        "A_ordered_public_inputs_equal": observations(cases[3]) == observations(cases[4]), "B_repetitions": 1}
    computed = [compare(cases[2], cases[i]) for i in (3, 5)]
    for claimed, (actual, _) in zip(result["comparisons"], computed):
        # The producer predates this analyzer's explicit common-action counters.
        # Recompute those counters without demanding fields it never emitted.
        require(set(claimed) == PRODUCER_COMPARISON_FIELDS | {"limitation"}
                and claimed["limitation"] == PRODUCER_LIMIT, "Selected producer comparison schema")
        require(all(type(claimed[k]) is type(actual[k]) and claimed[k] == actual[k]
                    for k in PRODUCER_COMPARISON_FIELDS), "Recomputed comparison differs")
    require(len(result["comparisons"]) == 2, "Exactly predeclared R/A and R/B comparisons")
    relevant = any(actual["relevant_variation_in_scope"] for actual, _ in computed)
    require(type(result["relevant_variation_in_scope"]) is bool and result["relevant_variation_in_scope"] == relevant,
            "Series relevance flag")
    output.update(status="six-phase-evidence-validated", all_six_case_evidence_valid=True,
                  comparisons=[{**actual, **details} for actual, details in computed],
                  relevant_variation_in_scope=relevant,
                  interpretation={"O07": "Relevant public hazard variation observed within this horizon." if relevant else
                                  "No predeclared relevant public hazard variation observed within this horizon.",
                    "O08": "Open: no closed-loop policy on A/B was compared with replay.",
                    "O24": "Evidence for this selected King Kong binding only; no new Pong/Asterix qualification or learner run.",
                    "O27": "King Kong is a candidate for a separately declared observation-dependence comparison." if relevant else
                           "Defer King Kong for variation-dependent comparisons; deterministic reproduction remains useful.",
                    "extension": "No automatic additional starts, longer horizon, retries or policy changes."})
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--binding", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.exists(), "Never overwrite an analysis")
    result, result_sha = read(args.result)
    binding, binding_sha = read(args.binding)
    require(binding_sha == BINDING_SHA, "Exact peer-reviewed frozen binding required")
    frozen_path, journal_path = args.result.parent / "frozen-replay.json", args.result.parent / "journal.jsonl"
    frozen, frozen_sha = read(frozen_path) if frozen_path.exists() else ({}, None)
    journal_raw = journal_path.read_bytes()
    journal = [json.loads(line) for line in journal_raw.splitlines()]
    report = {"analyzer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "source_pins": {"root": ROOT, "client": CLIENT},
              "inputs": {"result": {"path": str(args.result.resolve()), "sha256": result_sha},
                         "binding": {"path": str(args.binding.resolve()), "sha256": binding_sha},
                         "frozen_replay_sha256": frozen_sha, "journal_sha256": hashlib.sha256(journal_raw).hexdigest()},
              "limits": ["Retained public traces only; Root runtime postchecks and authoritative Broker settlement are separate.",
                         "Finite Bomb/MagicBomb rectangle-gap proxy dx<=40, dy<=24 plus a common successor; no collision or necessity claim.",
                         "A is repeated; B is a single diagnostic case. Seed labels are not independent learner replications.",
                         "No adaptive-policy benefit, global determinism, final performance or automatic horizon extension claim."],
              "review_execution": {"native_frames": 0, "native_resets": 0, "workers": 0, "auth_or_provider_requests": 0}}
    try:
        report["analysis"] = analyze(result, frozen, journal, binding, frozen_sha=frozen_sha)
    except (ValueError, KeyError, TypeError) as error:
        report["analysis"] = {"status": "evidence-invalid", "error": type(error).__name__ + ": " + str(error)}
    with args.output.open("xb") as stream:
        stream.write(json.dumps(report, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n")
    print(json.dumps({"status": report["analysis"]["status"], "output": str(args.output.resolve())}))


if __name__ == "__main__":
    main()
