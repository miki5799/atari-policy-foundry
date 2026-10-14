#!/usr/bin/env python3
"""Prepare/run a bounded policy-versus-replay diagnostic after root gates.

Default invocation prints an unreserved zero-frame plan. Actual controller calls
use the frozen native sandboxed PolicyProcess for both arms, not privileged policy
imports. The public experiment adapter supplies only public observations.
"""
from __future__ import annotations

import argparse
import importlib.util
import inspect
import json
from pathlib import Path
import sys

from seed_diagnosis import digest, file_sha, verify_capsule


def replay_source(actions, padding_action=0):
    if not actions or any(type(a) is not int or not 0 <= a < 18 for a in actions):
        raise ValueError("Replay requires frozen integer action IDs in0..17")
    if type(padding_action) is not int or not 0 <= padding_action < 18:
        raise ValueError("Invalid declared replay padding action")
    # Pure source has the same native sandbox/stdio route as the adaptive arm.
    return ("class Policy:\n"
            f"    actions = {tuple(actions)!r}\n"
            "    def __init__(self): self.reset()\n"
            "    def reset(self): self.index = 0\n"
            "    def act(self, observation):\n"
            f"        action = self.actions[self.index] if self.index < len(self.actions) else {padding_action}\n"
            "        self.index += 1\n"
            "        return action\n")


def collect_episode(adapter_factory, policy_factory, seed, mode, max_decisions,
                    action_repeat, budget, on_progress=None):
    adapter = adapter_factory()
    policy = None
    rows = []
    actions = []
    initial = None
    try:
        policy = policy_factory()
        policy.reset()
        initial = adapter.reset(seed, max_decisions=max_decisions)
        observation = initial
        if on_progress:
            on_progress({"phase": "reset", "seed": seed, "mode": mode,
                         "known_native_frames_used": budget["used"], "public_initial_sha256": digest(initial)})
        for _ in range(max_decisions):
            if adapter.done:
                break
            if budget["used"] + action_repeat > budget["maximum"]:
                raise ValueError("Replay diagnostic frame bound reached before next action")
            action = policy.act(observation)
            if type(action) is not int or not 0 <= action < 18:
                raise ValueError("Controller must emit a legal integer action ID")
            if on_progress:
                on_progress({"phase": "before_step", "seed": seed, "mode": mode,
                             "action": action, "known_native_frames_used": budget["used"]})
            row = adapter.step(action)
            used = row["native_frames"]
            if type(used) is not int or not 0 <= used <= action_repeat:
                raise ValueError("Unexpected native frame accounting")
            budget["used"] += used
            actions.append(action)
            public_row = {k: row.get(k) for k in ("observation", "reward", "terminated", "truncated", "termination_reason", "native_frames")}
            rows.append(public_row)
            observation = adapter.observation
            if on_progress:
                on_progress({"phase": "after_step", "seed": seed, "mode": mode,
                             "known_native_frames_used": budget["used"], "row_sha256": digest(public_row),
                             **{k: row.get(k) for k in ("reward", "terminated", "truncated", "termination_reason", "native_frames")}})
        result = {"seed": seed, "mode": mode, "actions": actions,
                  "public_initial_sha256": digest(initial), "public_row_sha256": [digest(row) for row in rows],
                  "public_trace_sha256": digest([initial] + rows),
                  "bounded_return": sum(row["reward"] for row in rows),
                  "native_frames": sum(row["native_frames"] for row in rows),
                  "decisions": len(rows), "episode_end": rows[-1]["termination_reason"] if rows else None,
                  "horizon_reached": len(rows) == max_decisions}
        if on_progress:
            on_progress({"phase": "case_completed", "case": result, "known_native_frames_used": budget["used"]})
        return result
    finally:
        try:
            if policy is not None:
                policy.close()
        finally:
            adapter.close()


