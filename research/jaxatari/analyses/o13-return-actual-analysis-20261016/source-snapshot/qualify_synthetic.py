#!/usr/bin/env python3
"""Exactly three source-only prepared synthetic groups; disabled until --qualify."""
import argparse
import contextlib
import copy
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import traceback

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
LEAF_SOURCE = "47dfea900c668865ccde4c707f4f4a5cf0b669a6"
FRAME_FIELDS = ("charged_native_frames", "observed_native_frames", "completed_native_frames", "uncertain_native_frames_upper_bound")
FIXED = ((0, 0, "original", 100001796), (1, 0, "bypass", 100001796),
         (2, 1, "bypass", 100001797), (3, 1, "original", 100001797))


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, document):
    raw = (json.dumps(document, allow_nan=False, sort_keys=True) + "\n").encode()
    path.write_bytes(raw)
    return raw


def reference(path):
    raw = path.read_bytes()
    return {"path": str(path), "sha256": digest(raw), "bytes": len(raw)}


def observation(step, *, x=50, y=80, lives=3, oxygen=64, divers=0, player=True, patrol=None):
    def item(category, xpos, ypos, width, height, hud, value=None):
        return {"category": category, "x": xpos, "y": ypos, "width": width,
                "height": height, "hud": hud, "orientation": None, "value": value}
    objects = [item(name, 0, 0, 1, 1, True, val) for name, val in
               (("Lives", lives), ("OxygenBar", oxygen), ("CollectedDivers", divers))]
    if player:
        objects.append(item("Player", x, y, 8, 8, False))
    if patrol is not None:
        objects.append(item("SurfaceSubmarine", patrol, 40, 8, 8, False))
    return {"episode_step": step, "objects": objects}


def public_raw(obs, *, actions=None, frames=None, rewards=None, ends=None):
    n = len(obs) - 1
    actions, frames = actions or [0] * n, frames or [4] * n
    rewards, ends = rewards or [0] * n, ends or [None] * n
    lines = [{"initial_observation": obs[0]}]
    for i in range(n):
        lines.append({"observation_before": obs[i], "observation_after": obs[i + 1], "action": actions[i],
                      "transition": {"native_frames": frames[i], "reward": rewards[i],
                                     "terminated": ends[i] == "game_over", "truncated": ends[i] == "decision_guard",
                                     "termination_reason": ends[i]}, "reconstructed_return_activation": None})
    plain = b"".join((json.dumps(row, allow_nan=False) + "\n").encode() for row in lines)
    return gzip.compress(plain, mtime=0)


