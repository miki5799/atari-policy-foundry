#!/usr/bin/env python3
"""Local zero-game-frame qualification after a separate clean source commit.

Real PolicyProcess workers receive developer-authored Toy public dictionaries.
No simulator import/reset, Broker launch, auth, reservation or provider access.
"""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import copy
import inspect
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contract as c
import runner as r

SOURCE = Path(__file__).resolve().parents[4]


def observation(step, seed):
    def obj(category, x, y, w=8, h=8):
        return {"category": category, "x": x, "y": y, "width": w, "height": h,
                "hud": False, "orientation": None, "value": None}
    return {"objects": [obj("Player", 60+step, 212), obj("Bomb", 70+seed+step, 214),
                         obj("Platform", 8, 227, 144, 2)], "episode_step": step}


class Toy:
    """Synthetic dictionaries and units, not any Native Runtime adapter."""
    def reset(self, seed, *, max_decisions):
        self.seed, self.limit, self.step_number, self.done = seed, max_decisions, 0, False
        self.observation = observation(0, seed)
        return copy.deepcopy(self.observation)

    def step(self, action):
        before = copy.deepcopy(self.observation)
        self.step_number += 1; self.done = self.step_number == self.limit
        self.observation = observation(self.step_number, self.seed)
        return {"observation": before, "next_observation": copy.deepcopy(self.observation), "action": action, "reward": 1,
                "terminated": False, "truncated": self.done,
                "termination_reason": "decision_guard" if self.done else None, "native_frames": 4}

    def close(self): pass


class Constant:
    def __init__(self, source): pass
    def reset(self): pass
    def act(self, obs): return 0
    def close(self): pass