def collect_diagnosis(adapter_factory, original_factory, replay_factory_builder,
                      binding, freeze_replay, on_progress=None):
    """Freeze reference actions before any test start; no outcome reselection."""
    budget = {"used": 0, "maximum": binding["max_native_frames"]}
    reference = collect_episode(adapter_factory, original_factory, binding["reference_seed"],
                                "reference_capture", binding["max_decisions"], binding["action_repeat"], budget, on_progress)
    frozen = {"schema": 1, "source_policy_sha256": binding["policy_sha256"],
              "reference_seed": binding["reference_seed"], "reference": reference,
              "padding_action_after_reference_terminal": binding["padding_action"],
              "source": replay_source(reference["actions"], binding["padding_action"])}
    # Persistence is a prerequisite, not a final retrospective provenance write.
    freeze_replay(frozen)
    replay_factory = replay_factory_builder(frozen["source"])
    pairs = []
    for index, seed in enumerate(binding["test_seeds"]):
        order = binding["mode_order_by_test"][index]
        cases = {}
        for mode in order:
            factory = original_factory if mode == "policy" else replay_factory
            cases[mode] = collect_episode(adapter_factory, factory, seed, mode, binding["max_decisions"],
                                          binding["action_repeat"], budget, on_progress)
        a, b = cases["policy"], cases["replay"]
        pairs.append({"seed": seed, "scope": "reference reproduction" if seed == binding["reference_seed"] else "novel diagnostic start",
                      "policy": a, "replay": b, "return_difference": a["bounded_return"] - b["bounded_return"],
                      "actions_equal": a["actions"] == b["actions"],
                      "public_traces_equal": a["public_trace_sha256"] == b["public_trace_sha256"]})
    return {"reference": reference, "pairs": pairs, "native_frames_used": budget["used"],
            "maximum_native_frames": budget["maximum"],
            "scope": "One preselected frozen policy under finite declared starts, not independent learner replications.",
            "limits": ["A start used to capture replay is a reproduction control, not held-out robustness evidence.",
                       "Early reference termination uses the declared fixed padding action on longer surviving test starts.",
                       "Policy randomness/process nondeterminism can prevent reference parity; diagnose rather than silently discard.",
                       "Shared seedlabels do not create independent starts when public trajectories coincide.",
                       "No architecture or cross-game performance conclusion from a single controller diagnosis."]}