def fixture_four(directory, mutate=None):
    directory.mkdir()
    slots, costs = [], []
    for index, pair, mode, seed in FIXED:
        case = directory / ("case" + str(index)); case.mkdir()
        reward = (7, 7, 9, 4)[index]
        result = {"contract_id": "seaquest-return-skill-v1", "index": index, "pair": pair, "mode": mode, "seed": seed,
                  "verification": {"source_commit": LEAF_SOURCE, "runtime_manifest_sha256": "a" * 64},
                  "gameplay_status": "completed", "technical_status": "awaiting_root_commit", "cleanup_status": "complete",
                  "reporting_status": "pending_write_ack", "worker_closure": "selected_worker_close_wait_returned",
                  "observed_prefix_return": reward, "bounded_return": reward, "episode_end": "game_over",
                  "confirmed_native_frames": 4, "decisions": 1, "uncertain_native_frames_upper_bound": 0,
                  "pending_effect": None, "primary_error": None, "extra_errors": [], "return_eligible": True}
        trace = public_raw([observation(0), observation(1)], rewards=[reward], ends=["game_over"])
        if mutate:
            result, trace = mutate(index, result, trace)
        result_path, trace_path = case / "result.json", case / "public.jsonl.gz"
        result_raw = write(result_path, result); trace_path.write_bytes(trace)
        ack = {**result, "leaf_result_write_acknowledged": True, "result_sha256": digest(result_raw)}
        write(case / "stdout.txt", ack)
        write(case / "outer-result.json", {"evaluator_exit_code": 0, "known_process_group_empty": True,
                                          "deadline_reached": False, "elapsed_seconds": 2.5,
                                          "remaining_live_process_group_members": [], "identity": {"source_commit": LEAF_SOURCE},
                                          "command": ["synthetic-collector.py", "--execute-case", str(index)]})
        progress = [{"phase": "before_step", "decision": 0, "action": 0, "confirmed_frames_before": 0,
                     "maximum_additional_native_frames": 4},
                    {"phase": "after_step", "decision": 0, "confirmed_native_frames": 4,
                     "episode_end": result["episode_end"], "observed_prefix_return": result["observed_prefix_return"]}]
        (case / "progress.jsonl").write_bytes(b"".join((json.dumps(r) + "\n").encode() for r in progress))
        accounting = dict(zip(FRAME_FIELDS, (4, 4, 4, 0)))
        receipt = {"schema": "o13-root-case-cost-v1", "index": index, "status": "started-verified-prefix",
                   "adapter_launch_attempted": True, "adapter_exit_code": 0, "collector_exit_code": 0,
                   "source_commit": LEAF_SOURCE, "authority_sha256": "b" * 64,
                   "raw": {"outer": reference(case / "outer-result.json"), "result": reference(result_path),
                           "progress": reference(case / "progress.jsonl"), "stdout_ack": reference(case / "stdout.txt")},
                   "accounting": accounting, "outer_elapsed_seconds": 2.5, "evidence_errors": []}
        if result["primary_error"] is not None:
            receipt["raw"]["stdout_ack"] = None
        receipt_path = case / "cost.json"; write(receipt_path, receipt)
        costs.append({"index": index, "status": receipt["status"], "raw_root_path": str(receipt_path),
                      "raw_root_sha256": reference(receipt_path)["sha256"], **accounting, "outer_elapsed_seconds": 2.5})
        slots.append({"index": index, "result_path": str(result_path), "public_trace_path": str(trace_path)})
    cost_path = directory / "costs.json"
    write(cost_path, {"schema": "o13-root-operation-costs-v1", "status": "synthetic-only", "cases": costs})
    return {"schema": "o13-four-case-analysis-inputs-v1", "expected_execution_source": LEAF_SOURCE,
            "cases": slots, "root_costs_path": str(cost_path)}


