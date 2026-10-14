#!/usr/bin/env python3
"""Bounded identical-action seed diagnosis through an exported public API.

Default operation only prints a zero-frame plan. Execution requires an explicit
root-approved frozen diagnostic binding and reservation receipt. No reservation,
ledger mutation, model call, implicit extension or simulator import occurs here.
The coordinator must start the already qualified diagnostic broker separately.
"""
from __future__ import annotations

import argparse
import ast
from collections import defaultdict
import hashlib
import importlib
import inspect
import json
from pathlib import Path
import sys

TRANSPORT_FIELDS = {"seed", "session", "history", "history_id", "timestamp", "seconds"}
PUBLIC_FILES = {"AGENTS.md", "RUN.md", "GAME.md", "TOOLS.md", "lab.py", "environment.py"}
OPERATIVE_DIRECTORIES = {"mailbox", ".python-bin"}


def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def public_api_shape(source):
    """Inspect the actual exported API source without opening a broker session."""
    module = ast.parse(source)
    classes = [n for n in module.body if isinstance(n, ast.ClassDef) and n.name == "Environment"]
    if len(classes) != 1:
        raise ValueError("Expected exactly one public Environment class")
    functions = {n.name: n for n in classes[0].body if isinstance(n, ast.FunctionDef)}
    expected = {"reset": (["self", "seed"], ["max_decisions"]),
                "step": (["self", "action"], ["annotation"]),
                "close": (["self"], [])}
    shapes = {}
    for name, (positional, keyword) in expected.items():
        node = functions.get(name)
        if node is None:
            raise ValueError("Public API method missing: " + name)
        a = node.args
        shape = ([p.arg for p in a.posonlyargs + a.args], [p.arg for p in a.kwonlyargs])
        if shape != (positional, keyword) or a.vararg or a.kwarg:
            raise ValueError("Public API signature is not qualified: " + name)
        shapes[name] = {"positional": shape[0], "keyword_only": shape[1]}
    return shapes


def verify_capsule(binding, capsule, manifest_path, runtime_receipt_path):
    """Verify exact input bytes; broker/runtime checks remain root-attested.

    The public client cannot hash the protected live broker. The external receipt
    must bind a root-performed before-execution identity/isolation check to the
    diagnostic ID. Hashing that receipt is provenance, not continuous OS proof.
    """
    if file_sha(manifest_path) != binding["capsule_manifest_sha256"]:
        raise ValueError("Capsule manifest bytes differ from frozen diagnostic binding")
    manifest = json.loads(manifest_path.read_text())
    if set(manifest) != PUBLIC_FILES:
        raise ValueError("Expected exactly six sanitized public input hashes")
    entries = {p.name for p in capsule.iterdir()}
    if not PUBLIC_FILES.issubset(entries) or entries - PUBLIC_FILES - OPERATIVE_DIRECTORIES:
        raise ValueError("Diagnostic capsule has missing public inputs or unknown entries")
    for name in entries.intersection(OPERATIVE_DIRECTORIES):
        directory = capsule / name
        if directory.is_symlink() or not directory.is_dir() or any(p.is_symlink() for p in directory.rglob("*")):
            raise ValueError("Operative capsule directories must be real directories without symlinks")
    for name, expected in manifest.items():
        path = capsule / name
        if path.is_symlink() or not path.is_file() or file_sha(path) != expected:
            raise ValueError("Public capsule input hash mismatch: " + name)
    if file_sha(runtime_receipt_path) != binding["root_runtime_qualification_sha256"]:
        raise ValueError("Root runtime qualification receipt bytes mismatch")
    receipt = json.loads(runtime_receipt_path.read_text())
    for field in ("diagnostic_id", "game", "source_commit", "runtime_manifest_sha256", "broker_sha256"):
        if receipt.get(field) != binding[field]:
            raise ValueError("Root runtime qualification receipt identity mismatch: " + field)
    if receipt.get("status") != "qualified" or receipt.get("verified_before_execution") is not True:
        raise ValueError("Root has not attested the actual before-execution runtime/broker checks")
    shape = public_api_shape((capsule / "environment.py").read_text())
    if receipt.get("public_environment_sha256") != manifest["environment.py"] or receipt.get("public_api_shape") != shape:
        raise ValueError("Root qualification does not bind this actual exported public API")
    return {"public_inputs_verified": manifest, "public_api_shape": shape,
            "root_runtime_qualification_sha256": binding["root_runtime_qualification_sha256"],
            "runtime_identity_scope": "Root external before-execution broker/runtime attestation; public runner does not continuously rehash protected live sources."}


def physical(value):
    if isinstance(value, dict):
        return {k: physical(v) for k, v in value.items() if k not in TRANSPORT_FIELDS}
    if isinstance(value, list):
        return [physical(v) for v in value]
    return value


