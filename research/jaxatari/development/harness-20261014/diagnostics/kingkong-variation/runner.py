#!/usr/bin/env python3
"""Six fixed phases via public Environment and identical sandboxed policy route.

Default is a zero-frame plan. --execute requires independently Root-frozen
inputs, runtime/loading closures and a committed canonical reservation receipt.
This client never reserves, launches Broker, reads auth or imports the simulator.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import importlib.util
import inspect
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contract as c

HERE = Path(__file__).resolve().parent


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def exclusive_json(path, value):
    with Path(path).open("xb") as stream:
        stream.write(c.encoded(value) + b"\n"); stream.flush(); os.fsync(stream.fileno())
    descriptor = os.open(Path(path).parent, os.O_RDONLY)
    try: os.fsync(descriptor)
    finally: os.close(descriptor)


class Journal:
    def __init__(self, path):
        self.stream = Path(path).open("xb")
        self.sequence = 0

    def emit(self, kind, **data):
        row = {"sequence": self.sequence, "recorded_monotonic": time.monotonic(), "event": kind, **data}
        self.stream.write(c.encoded(row) + b"\n"); self.stream.flush(); os.fsync(self.stream.fileno())
        self.sequence += 1

    def close(self):
        self.stream.close()


@contextmanager
def wall_limit(seconds):
    def expired(*_): raise TimeoutError("Declared operational safety boundary")
    previous = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, max(.001, seconds))
    try: yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def trace_signature(case):
    return c.digest({"initial": c.canonical_observation(case["initial"]),
                     "rows": [{**{k: row[k] for k in ("action", "reward", "terminated", "truncated", "termination_reason", "native_frames")},
                               "observation_after": c.canonical_observation(row["observation_after"])} for row in case["rows"]]})


def collect_case(case, adapter_factory, process_factory, source, budget, journal, max_decisions=c.MAX_DECISIONS):
    """Injectable pure orchestration; Toy qualification never uses real reset.

    The executable binding always fixes1024 decisions. A test-only shorter
    horizon here is not a selectable real-game execution contract.
    """
    record = {**case, "status": "failed", "rows": [], "actions": [], "native_frames": 0,
              "cleanup_errors": [], "initial": None, "bounded_return": None}
    adapter = process = None
    primary = None
    journal.emit("case_started", case=case)
    try:
        process = process_factory(source); process.reset()
        adapter = adapter_factory()
        journal.emit("before_reset", case_id=case["case_id"], seed=case["seed"], promised_startup_frames=0)
        observation = c.public_observation(adapter.reset(case["seed"], max_decisions=max_decisions))
        if observation["episode_step"] != 0 or adapter.done:
            raise ValueError("Reset must expose a live step-zero public observation")
        record["initial"] = observation
        journal.emit("after_reset", case_id=case["case_id"], observation=observation)
        for decision in range(max_decisions):
            if adapter.done: break
            action = process.act(c.public_observation(observation))
            if type(action) is not int or not 0 <= action < 18:
                raise ValueError("Illegal controller action")
            if budget["known_native_frames"] + budget["inflight_native_upper"] + 4 > budget["maximum"]:
                raise ValueError("Declared total frame ceiling before next step")
            # Persist intent before requesting an effect. A lost response leaves
            # an explicit upper bound; Root's Broker ledger remains authoritative.
            journal.emit("before_step", case_id=case["case_id"], decision=decision, action=action,
                         observation_before=observation, known_native_frames=budget["known_native_frames"],
                         possible_next_native_frames=4)
            budget["inflight_native_upper"] = 4
            transition = adapter.step(action)
            used = transition.get("native_frames")
            if type(used) is not int or not 1 <= used <= 4:
                raise ValueError("Unconfirmed native frame accounting")
            budget["known_native_frames"] += used
            budget["inflight_native_upper"] = 0
            record["native_frames"] += used
            # Public Experiments rows name input and successor separately.
            # Runtime.step's internal row shape is deliberately not this API.
            if transition.get("action") != action or c.encoded(c.public_observation(transition["observation"])) != c.encoded(observation):
                raise ValueError("Public action/input observation echo mismatch")
            after = c.public_observation(transition["next_observation"])
            if after["episode_step"] != decision + 1 or c.encoded(after) != c.encoded(c.public_observation(adapter.observation)):
                raise ValueError("Public transition/current observation mismatch")
            reward = transition.get("reward")
            terminated, truncated = transition.get("terminated"), transition.get("truncated")
            reason = transition.get("termination_reason")
            if not c.finite_number(reward) or type(terminated) is not bool or type(truncated) is not bool or terminated and truncated:
                raise ValueError("Invalid public reward/end flags")
            expected = "game_over" if terminated else "decision_guard" if truncated else None
            if reason != expected or adapter.done != (terminated or truncated):
                raise ValueError("Public end class mismatch")
            if not terminated and used != 4 or truncated and decision + 1 != max_decisions:
                raise ValueError("Nonterminal partial step or incomplete horizon")
            row = {"decision": decision, "action": action, "observation_before": observation,
                   "observation_after": after, "reward": reward, "terminated": terminated,
                   "truncated": truncated, "termination_reason": reason, "native_frames": used,
                   "case_native_frames": record["native_frames"]}
            record["rows"].append(row); record["actions"].append(action)
            journal.emit("after_step", case_id=case["case_id"], row=row,
                         known_native_frames=budget["known_native_frames"])
            observation = after
        if not record["rows"] or not adapter.done:
            raise ValueError("No natural end or exact declared horizon")
        final = record["rows"][-1]
        if final["truncated"] and (record["native_frames"] != max_decisions * 4 or len(record["rows"]) != max_decisions):
            raise ValueError("Incomplete declared horizon")
        record.update(status="completed", episode_end="natural" if final["terminated"] else "horizon",
                      bounded_return=sum(row["reward"] for row in record["rows"]),
                      public_trace_sha256=trace_signature(record))
    except BaseException as error:
        primary = error
        record["error"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        for label, value in (("policy_worker", process), ("public_environment", adapter)):
            if value is not None:
                try: value.close()
                except BaseException as error:
                    record["cleanup_errors"].append({"resource": label, "type": type(error).__name__, "message": str(error)})
        record["observed_prefix_return"] = sum(row["reward"] for row in record["rows"])
        record["decisions"] = len(record["rows"])
        try: journal.emit("case_finished", case={k: v for k, v in record.items() if k not in ("rows", "initial")}, budget=budget)
        except BaseException as error:
            record["journal_error"] = type(error).__name__
            if primary is None: primary = error
    return record, primary


def observations(case):
    return [case["initial"]] + [r["observation_after"] for r in case["rows"]]


def boxes(obs, categories):
    return sorted([[o["category"], o["x"], o["y"], o["width"], o["height"]]
                   for o in obs["objects"] if o["category"] in categories], key=c.encoded)


def exposed(obs):
    for player in boxes(obs, {"Player"}):
        for hazard in boxes(obs, {"Bomb", "MagicBomb"}):
            _, x, y, w, h = player; _, hx, hy, hw, hh = hazard
            dx = max(x - hx - hw, hx - x - w, 0)
            dy = max(y - hy - hh, hy - y - h, 0)
            if dx <= 40 and dy <= 24: return True
    return False


def variation(reference, other):
    a, b = observations(reference), observations(other)
    common = min(len(a), len(b)); first = hazard = relevant = None
    for i in range(common):
        if i and reference["actions"][i-1] != other["actions"][i-1]:
            raise ValueError("Seed attribution requires identical executed actions")
        if first is None and c.digest(c.canonical_observation(a[i])) != c.digest(c.canonical_observation(b[i])):
            first = i
        differs = boxes(a[i], {"Bomb", "MagicBomb"}) != boxes(b[i], {"Bomb", "MagicBomb"})
        if differs and hazard is None: hazard = i
        if differs and relevant is None and (exposed(a[i]) or exposed(b[i])) and i + 1 < common:
            relevant = i
    return {"case_id": other["case_id"], "common_public_observations": common,
            "first_public_difference": first, "first_bomb_difference": hazard,
            "first_relevant_bomb_difference_with_following_observation": relevant,
            "relevant_variation_in_scope": relevant is not None,
            "end_or_length_differs": (reference["episode_end"], len(a)) != (other["episode_end"], len(b)),
            "limitation": "Finite public exposure proxy; not collision, feedback necessity or independent learner evidence."}


def run_series(adapter_factory, process_factory, policy_source, seeds, output, *, max_decisions=c.MAX_DECISIONS,
               use_wall_guards=True, journal_factory=Journal):
    output = Path(output); output.mkdir(parents=True, exist_ok=False)
    result = {"revision": c.REVISION, "status": "failed", "cases": [],
              "planned_cases": [p[0] for p in c.PHASES], "budget": {"known_native_frames": 0, "inflight_native_upper": 0,
              "maximum": len(c.PHASES) * max_decisions * 4}, "replay_frozen": False,
              "scope": "One preselected existing controller; no new learner or independent training replication."}
    journal = None; started = time.monotonic(); frozen = None; frozen_sha = None
    try:
        journal = journal_factory(output / "journal.jsonl")
        for index, (name, label, mode) in enumerate(c.PHASES):
            remaining = 600 - (time.monotonic() - started)
            if remaining <= 0: raise TimeoutError("Declared series safety boundary")
            case = {"case_id": name, "seed_label": label, "seed": seeds[label], "mode": mode}
            if mode == "replay":
                if frozen is None or c.file_sha(output / "frozen-replay.json") != frozen_sha:
                    raise ValueError("Persisted reference replay missing or changed")
                source = frozen["source"]
            else: source = policy_source
            if use_wall_guards:
                with wall_limit(min(120, remaining)):
                    record, error = collect_case(case, adapter_factory, process_factory, source, result["budget"], journal, max_decisions)
            else:
                record, error = collect_case(case, adapter_factory, process_factory, source, result["budget"], journal, max_decisions)
            result["cases"].append(record)
            if error is not None or record["status"] != "completed" or record["cleanup_errors"]:
                raise RuntimeError("Case failed; no replacement or later phase") from error
            if index == 0:
                frozen = {"revision": c.REVISION, "source_policy_sha256": hashlib.sha256(policy_source.encode()).hexdigest(),
                          "reference_case": name, "reference_public_trace_sha256": record["public_trace_sha256"],
                          "actions": record["actions"], "padding_action": 0, "source": c.replay_source(record["actions"])}
                exclusive_json(output / "frozen-replay.json", frozen)
                frozen_sha = c.file_sha(output / "frozen-replay.json")
                journal.emit("reference_replay_frozen", file_sha256=frozen_sha, replay_source_sha256=hashlib.sha256(frozen["source"].encode()).hexdigest())
                result.update(replay_frozen=True, frozen_replay_sha256=frozen_sha)
            if index in (1, 2) and record["public_trace_sha256"] != result["cases"][0]["public_trace_sha256"]:
                raise ValueError("Reference reset/replay reproduction failed; stop before variants")
            if index == 4 and record["public_trace_sha256"] != result["cases"][3]["public_trace_sha256"]:
                raise ValueError("A fixed-action repetition failed; stop before B")
        comparisons = [variation(result["cases"][2], result["cases"][i]) for i in (3, 5)]
        result.update(status="completed", comparisons=comparisons,
                      relevant_variation_in_scope=any(v["relevant_variation_in_scope"] for v in comparisons),
                      repetition_scope="R policy/reset/replay and A repeated; B is a single diagnostic case.")
    except BaseException as error:
        result["error"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        result["missing_cases"] = result["planned_cases"][len(result["cases"]):]
        result["elapsed_seconds"] = time.monotonic() - started
        if journal is not None:
            try: journal.close()
            except BaseException as error:
                result.update(status="failed", journal_close_error=type(error).__name__)
        exclusive_json(output / "result.json", result)
    return result


def verify_inputs(args, binding, reservation):
    cases = c.validate_binding(binding, reservation)
    source = args.source_root.resolve()
    if git(source, "rev-parse", "HEAD") != binding["source_commit"] or git(source, "status", "--porcelain"):
        raise ValueError("Exact committed clean diagnostic source required")
    if git(source, "merge-base", c.FOUNDATION, binding["source_commit"]) != c.FOUNDATION:
        raise ValueError("Diagnostic source is not based on selected Foundation")
    expected_paths = {"runner_sha256": Path(__file__), "contract_sha256": HERE / "contract.py",
                      "policy_sha256": args.policy, "policy_process_sha256": source / "research/jaxatari/policy_process.py",
                      "policy_worker_sha256": source / "research/jaxatari/policy_worker.py", "policy_python_sha256": args.python.resolve(),
                      "capsule_manifest_sha256": args.capsule_manifest, "runtime_manifest_sha256": args.runtime_manifest,
                      "loading_manifest_sha256": args.loading_manifest, "root_runtime_qualification_sha256": args.runtime_receipt,
                      "reservation_sha256": args.reservation}
    for key, path in expected_paths.items():
        if c.file_sha(path) != binding[key]: raise ValueError("Frozen bytes changed: " + key)
    for path in (Path(__file__), HERE / "contract.py"):
        relative = str(path.resolve().relative_to(source))
        if subprocess.check_output(["git", "-C", str(source), "show", "HEAD:" + relative]) != path.read_bytes():
            raise ValueError("Actual runner source is not tracked byte-identically")
    manifest = json.loads(args.capsule_manifest.read_bytes())
    entries = {p.name for p in args.capsule.iterdir()}
    if set(manifest) != c.PUBLIC_FILES or not c.PUBLIC_FILES <= entries or entries - c.PUBLIC_FILES - {"mailbox", ".python-bin"}:
        raise ValueError("Exactly six frozen public inputs plus known operational directories required")
    for name in entries:
        path = args.capsule / name
        if path.is_symlink(): raise ValueError("No capsule symlinks")
        if name in c.PUBLIC_FILES:
            if not c.is_sha(manifest[name]) or not path.is_file() or c.file_sha(path) != manifest[name]:
                raise ValueError("Changed capsule input")
        elif not path.is_dir() or any(p.is_symlink() for p in path.rglob("*")):
            raise ValueError("Unexpected operative directory")
    runtime = json.loads(args.runtime_manifest.read_bytes()); loading = json.loads(args.loading_manifest.read_bytes())
    c.verify_manifest(runtime); c.verify_manifest(loading)
    if set(loading.get("trees", {})) != {"upstream", "sprites", "site_packages", "python_stdlib"}:
        raise ValueError("Explicit upstream/assets/dependency/stdlib byte trees required")
    for path in (source / "research/jaxatari/scaffolds/common/runtime.py", source / "research/jaxatari/scaffolds/common/projection.py",
                 source / "research/jaxatari/scaffolds/common/kingkong_sensor.py", source / "research/jaxatari/scaffolds/common/broker.py",
                 source / "research/jaxatari/policy_process.py", source / "research/jaxatari/policy_worker.py"):
        if runtime["files"].get(str(path)) != c.file_sha(path): raise ValueError("Missing live runtime source binding")
        relative = str(path.relative_to(source))
        if subprocess.check_output(["git", "-C", str(source), "show", c.FOUNDATION + ":" + relative]) != path.read_bytes():
            raise ValueError("Diagnosis must not alter the Foundation runtime/worker")
    if not any(name.endswith("/jax_kingkong.py") and value == c.NATIVE_SHA for name, value in runtime["files"].items()):
        raise ValueError("Expected KingKong native source not in closure")
    receipt = json.loads(args.runtime_receipt.read_bytes())
    for key in ("diagnostic_id", "source_commit", "runtime_manifest_sha256", "loading_manifest_sha256", "policy_sha256",
                "policy_process_sha256", "policy_worker_sha256", "policy_python_sha256"):
        if receipt.get(key) != binding[key]: raise ValueError("Root qualification mismatch: " + key)
    if receipt.get("status") != "qualified" or receipt.get("verified_before_execution") is not True or receipt.get("policy_isolation_verified") is not True or receipt.get("loading_coverage_verified") is not True:
        raise ValueError("Root runtime/isolation/loading coverage not qualified")
    execution = json.loads(args.execution_receipt.read_bytes())
    for key, expected in (("binding_sha256", c.file_sha(args.binding)), ("reservation_sha256", c.file_sha(args.reservation)),
                          ("diagnostic_id", binding["diagnostic_id"]), ("model_requests", 0), ("authentication_imported", False),
                          ("claim_state", "consumed-before-attempt"), ("client_output", str(args.output.resolve()))):
        if type(execution.get(key)) is not type(expected) or execution[key] != expected:
            raise ValueError("Root execution receipt mismatch: " + key)
    ledger = Path(execution["canonical_ledger_path"])
    ledger_root = Path(git(ledger.parent, "rev-parse", "--show-toplevel"))
    relative = str(ledger.resolve().relative_to(ledger_root))
    raw = ledger.read_bytes()
    if git(ledger_root, "rev-parse", "HEAD") != execution["canonical_ledger_commit"] or subprocess.check_output(["git", "-C", str(ledger_root), "show", "HEAD:" + relative]) != raw:
        raise ValueError("Canonical reservation ledger must be committed at declared revision")
    entry = json.loads(raw)[execution["canonical_entry_key"]]
    if entry.get("binding_sha256") != c.file_sha(args.binding) or entry.get("status") != "reserved-unused":
        raise ValueError("Canonical ledger does not bind this unused diagnosis")
    return cases


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    for name in ("binding", "reservation", "source-root", "policy", "python", "capsule", "capsule-manifest",
                 "runtime-manifest", "loading-manifest", "runtime-receipt", "execution-receipt", "output"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    if not args.execute:
        print(json.dumps({"revision": c.REVISION, "status": "unreserved-plan", "phases": c.PHASES,
                          "maximum_native_frames": c.MAX_FRAMES, "frames_executed": 0,
                          "policy_sha256": c.POLICY_SHA, "route": "public Environment; same isolated PolicyProcess in every phase"}))
        return
    if any(getattr(args, name) is None for name in vars(args) if name != "execute"):
        parser.error("All frozen identity, reservation and public-input paths are required")
    if args.output.exists(): raise ValueError("Never overwrite or retry a diagnostic output")
    binding = json.loads(args.binding.read_bytes()); reservation = json.loads(args.reservation.read_bytes())
    verify_inputs(args, binding, reservation)
    # Fixed beside the Root receipt, not the caller-selected output. Even a
    # failed preflight cannot be rerun under the same execution receipt.
    exclusive_json(args.execution_receipt.with_suffix(".client-claim.json"),
                   {"binding_sha256": c.file_sha(args.binding), "output": str(args.output.resolve()), "pid": os.getpid()})
    sys.path.insert(0, str(args.capsule.resolve()))
    public = load_module("environment", args.capsule / "environment.py")
    if Path(sys.modules["lab"].__file__).resolve() != (args.capsule / "lab.py").resolve():
        raise ValueError("Wrong actual public transport import")
    if str(inspect.signature(public.Environment.reset)) != "(self, seed=0, *, max_decisions=None)" or str(inspect.signature(public.Environment.step)) != "(self, action, *, annotation=None)":
        raise ValueError("Actual public API signature changed")
    isolated = load_module("kingkong_qualified_policy_process", args.source_root / "research/jaxatari/policy_process.py")
    def factory(source): return isolated.PolicyProcess(source, python=args.python.resolve())
    result = run_series(public.Environment, factory, args.policy.read_bytes().decode("utf-8"), binding["seeds"], args.output)
    # Root also compares protected Broker accounting and before/after runtime.
    # This metadata check cannot replace that authoritative outer settlement.
    try:
        c.verify_manifest(json.loads(args.runtime_manifest.read_bytes()))
        c.verify_manifest(json.loads(args.loading_manifest.read_bytes()))
        exclusive_json(args.output / "after-identity.json", {"status": "passed", "root_must_settle_broker": True})
    except BaseException as error:
        exclusive_json(args.output / "after-identity.json", {"status": "failed", "error": type(error).__name__})
        raise
    if result["status"] != "completed": raise SystemExit(1)


if __name__ == "__main__": main()