def returns_and_missingness(module, root):
    spec = fixture_four(root / "complete")
    complete = module.analyze(spec, module.Inputs())
    require(complete["eligible_case_n"] == 4 and complete["complete_pair_n"] == 2, "Fixed4/2 denominators")
    require([p["original_minus_bypass"] for p in complete["pairs"]] == [0, -5] and complete["mean_paired_delta"] == -2.5, "Hand-set zero/negative outcomes")
    missing_spec = copy.deepcopy(spec); missing_spec["cases"][3]["result_path"] = None
    missing = module.analyze(missing_spec, module.Inputs())
    require(missing["eligible_case_n"] == 3 and missing["complete_pair_n"] == 1 and missing["mean_paired_delta"] is None, "Missing fourth slot never fills mean")
    require(missing["pairs"][0]["original_minus_bypass"] == 0 and missing["pairs"][1]["original_minus_bypass"] is None, "Keep descriptive complete pair")
    def prefix(i, result, trace):
        if i == 1:
            result.update(gameplay_status="prefix", return_eligible=False, bounded_return=None, episode_end=None,
                          observed_prefix_return=9000, technical_status="failed",
                          primary_error={"phase": "operational_deadline", "type": "TimeoutError", "message": "synthetic"})
            trace = public_raw([observation(0), observation(1)], rewards=[9000])
        return result, trace
    partial = module.analyze(fixture_four(root / "prefix", prefix), module.Inputs())
    require(partial["mean_paired_delta"] is None and partial["cases"][1]["result"]["observed_prefix_return"] == 9000, "High error prefix remains prefix")
    def cleanup(i, result, trace):
        if i == 0:
            result.update(technical_status="failed", cleanup_status="failed", reporting_status="failed",
                          primary_error={"phase": "worker_close", "type": "OSError", "message": "synthetic"})
        return result, trace
    retained = module.analyze(fixture_four(root / "cleanup", cleanup), module.Inputs())
    require(retained["mean_paired_delta"] == -2.5 and retained["cases"][0]["result"]["eligible_complete_return"], "Cleanup/reporting does not erase confirmed return")
    def decisions(i, result, trace):
        if i == 0:
            result.update(confirmed_native_frames=2)
            trace = public_raw([observation(0), observation(1), observation(2)], frames=[1, 1], rewards=[0, 7], ends=[None, "game_over"])
        return result, trace
    contradiction = module.analyze(fixture_four(root / "decision-conflict", decisions), module.Inputs())
    require(not contradiction["cases"][0]["result"]["eligible_complete_return"] and contradiction["mean_paired_delta"] is None, "Two trace decisions conflict with1 despite equal2frames")
    require("validated trace has more decisions than result" in contradiction["cases"][0]["result"]["ineligibility_reasons"], "Target the independent positive Decision comparison")
    def short_open(i, result, trace):
        return result, public_raw([observation(0)]) if i == 0 else trace
    short = module.analyze(fixture_four(root / "short-open", short_open), module.Inputs())
    require(short["mean_paired_delta"] == -2.5 and short["cases"][0]["warnings"], "Missing public suffix alone does not erase confirmed gameplay")
    def early_end(i, result, trace):
        if i == 0:
            result["decisions"] = 2
        return result, trace
    early = module.analyze(fixture_four(root / "early-end", early_end), module.Inputs())
    require(not early["cases"][0]["result"]["eligible_complete_return"], "Actual early public endpoint is positive contradiction")
    require("actual public endpoint contradicts result decisions/end" in early["cases"][0]["result"]["ineligibility_reasons"], "Target positive shorter endpoint evidence")
    raw_result = json.loads(Path(spec["cases"][0]["result_path"]).read_bytes())
    raw_result["episode_end"] = "decision_guard"
    expected = dict(zip(("index", "pair", "mode", "seed"), FIXED[0]))
    require(not module.result_summary(raw_result, expected, LEAF_SOURCE)["eligible_complete_return"], "Short guard cannot fill full return")
    for invalid in (True, 1, 4):
        bad = copy.deepcopy(spec); bad["cases"][0]["index"] = invalid
        try:
            module.analyze(bad, module.Inputs())
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid typed/duplicate slot accepted")
    return {"fixed_case_n": 4, "fixed_pair_n": 2, "golden_deltas": [0, -5], "golden_mean": -2.5,
            "missing_or_prefix_mean": None, "positive_decision_conflict_rejected": True}