def qualify(output, policy, python):
    commit = r.git(SOURCE, "rev-parse", "HEAD")
    if r.git(SOURCE, "status", "--porcelain"):
        raise ValueError("Commit source before a separate qualification attempt")
    if r.git(SOURCE, "merge-base", c.FOUNDATION, commit) != c.FOUNDATION:
        raise ValueError("Wrong Foundation ancestry")
    if r.git(SOURCE, "diff", "--name-only", c.FOUNDATION, commit, "--", "research/jaxatari/scaffolds", "research/jaxatari/policy_process.py", "research/jaxatari/policy_worker.py"):
        raise ValueError("Production runtime/export/worker contracts must remain unchanged")
    process = SOURCE / "research/jaxatari/policy_process.py"
    if (c.file_sha(policy), c.file_sha(process), c.file_sha(process.with_name("policy_worker.py")), c.file_sha(python.resolve())) != (c.POLICY_SHA, c.PROCESS_SHA, c.WORKER_SHA, c.PYTHON_SHA):
        raise ValueError("Original policy or selected Process/Worker/Python bytes changed")
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "kingkong-six-phase-zero-frame-qualification-v1", "status": "failed", "source_commit": commit,
              "checks": {}, "actual_native_game_frames": 0, "actual_native_resets": 0, "provider_requests": 0,
              "model_requests": 0, "auth_imported": False, "reservations_created": 0,
              "policy_workers_started": 0, "policy_sha256": c.POLICY_SHA,
              "python_path": str(python.resolve()), "python_sha256": c.file_sha(python.resolve()),
              "limits": ["Toy reset/step names create synthetic dictionaries only; no simulator is imported.",
                         "Actual worker qualification proves the six-phase interface, not game exposure, variation or policy benefit.",
                         "No real Root reservation/binding or complete live runtime/loading closure is qualified by synthetic metadata gates.",
                         "Root must freeze and qualify real dependencies/Broker/outer safety/settlement before any real frame."]}
    try:
        sys.path.insert(0, str(SOURCE / "research/jaxatari/scaffolds/common"))
        prepare = r.load_module("kingkong_disabled_export", SOURCE / "research/jaxatari/scaffolds/prepare.py")
        cfg = prepare.export("kingkong", output / "disabled-export", "kingkong-variation-zero-frame-fixture", learning_frames=c.MAX_FRAMES, final_episode_frames=4096, final_episodes=3)
        assert cfg["reservation_path"] is None and not (output / "disabled-export/private").exists()
        capsule = output / "disabled-export/capsule"
        assert {p.name for p in capsule.iterdir()} == c.PUBLIC_FILES
        sys.path.insert(0, str(capsule))
        public = r.load_module("kingkong_qualification_public", capsule / "environment.py")
        assert str(inspect.signature(public.Environment.reset)) == "(self, seed=0, *, max_decisions=None)"
        assert str(inspect.signature(public.Environment.step)) == "(self, action, *, annotation=None)"
        report["checks"]["actual_disabled_export_and_public_API"] = {"passed": True, "capsule_manifest_sha256": c.file_sha(output / "disabled-export/capsule-manifest.json"), "signature_inspected_before_any_environment_instance": True}
        isolated = r.load_module("kingkong_zero_frame_policy_process", process)
        def actual_factory(source):
            worker = isolated.PolicyProcess(source, python=python.resolve())
            report["policy_workers_started"] += 1
            return worker
        original = policy.read_bytes().decode("utf-8")
        # Actual public Environment + actual mailbox + actual Broker/Experiments;
        # only the child Runtime is an explicit synthetic replacement.
        private = output / "toy-broker-private"
        environment = {"PATH":"/usr/bin:/bin", "LANG":"C", "PYTHONDONTWRITEBYTECODE":"1", "PYTHONNOUSERSITE":"1"}
        with (output / "toy-broker.log").open("x") as log:
            child = subprocess.Popen([str(python.resolve()),"-B",str(HERE / "toy_broker.py"),"--capsule",str(capsule),"--private",str(private)],
                                     env=environment,stdout=log,stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic()+5
                while not (private / "ready.json").exists():
                    if child.poll() is not None or time.monotonic() >= deadline: raise RuntimeError("Synthetic Broker failed before ready; preserve child log")
                    time.sleep(.01)
                full = r.run_series(public.Environment, actual_factory, original, {"R":0,"A":1,"B":2}, output / "six-phase-actual-workers", max_decisions=3)
            finally:
                if private.exists(): (private / "stop").write_text("stop synthetic broker\n")
                try: child.wait(timeout=5)
                except subprocess.TimeoutExpired: child.kill(); child.wait()
        assert child.returncode == 0
        accounting = json.loads((private / "accounting.json").read_bytes())
        assert accounting["budget"]["charged_native_frames"] == 72 and accounting["budget"]["completed_native_frames"] == 72
        assert not accounting["jax_imported"]
        assert full["status"] == "completed" and len(full["cases"]) == 6 and full["budget"]["known_native_frames"] == 72
        assert full["relevant_variation_in_scope"] is True
        assert report["policy_workers_started"] == 6
        row = full["cases"][0]["rows"][0]
        assert row["observation_before"]["episode_step"] == 0 and row["observation_after"]["episode_step"] == 1
        assert row["observation_before"] != row["observation_after"]
        events = [json.loads(line) for line in (output / "six-phase-actual-workers/journal.jsonl").read_bytes().splitlines()]
        freeze_seq = next(e["sequence"] for e in events if e["event"] == "reference_replay_frozen")
        assert all(e["sequence"] > freeze_seq for e in events if e["event"] == "before_reset" and e["seed"] in (1, 2))
        frozen = json.loads((output / "six-phase-actual-workers/frozen-replay.json").read_bytes())
        with actual_factory(frozen["source"]) as replay:
            replay.reset(); got = [replay.act(observation(i, 2)) for i in range(5)]
            assert got == frozen["actions"] + [0, 0]
            replay.reset(); assert replay.act(observation(0, 2)) == frozen["actions"][0]
        report["checks"]["six_phase_actual_original_policy_and_sandboxed_replay"] = {"passed": True, "synthetic_units": 72, "native_game_frames": 0, "workers": 6, "before_after_distinct": True, "reference_persisted_before_variants": True, "padding_and_worker_reset_verified": True, "actual_public_mailbox_broker_experiments_chain":True, "broker_accounting_sha256":c.file_sha(private / "accounting.json")}
        count = {"n": 0}
        class DifferentRepeat(Toy):
            def reset(self, *args, **kwargs):
                value = super().reset(*args, **kwargs); count["n"] += 1
                if count["n"] == 2: value["objects"][0]["x"] += 1; self.observation = value
                return value
        mismatch = r.run_series(DifferentRepeat, Constant, "synthetic", {"R":0,"A":1,"B":2}, output / "reset-mismatch", max_decisions=2)
        assert mismatch["status"] == "failed" and len(mismatch["cases"]) == 2
        assert mismatch["missing_cases"] == [p[0] for p in c.PHASES[2:]]
        report["checks"]["reset_mismatch_stops_before_replay_and_variants"] = True
        class LostReply(Toy):
            def step(self, action):
                self.step_number += 1
                raise OSError("synthetic lost response after possible effect")
        lost = r.run_series(LostReply, Constant, "synthetic", {"R":0,"A":1,"B":2}, output / "lost-reply", max_decisions=2)
        assert lost["status"] == "failed" and len(lost["cases"]) == 1
        assert lost["budget"]["known_native_frames"] == 0 and lost["budget"]["inflight_native_upper"] == 4
        report["checks"]["lost_reply_retains_uncertain_upper_and_stops"] = True
        original_write = r.exclusive_json
        def no_freeze(path, value):
            if Path(path).name == "frozen-replay.json": raise OSError("synthetic replay persistence fault")
            return original_write(path, value)
        with patch.object(r, "exclusive_json", side_effect=no_freeze):
            failed = r.run_series(Toy, Constant, "synthetic", {"R":0,"A":1,"B":2}, output / "replay-write-failure", max_decisions=2)
        assert failed["status"] == "failed" and len(failed["cases"]) == 1
        report["checks"]["replay_persistence_failure_blocks_later_phases"] = True
        bad_public = observation(0, 0); bad_public["native_state"] = "forbidden"
        try: c.public_observation(bad_public)
        except ValueError: pass
        else: raise AssertionError("Privileged field reached policy input")
        tree = output / "metadata-tree"; tree.mkdir(); (tree / "module.py").write_text("pass\n")
        frozen_tree = c.tree_identity(tree)
        (tree / "module.py").write_text("changed\n")
        assert c.tree_identity(tree) != frozen_tree
        report["checks"]["private_input_rejected_and_loading_bytes_bound"] = True
        binding = {"status":"frozen", "execution_authorized":True, "diagnostic_id":"synthetic-metadata-only", "source_commit":commit,
                   "revision":c.REVISION, "foundation_commit":c.FOUNDATION, "game":"kingkong", "action_repeat":4,
                   "sticky_probability":0, "startup_noop_frames":0, "max_decisions":1024, "max_native_frames":24576,
                   "padding_action":0, "case_safety_seconds":120, "series_safety_seconds":600, "policy_sha256":c.POLICY_SHA,
                   "policy_process_sha256":c.PROCESS_SHA, "policy_worker_sha256":c.WORKER_SHA, "policy_python_sha256":c.PYTHON_SHA,
                   "native_source_sha256":c.NATIVE_SHA, "seeds":{"R":0,"A":1,"B":2},
                   **{k:"0"*64 for k in ("runner_sha256","contract_sha256","capsule_manifest_sha256","runtime_manifest_sha256",
                                         "loading_manifest_sha256","root_runtime_qualification_sha256","reservation_sha256")}}
        reservation = {k:binding[k] for k in ("diagnostic_id","revision","game","source_commit","seeds","max_native_frames","runner_sha256","contract_sha256")}
        reservation.update(state="reserved-unused", reserved_at="synthetic-not-a-real-reservation", protected_reserved_unused_seeds=[3,4])
        assert len(c.validate_binding(binding,reservation)) == 6
        for field,value in (("max_decisions",True),("max_native_frames",-1),("runner_sha256","not-a-hash")):
            bad=copy.deepcopy(binding);bad[field]=value
            try: c.validate_binding(bad,reservation)
            except ValueError: pass
            else: raise AssertionError("Invalid contract gate accepted")
        report["checks"]["fixed_horizon_boolean_negative_and_hash_gates"] = {"passed":True,"synthetic_metadata_only":True}
        with redirect_stdout(io.StringIO()):
            with patch.object(sys, "argv", [str(HERE / "runner.py")]): r.main()
        assert "jax" not in sys.modules and "runtime" not in sys.modules
        report["checks"]["default_plan_no_simulator_import"] = True
        report["status"] = "passed"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        report["files_sha256"] = {str(p.relative_to(output)): c.file_sha(p) for p in output.rglob("*") if p.is_file()}
        r.exclusive_json(output / "QUALIFICATION.json", report)
    return report


HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--python", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(qualify(args.output.resolve(), args.policy.resolve(), args.python.resolve()), indent=2))
