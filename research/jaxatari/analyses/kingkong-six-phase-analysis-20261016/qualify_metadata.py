#!/usr/bin/env python3
"""Three bounded metadata-only counterexamples; no Environment or Worker."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[4]
PATH = ROOT / "tools/analyze_kingkong_public_variation.py"


def load():
    require_clean = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)
    if require_clean:
        raise ValueError("Commit source first")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if subprocess.check_output(["git", "show", "HEAD:tools/analyze_kingkong_public_variation.py"], cwd=ROOT) != PATH.read_bytes():
        raise ValueError("Tracked analyzer bytes required")
    spec = importlib.util.spec_from_file_location("metadata_analyzer", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, commit


def object_(category, x=0, y=0):
    return {"category": category, "x": x, "y": y, "width": 2, "height": 2,
            "hud": False, "orientation": None, "value": None}


def obs(step, variant):
    items = [object_("Player")]
    if variant == "A" and step == 1:
        items.append(object_("Bomb", 42, 26))  # rectangle gaps exactly 40/24
    if variant == "B":
        items.append(object_("Princess", 10 + step, 10))
        if step == 2:
            items.append(object_("MagicBomb", 2, 2))  # no common successor
    return {"objects": items, "episode_step": step}


def fixtures(a):
    cases = []
    journal = []
    clock = 0
    known = 0

    def emit(kind, **value):
        nonlocal clock
        journal.append({"event": kind, "sequence": len(journal), "recorded_monotonic": clock, **copy.deepcopy(value)})
        clock += .01

    for name, label, mode in a.PHASES:
        case = {"case_id": name, "seed_label": label, "seed": a.SEEDS[label], "mode": mode,
                "status": "completed", "rows": [], "actions": [3, 7], "native_frames": 8,
                "cleanup_errors": [], "initial": obs(0, label), "bounded_return": 30,
                "observed_prefix_return": 30, "decisions": 2, "episode_end": "natural"}
        emit("case_started", case={k: case[k] for k in ("case_id", "seed_label", "seed", "mode")})
        emit("before_reset", case_id=name, seed=case["seed"], promised_startup_frames=0)
        emit("after_reset", case_id=name, observation=case["initial"])
        for i, action in enumerate(case["actions"]):
            row = {"decision": i, "action": action, "observation_before": obs(i, label),
                   "observation_after": obs(i+1, label), "reward": 10*(i+1), "terminated": i == 1,
                   "truncated": False, "termination_reason": "game_over" if i == 1 else None,
                   "native_frames": 4, "case_native_frames": 4*(i+1)}
            emit("before_step", case_id=name, decision=i, action=action,
                 observation_before=row["observation_before"], known_native_frames=known,
                 possible_next_native_frames=4)
            known += 4
            emit("after_step", case_id=name, row=row, known_native_frames=known)
            case["rows"].append(row)
        case["public_trace_sha256"] = a.trace_signature(case)
        emit("case_finished", case={k: v for k, v in case.items() if k not in ("rows", "initial")},
             budget={"known_native_frames": known, "inflight_native_upper": 0, "maximum": a.MAX_FRAMES})
        cases.append(case)
        if len(cases) == 1:
            frozen = {"revision": a.REVISION, "source_policy_sha256": a.POLICY_SHA,
                      "reference_case": name, "reference_public_trace_sha256": case["public_trace_sha256"],
                      "actions": case["actions"], "padding_action": 0, "source": a.replay_source(case["actions"])}
            frozen_sha = a.digest(frozen)
            emit("reference_replay_frozen", file_sha256=frozen_sha,
                 replay_source_sha256=hashlib.sha256(frozen["source"].encode()).hexdigest())
    result = {"revision": a.REVISION, "status": "completed", "cases": cases,
              "planned_cases": [p[0] for p in a.PHASES], "missing_cases": [], "replay_frozen": True,
              "frozen_replay_sha256": frozen_sha, "budget": {"known_native_frames": known,
              "inflight_native_upper": 0, "maximum": a.MAX_FRAMES},
              "comparisons": [{**{k: v for k, v in a.compare(cases[2], cases[i])[0].items()
                                  if k in a.PRODUCER_COMPARISON_FIELDS}, "limitation": a.PRODUCER_LIMIT}
                              for i in (3, 5)], "relevant_variation_in_scope": True}
    return result, frozen, journal, frozen_sha


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("New output only")
    a, commit = load()
    result, frozen, journal, sha = fixtures(a)
    binding = {"source_commit": a.CLIENT, "seeds": a.SEEDS, "max_native_frames": a.MAX_FRAMES}
    report = a.analyze(result, frozen, journal, binding, frozen_sha=sha)
    assert report["status"] == "six-phase-evidence-validated"
    assert [c["relevant_variation_in_scope"] for c in report["comparisons"]] == [True, False]
    assert report["comparisons"][0]["first_relevant_bomb_difference_with_following_observation"] == 1
    assert report["comparisons"][1]["first_public_difference"] == 0
    assert report["comparisons"][1]["first_bomb_difference"] == 2
    far = copy.deepcopy(result["cases"][3])
    far["rows"][0]["observation_after"]["objects"][-1]["x"] = 43
    assert a.compare(result["cases"][2], far)[0]["relevant_variation_in_scope"] is False
    bad_hash = copy.deepcopy(result)
    bad_hash["cases"][0]["public_trace_sha256"] = "0"*64
    assert a.analyze(bad_hash, frozen, journal, binding, frozen_sha=sha)["status"] == "evidence-invalid"
    wrong_action = copy.deepcopy(result["cases"][3])
    wrong_action["actions"][0] = 0
    try:
        a.compare(result["cases"][2], wrong_action)
    except ValueError:
        pass
    else:
        raise AssertionError("Unequal executed actions were accepted")
    failed = copy.deepcopy(result["cases"][0])
    failed.update(status="failed", rows=[], actions=[], native_frames=0, bounded_return=None,
                  observed_prefix_return=0, decisions=0, error={"type": "TimeoutError", "message": "lost reply"})
    failed.pop("episode_end"); failed.pop("public_trace_sha256")
    subset = [copy.deepcopy(journal[i]) for i in (0, 1, 2, 3)]
    subset.append({"sequence": 4, "recorded_monotonic": .04, "event": "case_finished",
                   "case": {k: v for k, v in failed.items() if k not in ("rows", "initial")},
                   "budget": {"known_native_frames": 0, "inflight_native_upper": 4, "maximum": a.MAX_FRAMES}})
    partial = {"revision": a.REVISION, "status": "failed", "cases": [failed], "planned_cases": result["planned_cases"],
               "missing_cases": result["planned_cases"][1:], "budget": subset[-1]["budget"]}
    preserved = a.analyze(partial, {}, subset, binding, frozen_sha=None)
    assert preserved["status"] == "prefix-preserved" and "interpretation" not in preserved
    assert preserved["case_reports"][0]["bounded_return"] is None and preserved["budget"]["inflight_native_upper"] == 4
    evidence = {"status": "passed", "source_commit": commit,
                "analyzer_sha256": hashlib.sha256(PATH.read_bytes()).hexdigest(),
                "qualification_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "cases": {"six_phase_boundary_and_princess_only": report,
                          "original_producer_schema_without_new_analysis_fields": True,
                          "excluded_dx41_and_terminal_only_difference": True,
                          "wrong_trace_hash_rejected": True, "unequal_executed_actions_rejected": True,
                          "lost_reply_prefix_preserved": preserved},
                "actual_execution": {"game_frames": 0, "toy_frames": 0, "native_resets": 0,
                                     "workers": 0, "auth": 0, "provider_requests": 0, "reservations": 0}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as stream:
        stream.write(json.dumps(evidence, sort_keys=True, indent=2, allow_nan=False).encode()+b"\n")
    print(json.dumps({"status": "passed", "source_commit": commit, "metadata_only": True}))


if __name__ == "__main__":
    main()