def digest(value):
    return hashlib.sha256(json.dumps(physical(value), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def planned_cases(seeds, repeats=2, decisions=512):
    if repeats < 2 or decisions <= 0 or not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("Use distinct seeds, positive horizon and at least two repeats")
    sequences = {
        "noop": ["NOOP"] * decisions,
        "fixed_movement_fire": [("FIRE", "UP", "RIGHT", "LEFT", "DOWN")[(i // 16) % 5] for i in range(decisions)],
    }
    return [{"seed": seed, "sequence": name, "repeat": repeat, "actions": actions}
            for name, actions in sequences.items() for seed in seeds for repeat in range(repeats)]


def validate_binding(binding, reservation):
    required = ("diagnostic_id", "game", "source_commit", "runtime_manifest_sha256",
                "capsule_manifest_sha256", "seeds", "action_repeat", "max_decisions",
                "repeats", "max_native_frames", "startup_noop_frames", "ledger_revision", "registry_record",
                "broker_sha256", "root_runtime_qualification_sha256")
    missing = [k for k in required if k not in binding or binding[k] is None]
    if missing:
        raise ValueError("Incomplete root diagnostic binding: " + ", ".join(missing))
    if binding.get("execution_authorized") is not True or binding.get("status") != "frozen":
        raise ValueError("Draft diagnostic is not authorized for execution")
    for field in ("diagnostic_id", "game", "source_commit", "seeds", "max_native_frames"):
        if reservation.get(field) != binding[field]:
            raise ValueError("Reservation receipt mismatch: " + field)
    if reservation.get("state") != "reserved-unused" or not reservation.get("reserved_at"):
        raise ValueError("A fresh reservation receipt is required")
    if binding["action_repeat"] != 4 or binding["startup_noop_frames"] != 0:
        raise ValueError("This bounded runner is qualified only for repeat=4, no startup actions")
    for field in ("repeats", "max_decisions", "max_native_frames"):
        if isinstance(binding[field], bool) or not isinstance(binding[field], int) or binding[field] <= 0:
            raise ValueError("Invalid positive integer diagnostic bound: " + field)
    if any(isinstance(s, bool) or not isinstance(s, int) or not 0 <= s < 2**32 for s in binding["seeds"]):
        raise ValueError("Diagnostic seeds must be uint32 integers")
    maximum = len(binding["seeds"]) * binding["repeats"] * 2 * binding["max_decisions"] * binding["action_repeat"]
    if maximum > binding["max_native_frames"]:
        raise ValueError("Case plan exceeds reserved diagnostic frame bound")
    return planned_cases(binding["seeds"], binding["repeats"], binding["max_decisions"])


def collect(adapter_factory, cases, action_repeat=4, max_native_frames=24576, on_progress=None):
    """Adapter contract: reset/step/close and done; public fields only.

    Reset must consume zero native frames under this no-startup-action contract.
    A step can use <= action_repeat frames. Its actual use is retained.
    """
    results = []
    spent = 0
    for case in cases:
        adapter = adapter_factory()
        hashes = []
        rewards = []
        frames = 0
        last = {}
        try:
            observation = adapter.reset(case["seed"], max_decisions=len(case["actions"]))
            hashes.append(digest({"observation": observation}))
            if on_progress:
                on_progress({"phase": "reset", "seed": case["seed"], "sequence": case["sequence"],
                             "repeat": case["repeat"], "public_row_sha256": hashes[-1], "known_native_frames_used": spent})
            for action in case["actions"]:
                if adapter.done:
                    break
                if spent + action_repeat > max_native_frames:
                    raise ValueError("Reserved frame bound reached before next action")
                if on_progress:
                    on_progress({"phase": "before_step", "seed": case["seed"], "sequence": case["sequence"],
                                 "repeat": case["repeat"], "action": action, "known_native_frames_used": spent})
                last = adapter.step(action)
                used = last["native_frames"]
                if isinstance(used, bool) or not isinstance(used, int) or not 0 <= used <= action_repeat:
                    raise ValueError("Unexpected native frame accounting; retain failed diagnosis")
                spent += used
                frames += used
                rewards.append(last["reward"])
                hashes.append(digest({k: last.get(k) for k in ("observation", "reward", "terminated", "truncated", "termination_reason", "native_frames")}))
                if on_progress:
                    on_progress({"phase": "after_step", "seed": case["seed"], "sequence": case["sequence"],
                                 "repeat": case["repeat"], "public_row_sha256": hashes[-1], "known_native_frames_used": spent,
                                 **{k: last.get(k) for k in ("reward", "terminated", "truncated", "termination_reason", "native_frames")}})
            results.append({"seed": case["seed"], "sequence": case["sequence"], "repeat": case["repeat"],
                            "requested_actions_sha256": digest(case["actions"]), "public_row_hashes": hashes,
                            "public_trace_sha256": digest(hashes), "return": sum(rewards),
                            "native_frames": frames, "decisions": len(rewards),
                            "end_reason": last.get("termination_reason"),
                            "horizon_reached": len(rewards) == len(case["actions"])})
            if on_progress:
                on_progress({"phase": "case_completed", "case": results[-1], "known_native_frames_used": spent})
        finally:
            adapter.close()
    return {"cases": results, "native_frames_used": spent, "max_native_frames": max_native_frames,
            "scope": "Hash equality of declared public rows only; no hidden state/fidelity equality claim.",
            "startup_action_frames": 0}


def compare(data):
    groups = defaultdict(list)
    for case in data["cases"]:
        groups[(case["sequence"], case["seed"])].append(case)
    repeats = []
    for (sequence, seed), cases in sorted(groups.items()):
        repeats.append({"sequence": sequence, "seed": seed, "repeats": len(cases),
                        "reproducible_public_trace": len({c["public_trace_sha256"] for c in cases}) == 1})
    sequences = []
    for sequence in sorted({key[0] for key in groups}):
        representatives = [cases[0] for key, cases in sorted(groups.items()) if key[0] == sequence]
        reproducible = all(r["reproducible_public_trace"] for r in repeats if r["sequence"] == sequence)
        distinct = len({c["public_trace_sha256"] for c in representatives})
        sequences.append({"sequence": sequence, "seeds": [c["seed"] for c in representatives],
                          "distinct_public_traces": distinct, "within_seed_reproducible": reproducible,
                          "seed_variation_in_observed_scope": distinct > 1 if reproducible else None,
                          "limitation": "Identical finite traces do not prove global determinism; nondeterministic repeats prevent seed attribution."})
    return {"within_seed_repetition": repeats, "between_seed_comparison": sequences}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--binding", type=Path)
    parser.add_argument("--reservation", type=Path)
    parser.add_argument("--capsule", type=Path)
    parser.add_argument("--capsule-manifest", type=Path)
    parser.add_argument("--root-runtime-qualification", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.execute:
        print(json.dumps({"status": "unreserved-proposal", "seeds": "3 fresh root-reserved diagnostic starts",
                          "repeats_per_seed": 2, "action_sequences": 2, "decisions_per_case": 512,
                          "action_repeat": 4, "max_native_frames": 24576, "frames_executed": 0}))
        return
    if not all((args.binding, args.reservation, args.capsule, args.capsule_manifest, args.root_runtime_qualification, args.output)):
        parser.error("Execution requires binding, reservation, capsule, exact manifest, root runtime qualification and new output path")
    progress_path = args.output.with_suffix(".progress.jsonl")
    if args.output.exists() or progress_path.exists():
        parser.error("Refusing to overwrite an existing diagnostic result")
    binding = json.loads(args.binding.read_text())
    reservation = json.loads(args.reservation.read_text())
    cases = validate_binding(binding, reservation)
    verification = verify_capsule(binding, args.capsule, args.capsule_manifest, args.root_runtime_qualification)
    sys.path.insert(0, str(args.capsule.resolve()))
    public = importlib.import_module("environment")
    expected = (args.capsule / "environment.py").resolve()
    if Path(public.__file__).resolve() != expected:
        raise ValueError("The selected exported public environment was not imported")
    lab_module = sys.modules.get("lab")
    if lab_module is None or Path(lab_module.__file__).resolve() != (args.capsule / "lab.py").resolve():
        raise ValueError("Public API imported a different transport module")
    if str(inspect.signature(public.Environment.reset)) != "(self, seed=0, *, max_decisions=None)" or str(inspect.signature(public.Environment.step)) != "(self, action, *, annotation=None)":
        raise ValueError("Imported public API runtime signature disagrees with qualification")
    # An attempted execution always retains partial evidence on failure. This
    # runner does not consume/cancel the authoritative registry entry itself.
    result = {"binding": binding, "verification": verification, "status": "failed", "scope": "public diagnostic, not learner/final data"}
    last_progress = {}
    progress = progress_path.open("x")
    def record_progress(event):
        last_progress.clear()
        last_progress.update(event)
        progress.write(json.dumps(event) + "\n")
        progress.flush()
    try:
        data = collect(public.Environment, cases, binding["action_repeat"], binding["max_native_frames"], record_progress)
        result.update(status="completed", **data, comparisons=compare(data))
    except BaseException as exc:
        result["error"] = type(exc).__name__ + ": " + str(exc)
        result["last_progress"] = dict(last_progress)
        result["failure_accounting_scope"] = "Progress journal retains known frames and pending step; reconcile uncertain effects with authoritative broker history, never assume rollback."
        raise
    finally:
        progress.close()
        result["progress_journal"] = progress_path.name
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