def public_goldens(module, root):
    def read(obs, **kwargs):
        trace = module.read_trace(public_raw(obs, **kwargs))
        require(not trace["errors"], "Hand-written public fixture must parse")
        return trace
    negative = read([observation(0, lives=-1, oxygen=-2, divers=-3), observation(1, y=46, lives=-1, oxygen=63, patrol=80)], ends=["game_over"])
    event = module.public_windows(negative, "synthetic")[0]
    require(event["input_index"] == 0 and event["low_oxygen_trigger"] and event["outcome"] == "refill_success" and event["minimum_public_patrol_gap"] == 22, "Signed HUD and AABB22")
    skipped = read([observation(0, player=False, lives=2, oxygen=0, divers=6), observation(1), observation(2, oxygen=-1), observation(3, y=46, oxygen=63)], ends=[None, None, "game_over"])
    require([e["input_index"] for e in module.public_windows(skipped, "synthetic")] == [2], "Player early-return before HUD/cache")
    bonus = read([observation(0, oxygen=-1), observation(1, oxygen=20), observation(2, lives=4, oxygen=20),
                  observation(3, lives=4, oxygen=-1), observation(4, y=46, lives=3, oxygen=63)], ends=[None, None, None, "game_over"])
    events = module.public_windows(bonus, "synthetic")
    require([e["input_index"] for e in events] == [0, 3] and [e["outcome"] for e in events] == ["life_loss", "life_loss"], "Bonus reset and adjacent Loss beats simultaneous Success")
    require(events[0]["life_increase_transitions"] == [1] and events[1]["overlap_group"] == events[0]["overlap_group"], "Nested windows after bonus are not independent")
    absent = read([observation(0, oxygen=-1), observation(1, player=False, oxygen=1), observation(2, y=46, oxygen=63)], ends=[None, "game_over"])
    event = module.public_windows(absent, "synthetic")[0]
    require(event["outcome"] == "refill_success" and event["player_absent_samples"] == 1 and event["patrol_absent_refill_samples"] == 1 and event["minimum_public_patrol_gap"] is None, "Absence is warning/N-A, not zero gap/loss")
    obs = [observation(i, oxygen=-1 if i == 0 else 20) for i in range(257)]
    expired = module.public_windows(read(obs), "synthetic")[0]
    censored = module.public_windows(read(obs[:256]), "synthetic_case_censor")[0]
    require((expired["transitions"], expired["end_transition_index"], expired["outcome"]) == (256, 255, "window_expired"), "Inclusive256 after-states")
    require((censored["transitions"], censored["outcome"], censored["censor"]) == (255, "right_censored", "synthetic_case_censor"), "Short255 window remains censored")
    original = read([observation(i) for i in range(4)], actions=[1, 1, 1])
    bypass = read([observation(0), observation(1), observation(2, oxygen=-1), observation(3, y=46, oxygen=63)], actions=[1, 2, 1])
    diff = module.first_differences({"trace": original}, {"trace": bypass})
    require(diff["first_action_difference_transition_index"] == 1 and diff["first_public_difference_observation_index"] == 2 and diff["first_action_has_shared_public_prefix"], "Direct action1/Public2 firstdiff")
    require(not module.public_windows(original, "synthetic") and [e["input_index"] for e in module.public_windows(bypass, "synthetic")] == [2], "Own trajectories after divergence")
    return {"signed_hud_preserved": True, "golden_gap": 22, "expiry_transitions": 256,
            "censor_transitions": 255, "first_action_difference": 1, "first_public_difference": 2}


