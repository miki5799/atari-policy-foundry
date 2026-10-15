#!/usr/bin/env python3
"""Qualify generated replay/composition programs in actual isolated workers.

Only developer-authored synthetic public dictionaries are sent. No game Runtime,
provider, historical policy, broker, reservation or learner capsule is loaded.
The result establishes an execution interface, not generalization or skill value.
"""
import argparse
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import subprocess
import sys

from capability_library import CapabilityRegistry
from replay_diagnosis import replay_source

HERE = Path(__file__).resolve().parent
EXPECTED_SOURCE = "ee7fe749692107f20bfc4d3956f57666a991fa70"
EXPECTED_PROCESS = "8d0151172287bb15bce5a1480ec42ccb6b7b151704a424551f1470dd04d5f03f"
EXPECTED_WORKER = "fa9a3c96da6143989313a55ec36dce716f4080462e3d703c536f2e0769c29818"
EXPECTED_PYTHON = "30b2a6bf9706029b609327ca5db722cd458239df96efc87e1f8e37beed49db2e"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def public(x, marker, step):
    def body(category, x, value=None):
        return {"category": category, "x": x, "y": 20, "width": 8,
                "height": 8, "hud": False, "orientation": 0, "value": value}
    return {"objects": [body("Player", x), body("Marker", 0, marker)], "episode_step": step}


ADAPTIVE = '''class Policy:
    def reset(self): pass
    def act(self, observation):
        player = next(o for o in observation["objects"] if o["category"] == "Player")
        return 3 if player["x"] < 5 else 4
'''

SKILL_A = '''from dataclasses import dataclass
@dataclass
class Policy:
    calls: int = 0
    def reset(self): self.calls = 0
    def marker(self, observation):
        return next(o["value"] for o in observation["objects"] if o["category"] == "Marker")
    def can_start(self, observation): return self.marker(observation) >= 1
    def finished(self, observation): return self.marker(observation) >= 2
    def act(self, observation):
        self.calls += 1
        return self.calls
'''

SKILL_B = '''class Driver:
    def reset(self): pass
    def act(self, observation): return 4
def make_policy(): return Driver()
'''


def qualify(source_root, output):
    commit = subprocess.check_output(["git", "-C", str(source_root), "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(source_root), "status", "--porcelain"], text=True).strip()
    process = source_root / "research/jaxatari/policy_process.py"
    worker = process.with_name("policy_worker.py")
    python = Path(sys.executable).resolve()
    if commit != EXPECTED_SOURCE or dirty:
        raise ValueError("Selected worker source must be clean at the explicit A3.2 pilot revision")
    if (sha(process), sha(worker), sha(python)) != (EXPECTED_PROCESS, EXPECTED_WORKER, EXPECTED_PYTHON):
        raise ValueError("Actual process/worker/Python differs from the predeclared local interface")
    output.mkdir(parents=True, exist_ok=False)
    result = {"status": "failed", "source_commit": commit, "source_root": str(source_root),
              "policy_process_sha256": sha(process), "policy_worker_sha256": sha(worker),
              "python": str(python), "python_sha256": sha(python), "qualifier_sha256": sha(Path(__file__)),
              "simulation_frames": 0, "provider_requests": 0, "policy_workers_started": 0,
              "developer_synthetic_only": True,
              "limitations": ["No simulator, public transport/broker, model learner or capsule was exercised.",
                              "This is actual native worker execution, not an independent discovery or learned skill.",
                              "Seatbelt success is scoped to these programs and pinned workers; full OS/data closure is not asserted.",
                              "O08 effective-start variation/generalization and O13 own-learner utility remain open."]}
    try:
        spec = importlib.util.spec_from_file_location("qualified_actual_policy_process", process)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        result["constructor_signature"] = str(inspect.signature(module.PolicyProcess))
        (output / "adaptive_policy.py").write_text(ADAPTIVE)
        with module.PolicyProcess(ADAPTIVE, python=python) as adaptive:
            result["policy_workers_started"] += 1
            adaptive.reset()
            reference = [adaptive.act(public(x, 0, step)) for step, x in enumerate([2, 2, 8])]
            assert reference == [3, 3, 4]
            generated = replay_source(reference, padding_action=0)
            # The reference-derived source is immutable before the test sequence.
            (output / "frozen_replay_policy.py").write_text(generated)
            with module.PolicyProcess(generated, python=python) as replay:
                result["policy_workers_started"] += 1
                adaptive.reset(); replay.reset()
                inputs = [public(x, 0, step) for step, x in enumerate([2, 8, 2, 8])]
                adaptive_actions = [adaptive.act(observation) for observation in inputs]
                replay_actions = [replay.act(observation) for observation in inputs]
                assert adaptive_actions == [3, 4, 3, 4] and replay_actions == [3, 3, 4, 0]
                replay.reset()
                assert replay.act(public(8, 0, 0)) == 3
        result["replay"] = {"reference_actions": reference, "adaptive_actions": adaptive_actions,
                            "fixed_replay_actions": replay_actions, "padding_action": 0,
                            "reset_restarts_sequence": True, "generated_policy_sha256": sha(output / "frozen_replay_policy.py"),
                            "scope": "Synthetic input sensitivity and same native process route; no game-performance comparison."}
        registry = CapabilityRegistry(output / "own_synthetic_registry", "developer-worker-qualification", require_empty=True)
        a = registry.register("synthetic_observed_stage", SKILL_A, max_decisions=3,
                              evidence_record_ids=["authored-synthetic-interface-case-A"])
        b = registry.register("synthetic_bounded_stage", SKILL_B, max_decisions=2,
                              evidence_record_ids=["authored-synthetic-interface-case-B"])
        packed, metadata = registry.compose([a, b, a], fallback_action=0)
        (output / "packed_policy.py").write_text(packed)
        (output / "packed_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
        with module.PolicyProcess(packed, python=python) as composed:
            result["policy_workers_started"] += 1
            composed.reset()
            actions = [composed.act(public(2, marker, step)) for step, marker in enumerate([0, 1, 1, 2, 2, 1, 2, 1])]
            assert actions == [0, 1, 2, 4, 4, 1, 0, 0]
            composed.reset()
            after_reset = [composed.act(public(2, marker, step)) for step, marker in enumerate([1, 1, 2])]
            assert after_reset == [1, 2, 4]
        result["capabilities"] = {"actions": actions, "actions_after_full_reset": after_reset,
                                  "packed_policy_sha256": metadata["packed_policy_sha256"],
                                  "qualified_behaviors": ["ineligible start returns declared fallback", "observed postcondition advances plan",
                                                          "activation bound advances plan", "reused stateful capability resets",
                                                          "completed plan returns fallback", "full reset restarts plan",
                                                          "registered dataclass module and make_policy factory execute in Seatbelt"],
                                  "scope": "Developer synthetic execution-interface evidence; zero empirical learned capabilities."}
        result["status"] = "passed"
    except BaseException as error:
        result["error"] = type(error).__name__ + ": " + str(error)
        raise
    finally:
        result["artifact_sha256"] = {str(p.relative_to(output)): sha(p) for p in sorted(output.rglob("*")) if p.is_file()}
        (output / "RESULT.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    qualify(args.source_root.resolve(), args.output.resolve())