def validate_binding(binding, reservation):
    if binding.get("status") != "frozen" or binding.get("execution_authorized") is not True:
        raise ValueError("Replay contract is not root-frozen and authorized")
    if binding.get("seed_variation_status") != "qualified-variation-in-scope":
        raise ValueError("Actual relevant seed variation has not been qualified")
    required = ("diagnostic_id", "game", "source_commit", "runtime_manifest_sha256", "capsule_manifest_sha256",
                "root_runtime_qualification_sha256", "broker_sha256", "policy_sha256", "policy_process_sha256",
                "policy_worker_sha256", "policy_python_sha256", "reference_seed", "test_seeds", "max_native_frames", "max_decisions",
                "action_repeat", "padding_action", "mode_order_by_test")
    if any(k not in binding for k in required):
        raise ValueError("Incomplete replay diagnostic identity/resource binding")
    if binding.get("policy_format") != "single-frozen-python-entrypoint":
        raise ValueError("Only an explicitly frozen standalone/packed policy entrypoint is supported")
    if binding["action_repeat"] != 4 or binding.get("startup_noop_frames") != 0:
        raise ValueError("Prepared replay route requires repeat4 with no startup action cost")
    if any(type(s) is not int or not 0 <= s < 2**32 for s in [binding["reference_seed"]] + binding["test_seeds"]):
        raise ValueError("Replay starts must be uint32 integers")
    if len(set(binding["test_seeds"])) != len(binding["test_seeds"]) or not binding["test_seeds"]:
        raise ValueError("Test seed list must be distinct and nonempty")
    if type(binding["max_decisions"]) is not int or binding["max_decisions"] <= 0:
        raise ValueError("Positive decision horizon required")
    maximum = (1 + 2*len(binding["test_seeds"])) * binding["max_decisions"] * binding["action_repeat"]
    if maximum > binding["max_native_frames"]:
        raise ValueError("Reference plus matched-policy/replay plan exceeds reserved frame ceiling")
    if len(binding["mode_order_by_test"]) != len(binding["test_seeds"]) or any(sorted(o) != ["policy", "replay"] for o in binding["mode_order_by_test"]):
        raise ValueError("Each test start needs predeclared ordering of both modes")
    for k in ("diagnostic_id", "game", "source_commit", "reference_seed", "test_seeds", "max_native_frames"):
        if reservation.get(k) != binding[k]:
            raise ValueError("Replay reservation mismatch: " + k)
    if reservation.get("state") != "reserved-unused" or not reservation.get("reserved_at"):
        raise ValueError("Prior fresh root reservation receipt required")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    for name in ("binding", "reservation", "capsule", "capsule-manifest", "root-runtime-qualification",
                 "policy", "policy-process-source", "replay-artifact", "output"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    if not args.execute:
        print(json.dumps({"status": "unreserved-proposal", "reference_starts": 1, "test_starts": 4,
                          "modes_per_test": 2, "native_frame_horizon": 8192,
                          "maximum_native_frames": 73728, "policy_route": "same sandboxed PolicyProcess in both modes",
                          "seed_gate": "actual relevant variation required", "frames_executed": 0}))
        return
    values = (args.binding, args.reservation, args.capsule, args.capsule_manifest, args.root_runtime_qualification,
              args.policy, args.policy_process_source, args.replay_artifact, args.output)
    if not all(values):
        parser.error("Execution requires all identity, public-input, policy-process and artifact paths")
    progress_path = args.output.with_suffix(".progress.jsonl")
    if any(p.exists() for p in (args.replay_artifact, args.output, progress_path)):
        parser.error("Refusing to overwrite prior replay, diagnosis or progress evidence")
    binding = json.loads(args.binding.read_text())
    validate_binding(binding, json.loads(args.reservation.read_text()))
    verification = verify_capsule(binding, args.capsule, args.capsule_manifest, args.root_runtime_qualification)
    receipt = json.loads(args.root_runtime_qualification.read_text())
    if receipt.get("policy_isolation_verified") is not True:
        raise ValueError("Root has not qualified the native sandboxed policy-process route")
    worker = args.policy_process_source.with_name("policy_worker.py")
    for path, field in ((args.policy, "policy_sha256"), (args.policy_process_source, "policy_process_sha256"),
                        (worker, "policy_worker_sha256")):
        if file_sha(path) != binding[field] or (field != "policy_sha256" and receipt.get(field) != binding[field]):
            raise ValueError("Frozen policy/isolated-process bytes mismatch: " + field)
    if file_sha(Path(sys.executable).resolve()) != binding["policy_python_sha256"] or receipt.get("policy_python_sha256") != binding["policy_python_sha256"]:
        raise ValueError("Actual sandboxed policy Python differs from root-qualified interpreter")
    sys.path.insert(0, str(args.capsule.resolve()))
    public_spec = importlib.util.spec_from_file_location("environment", args.capsule / "environment.py")
    public = importlib.util.module_from_spec(public_spec)
    sys.modules["environment"] = public
    public_spec.loader.exec_module(public)
    if Path(sys.modules["lab"].__file__).resolve() != (args.capsule / "lab.py").resolve():
        raise ValueError("Actual imported public transport path mismatch")
    if str(inspect.signature(public.Environment.reset)) != "(self, seed=0, *, max_decisions=None)" or str(inspect.signature(public.Environment.step)) != "(self, action, *, annotation=None)":
        raise ValueError("Actual public API signatures differ from qualification")
    process_spec = importlib.util.spec_from_file_location("frozen_diagnostic_policy_process", args.policy_process_source)
    isolated = importlib.util.module_from_spec(process_spec)
    sys.modules[process_spec.name] = isolated
    process_spec.loader.exec_module(isolated)
    original_source = args.policy.read_text()
    result = {"binding": binding, "verification": verification, "status": "failed"}
    last = {}
    with progress_path.open("x") as progress:
        def record(event):
            last.clear()
            last.update(event)
            progress.write(json.dumps(event) + "\n")
            progress.flush()
        def freeze_replay(value):
            with args.replay_artifact.open("x") as stream:
                json.dump(value, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
        try:
            # The source worktree has no private .local/venv. Explicitly select
            # the actual interpreter whose bytes were checked above for both
            # modes; do not let PolicyProcess infer a different default path.
            qualified_python = Path(sys.executable).resolve()
            data = collect_diagnosis(public.Environment, lambda: isolated.PolicyProcess(original_source, python=qualified_python),
                                     lambda source: lambda: isolated.PolicyProcess(source, python=qualified_python), binding, freeze_replay, record)
            result.update(status="completed", **data, replay_artifact_sha256=file_sha(args.replay_artifact))
        except BaseException as exc:
            result.update(error=type(exc).__name__ + ": " + str(exc), last_progress=dict(last),
                          failure_scope="Reconcile pending effects with broker history; no assumed rollback or automatic retry")
            raise
        finally:
            result["progress_journal"] = progress_path.name
            args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