def evidence_and_costs(module, root):
    spec = fixture_four(root / "base")
    costdoc = json.loads(Path(spec["root_costs_path"]).read_bytes())
    base = module.root_costs(costdoc, module.Inputs(), LEAF_SOURCE)
    require(base["case_sums"]["charged_native_frames"]["complete_sum"] == 16, "Four rawbound4-frame costs")
    receipt = json.loads(Path(costdoc["cases"][0]["raw_root_path"]).read_bytes())
    # Pending last admission: known4 + possible4, no optional Leaf/ACK claim.
    pending = copy.deepcopy(receipt)
    progress = Path(pending["raw"]["progress"]["path"]).read_bytes().replace(b'"game_over"', b'null')
    progress += (json.dumps({"phase": "before_step", "decision": 1, "action": 0, "confirmed_frames_before": 4, "maximum_additional_native_frames": 4}) + "\n").encode()
    pending_path = root / "pending.jsonl"; pending_path.write_bytes(progress)
    pending["raw"].update(progress=reference(pending_path), result=None, stdout_ack=None)
    pending_outer = root / "pending-outer.json"
    write(pending_outer, {"evaluator_exit_code": 1, "known_process_group_empty": True, "deadline_reached": False, "elapsed_seconds": 2.5,
                          "remaining_live_process_group_members": [], "identity": {"source_commit": LEAF_SOURCE},
                          "command": ["synthetic-collector.py", "--execute-case", "0"]})
    pending["raw"]["outer"] = reference(pending_outer)
    pending.update(adapter_exit_code=1, collector_exit_code=1)
    pending["accounting"] = dict(zip(FRAME_FIELDS, (8, 4, 4, 4)))
    derived = module.recompute_case_cost(pending, 0, LEAF_SOURCE, module.Inputs())
    require(derived["accounting_verified"] and derived["derived_accounting"] == dict(zip(FRAME_FIELDS, (8, 4, 4, 4))), "Strict pending4 golden")
    empty_path = root / "empty-stdout.txt"; empty_path.write_bytes(b"")
    pending["raw"]["stdout_ack"] = reference(empty_path)
    empty = module.recompute_case_cost(pending, 0, LEAF_SOURCE, module.Inputs())
    require(empty["accounting_verified"] and empty["empty_stdout_is_no_ack"], "Hashbound zero-byte stdout is absent ACK")
    whitespace = root / "whitespace-stdout.txt"; whitespace.write_bytes(b" ")
    pending["raw"]["stdout_ack"] = reference(whitespace)
    require(not module.recompute_case_cost(pending, 0, LEAF_SOURCE, module.Inputs())["accounting_verified"], "Nonempty malformed stdout is not absent ACK")
    bad_progress = root / "bad-progress.jsonl"; bad_progress.write_bytes(progress[:-1])
    conservative = copy.deepcopy(receipt)
    conservative.update(status="started-unverifiable", accounting=dict(zip(FRAME_FIELDS, (16384, None, None, 16384))))
    conservative["raw"].update(progress=reference(bad_progress), result=None, stdout_ack=None)
    fallback = module.recompute_case_cost(conservative, 0, LEAF_SOURCE, module.Inputs())
    require(fallback["accounting_verified"] and fallback["derived_accounting"] == dict(zip(FRAME_FIELDS, (16384, None, None, 16384))), "Started unknown is conservative cap, not0")
    distinct = copy.deepcopy(receipt); distinct["adapter_exit_code"] = 1
    require(module.recompute_case_cost(distinct, 0, LEAF_SOURCE, module.Inputs())["accounting_verified"], "Collector0/Adapter1 preserve known costs")
    no_launch = {"schema": "o13-root-case-cost-v1", "index": 0, "source_commit": LEAF_SOURCE, "status": "unstarted-no-launch",
                 "adapter_launch_attempted": False, "adapter_exit_code": None, "collector_exit_code": None,
                 "authority_sha256": "b" * 64, "raw": dict.fromkeys(("outer", "result", "progress", "stdout_ack")),
                 "accounting": dict.fromkeys(FRAME_FIELDS, 0), "outer_elapsed_seconds": None}
    zero = module.recompute_case_cost(no_launch, 0, LEAF_SOURCE, module.Inputs())
    require(zero["accounting_verified"] and zero["derived_accounting"] == dict.fromkeys(FRAME_FIELDS, 0) and zero["derived_outer_elapsed_seconds"] is None, "Declared NoLaunch0 with unknown Outer time")
    changed = copy.deepcopy(costdoc); changed["cases"][0]["charged_native_frames"] = 99
    mismatch = module.root_costs(changed, module.Inputs(), LEAF_SOURCE)
    require(mismatch["cases"][0]["charged_native_frames"] is None and mismatch["case_sums"]["charged_native_frames"]["complete_sum"] is None, "View cannot replace independently derived charge")
    duration = copy.deepcopy(receipt); duration["outer_elapsed_seconds"] = 999
    duration_path = root / "wrong-duration-cost.json"; write(duration_path, duration)
    changed = copy.deepcopy(costdoc); changed["cases"][0].update(raw_root_path=str(duration_path), raw_root_sha256=reference(duration_path)["sha256"])
    time_error = module.root_costs(changed, module.Inputs(), LEAF_SOURCE)["cases"][0]
    require(time_error["charged_native_frames"] == 4 and time_error["outer_elapsed_seconds"] is None, "Time reporting mismatch preserves independently known frames")
    unknown = {"schema": "o13-root-operation-costs-v1", "status": "synthetic-unknown", "cases":
               [{"index": i, "status": "unknown", "raw_root_path": None, "raw_root_sha256": None,
                 **dict.fromkeys(FRAME_FIELDS), "outer_elapsed_seconds": None} for i in range(4)]}
    unknown_cost = module.root_costs(unknown, module.Inputs(), LEAF_SOURCE)
    require(unknown_cost["case_sums"]["charged_native_frames"] == {"complete_sum": None, "known_partial_sum": 0, "known_slot_n": 0, "unknown_slot_ids": [0, 1, 2, 3]}, "No known slots is not actual zero cost")
    raw_path = root / "same-buffer.bin"; raw_path.write_bytes(b"abc")
    inputs = module.Inputs(); first = inputs.read(str(raw_path), "first"); raw_path.write_bytes(b"changed")
    require(inputs.read(str(raw_path), "second") == first == b"abc" and inputs.inventory[-1]["sha256"] == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", "One hash/parse buffer per pathname")
    damaged = public_raw([observation(0), observation(1)], ends=["game_over"])[:-5]
    partial = module.read_trace(damaged)
    require(partial["errors"] and len(partial["rows"]) == 1, "Damaged gzip retains valid public prefix with error")
    argv, constructor = sys.argv, module.Inputs
    class NoReads:
        def __init__(self):
            raise AssertionError("Disabled/existing-output path must not read input")
    try:
        module.Inputs = NoReads
        sys.argv = ["analyze.py"]; stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            module.main()
        require(json.loads(stdout.getvalue())["files_read"] == 0, "Disabled default")
        sys.argv = ["analyze.py", "--analyze", "--inputs", str(root / "does-not-exist.json"), "--output", str(root)]
        try:
            module.main()
        except FileExistsError:
            pass
        else:
            raise AssertionError("Existing output must not overwrite")
    finally:
        sys.argv, module.Inputs = argv, constructor
    return {"known_four_case_charge": 16, "pending_golden": [8, 4, 4, 4],
            "started_unknown": [16384, None, None, 16384], "no_launch_time": None,
            "empty_stdout_is_no_ack": True, "disabled_input_reads": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualify", action="store_true")
    parser.add_argument("--source-pin")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.qualify:
        print(json.dumps({"status": "disabled-synthetic-qualification", "groups_executed": 0}))
        return
    if args.output is None or not args.output.is_absolute() or args.output.exists():
        parser.error("Explicit absent absolute --output required")
    actual = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
    if actual != args.source_pin or subprocess.check_output(["git", "-C", str(REPO), "status", "--porcelain"], text=True).strip():
        raise ValueError("Exact clean pinned source required before synthetic groups")
    source_raw = (HERE / "analyze.py").read_bytes()
    qualifier_raw = Path(__file__).read_bytes()
    args.output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "o13-analyzer-three-synthetic-groups-v1", "status": "running", "source_pin": actual,
              "analyzer_sha256": digest(source_raw), "qualifier_sha256": digest(qualifier_raw),
              "interpreter": {"executable": sys.executable, "version": sys.version}, "groups": [],
              "post_source_gate": False,
              "native_runtime_policy_collector_observer_sdk_models_auth_registry_authority": 0}
    try:
        # Execute exactly the hashed analyzer buffer; no policy/observer imports.
        spec = importlib.util.spec_from_file_location("o13_independent_analyzer", HERE / "analyze.py")
        module = importlib.util.module_from_spec(spec)
        exec(compile(source_raw, str(HERE / "analyze.py"), "exec"), module.__dict__)
        for name, function in (("returns-and-missingness", returns_and_missingness), ("public-goldens", public_goldens),
                               ("evidence-and-costs", evidence_and_costs)):
            group_root = args.output / name; group_root.mkdir()
            group = {"name": name, "status": "running"}; report["groups"].append(group)
            group["facts"] = function(module, group_root); group["status"] = "passed"
        if (HERE / "analyze.py").read_bytes() != source_raw or Path(__file__).read_bytes() != qualifier_raw:
            raise ValueError("Analyzer/qualifier source bytes changed during synthetic groups")
        if subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip() != actual or subprocess.check_output(["git", "-C", str(REPO), "status", "--porcelain"], text=True).strip():
            raise ValueError("Pinned clean source changed during synthetic groups")
        report["post_source_gate"] = True
        report["status"] = "passed"
    except BaseException as error:
        report["status"] = "failed"
        if report["groups"] and report["groups"][-1]["status"] == "running":
            report["groups"][-1]["status"] = "failed"
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        (args.output / "TRACEBACK.txt").write_text(traceback.format_exc())
        raise
    finally:
        report["groups_executed"] = len(report["groups"])
        report["groups_passed"] = sum(group["status"] == "passed" for group in report["groups"])
        write(args.output / "QUALIFICATION.json", report)
    print(json.dumps({"status": report["status"], "groups_passed": 3, "native_frames": 0}))


if __name__ == "__main__":
    main()
