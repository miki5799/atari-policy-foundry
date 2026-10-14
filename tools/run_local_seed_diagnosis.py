#!/usr/bin/env python3
"""Coordinator-only local diagnosis; never starts a learner or model request.

Prepare freezes the selected implementation, public inputs and evaluator and
reserves five real seeds. Execution additionally requires a committed canonical
ledger entry. Three exploration seeds are tested; protected folds stay unused.
The diagnostic client is trusted coordinator code using only the public API,
not an independent learner or a claim that coordinator code is sandboxed.
"""
from __future__ import annotations

import argparse
import datetime
import fcntl
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

MAX_FRAMES = 24576
ID = "harness-kangaroo-seed-diagnosis-20261014"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def write(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
    temporary.replace(path)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def source_modules(source, commit):
    if git(source, "rev-parse", "HEAD") != commit or git(source, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Selected implementation must remain clean at the exact frozen commit")
    base = source / "research/jaxatari/scaffolds"
    sys.path[:0] = [str(base), str(base / "common")]
    return importlib.import_module("prepare"), importlib.import_module("supervisor")


def registry_update(registry, change):
    with registry.with_name("run-registry.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        raw = registry.read_bytes()  # Missing registry fails; never initialize it.
        data = json.loads(raw)
        result = change(data, hashlib.sha256(raw).hexdigest())
        write(registry, data)
        return result


def prepare(args):
    if args.output.exists():
        raise ValueError("Diagnostic destination already exists; never retry a reservation")
    if not args.ledger.is_file() or not args.runner.is_file():
        raise ValueError("Read the canonical ledger and select a committed diagnostic runner first")
    runner_root = Path(git(args.runner.parent, "rev-parse", "--show-toplevel"))
    if git(runner_root, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Commit diagnostic runner changes before reservation")
    runner_relative = str(args.runner.relative_to(runner_root))
    committed_runner = subprocess.check_output(["git", "-C", str(runner_root), "show", "HEAD:" + runner_relative])
    if hashlib.sha256(committed_runner).hexdigest() != sha(args.runner):
        raise ValueError("Diagnostic runner must be byte-identical to its committed source")
    export, supervisor = source_modules(args.source, args.source_commit)
    config = export.export("kangaroo", args.output, ID, learning_frames=MAX_FRAMES, safety_seconds=600)
    private = args.output / "private"
    private.mkdir()
    sentinel = private / "source-isolation-sentinel"
    sentinel.write_text("coordinator private sentinel\n")
    from learner_context import inspect
    identity = inspect(config, require_auth=False)
    preflight_home = private / "preflight-cli-home"
    preflight_home.mkdir(mode=0o700)
    local_environment = {k: v for k, v in os.environ.items() if k in ("PATH", "TMPDIR", "LANG", "LC_ALL")}
    local_environment.update(HOME=str(preflight_home), CODEX_HOME=str(preflight_home))
    probe_code = ("import json,sys; sys.path.insert(0,sys.argv[1]); from learner_runtime import prepare; "
                  "print(json.dumps(prepare(sys.argv[2],sys.argv[3],sys.argv[4],sys.argv[5:])))")
    preflight_command = [config["learner_python"], "-B", "-c", probe_code, str(args.source / "research/jaxatari/scaffolds/common"),
                         str(args.output / "capsule"), config["learner_python"], config["codex_executable"],
                         str(args.source / "research/jaxatari/scaffolds/common/broker.py"),
                         str(supervisor.LOCAL / "upstream/pyproject.toml"), str(sentinel)]
    preflight = json.loads(subprocess.check_output(preflight_command, env=local_environment, text=True, timeout=90))
    runtime = supervisor.runtime_identity()
    write(args.output / "runtime-manifest.json", runtime)
    write(private / "python-preflight.json", preflight)
    manifest_path = args.output / "capsule-manifest.json"
    def reserve(data, before_hash):
        if ID in data["runs"]:
            raise ValueError("Diagnostic ID already registered")
        seed = data["next_seed"]
        if type(seed) is not int or not 100000000 <= seed <= 2**32 - 5:
            raise ValueError("Invalid or exhausted authoritative seed namespace")
        seeds = list(range(seed, seed + 5))
        data["next_seed"] += 5
        receipt = {"diagnostic_id": ID, "game": "kangaroo", "source_commit": args.source_commit,
                   "seeds": seeds[:3], "protected_reserved_unused_seeds": seeds[3:],
                   "development_folds": {"exploration": seeds[:3], "validation-a": [[seeds[3]]], "validation-b": [[seeds[4]]]},
                   "max_native_frames": MAX_FRAMES, "state": "reserved-unused", "reserved_at": utc(),
                   "registry_before_sha256": before_hash, "ledger_before_sha256": sha(args.ledger),
                   "scope": "Local public-API diagnosis only; no model, policy adaptation or final panel"}
        data["runs"][ID] = {**receipt, "status": "reserved-unused", "path": str(args.output), "evaluation_seeds": [],
                             "all_reserved_seeds": seeds, "reservation_path": str(args.output / "reservation.json")}
        return receipt
    reservation = registry_update(args.registry, reserve)
    write(args.output / "reservation.json", reservation)
    sys.path.insert(0, str(args.runner.parent))
    diagnostic = importlib.import_module(args.runner.stem)
    receipt = {"diagnostic_id": ID, "game": "kangaroo", "source_commit": args.source_commit,
               "runtime_manifest_sha256": sha(args.output / "runtime-manifest.json"),
               "broker_sha256": sha(args.source / "research/jaxatari/scaffolds/common/broker.py"),
               "public_environment_sha256": sha(args.output / "capsule/environment.py"),
               "public_api_shape": diagnostic.public_api_shape((args.output / "capsule/environment.py").read_text()),
               "status": "qualified", "verified_before_execution": True, "sandbox_preflight_sha256": sha(private / "python-preflight.json"),
               "coordinator_client_scope": "Trusted coordinator driver; exact learner tool profile is separately probed, no independent discovery claim",
               "sandbox_preflight_home": "Fresh private home with no authentication copy; inherited credential/app variables excluded",
               "authentication_imported": False, "model_requests": 0, "learner_runtime_identity": identity}
    write(args.output / "root-runtime-qualification.json", receipt)
    binding = {**{k: receipt[k] for k in ("diagnostic_id", "game", "source_commit", "runtime_manifest_sha256", "broker_sha256")},
               "capsule_manifest_sha256": sha(manifest_path), "root_runtime_qualification_sha256": sha(args.output / "root-runtime-qualification.json"),
               "seeds": reservation["seeds"], "action_repeat": 4, "max_decisions": 512, "repeats": 2,
               "max_native_frames": MAX_FRAMES, "startup_noop_frames": 0, "ledger_revision": git(args.ledger.parent, "rev-parse", "HEAD"),
               "diagnostic_wall_safety_seconds": 600,
               "registry_record": ID, "execution_authorized": True, "status": "frozen", "runner_sha256": sha(args.runner),
               "runner_source_commit": git(runner_root, "rev-parse", "HEAD"), "coordinator_driver_sha256": sha(__file__),
               "reservation_sha256": sha(args.output / "reservation.json"), "config_sha256": sha(args.output / "config.json"),
               "protected_reserved_unused_seeds": reservation["protected_reserved_unused_seeds"]}
    diagnostic.validate_binding(binding, reservation)
    diagnostic.verify_capsule(binding, args.output / "capsule", manifest_path, args.output / "root-runtime-qualification.json")
    write(args.output / "binding.json", binding)
    print(json.dumps({"status": "prepared-reserved-unused", "diagnostic_id": ID, "native_frames": 0,
                      "binding_sha256": sha(args.output / "binding.json"), "seeds": binding["seeds"],
                      "protected_reserved_unused_seeds": binding["protected_reserved_unused_seeds"]}))


def execute(args):
    binding = json.loads((args.output / "binding.json").read_text())
    reservation = json.loads((args.output / "reservation.json").read_text())
    entry = json.loads(args.ledger.read_text()).get(ID.replace("-", "_"))
    if not entry or entry.get("binding_sha256") != sha(args.output / "binding.json") or entry.get("status") != "reserved-unused":
        raise ValueError("Committed canonical ledger must bind this fresh reservation before execution")
    ledger_relative = str(args.ledger.relative_to(Path(git(args.ledger.parent, "rev-parse", "--show-toplevel"))))
    if git(args.ledger.parent, "show", "HEAD:" + ledger_relative) != args.ledger.read_text().strip():
        raise ValueError("Canonical reservation ledger is not committed")
    if sha(__file__) != binding["coordinator_driver_sha256"] or sha(args.runner) != binding["runner_sha256"]:
        raise ValueError("Diagnostic evaluator changed after freezing")
    if sha(args.output / "reservation.json") != binding["reservation_sha256"] or sha(args.output / "config.json") != binding["config_sha256"]:
        raise ValueError("Diagnostic reservation or configuration changed after freezing")
    receipt_path = args.output / "root-runtime-qualification.json"
    if sha(receipt_path) != binding["root_runtime_qualification_sha256"]:
        raise ValueError("Before-execution qualification receipt changed")
    receipt = json.loads(receipt_path.read_text())
    preflight_path = args.output / "private/python-preflight.json"
    if sha(preflight_path) != receipt["sandbox_preflight_sha256"]:
        raise ValueError("Selected tool sandbox preflight changed")
    preflight = json.loads(preflight_path.read_text())
    for name, expected in preflight["launcher_sha256"].items():
        if sha(args.output / "capsule" / name) != expected:
            raise ValueError("Public Python wrapper changed after preflight")
    _, supervisor = source_modules(args.source, binding["source_commit"])
    from learner_context import inspect
    config = json.loads((args.output / "config.json").read_text())
    if inspect(config, require_auth=False) != receipt["learner_runtime_identity"]:
        raise ValueError("Sandbox CLI identity changed after preflight")
    if digest(supervisor.runtime_identity()) != digest(json.loads((args.output / "runtime-manifest.json").read_text())):
        raise ValueError("Runtime source/assets/interpreter identity changed after reservation")
    from broker import Broker  # Validate import before consuming the reservation.
    def claim(data, _):
        item = data["runs"][ID]
        if item["status"] != "reserved-unused" or item["seeds"] != binding["seeds"]:
            raise ValueError("Diagnostic already attempted or authoritative reservation changed")
        item.update(status="consumed-before-attempt", attempted_at=utc())
    registry_update(args.registry, claim)
    broker = None
    child = None
    status = {"diagnostic_id": ID, "status": "failed", "model_requests": 0, "authentication_imported": False}
    try:
        broker = Broker(args.output / "capsule", args.output / "private", time.time() + binding["diagnostic_wall_safety_seconds"],
                        frame_budget=MAX_FRAMES, game="kangaroo", development_folds=reservation["development_folds"])
        command = [config["learner_python"], "-S", "-B", str(args.runner), "--execute", "--binding", str(args.output / "binding.json"),
                   "--reservation", str(args.output / "reservation.json"), "--capsule", str(args.output / "capsule"),
                   "--capsule-manifest", str(args.output / "capsule-manifest.json"), "--root-runtime-qualification", str(args.output / "root-runtime-qualification.json"),
                   "--output", str(args.output / "result.json")]
        environment = {k: v for k, v in os.environ.items() if k in ("PATH", "TMPDIR", "LANG", "LC_ALL")}
        environment.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
        with (args.output / "client.log").open("x") as log:
            child = subprocess.Popen(command, cwd=args.output / "capsule", env=environment, stdout=log, stderr=subprocess.STDOUT)
            while child.poll() is None:
                if time.time() >= broker.deadline:
                    raise TimeoutError("Bounded local diagnostic deadline reached")
                broker.poll_once()
                time.sleep(0.002)
        status.update(client_exit_code=child.returncode, budget=broker.status())
        if child.returncode:
            raise RuntimeError("Public diagnostic client failed; preserve log/progress and broker accounting")
        result = json.loads((args.output / "result.json").read_text())
        if result["native_frames_used"] != broker.completed_frames or broker.charged_frames > MAX_FRAMES:
            raise ValueError("Public trace and authoritative broker accounting disagree")
        if digest(supervisor.runtime_identity()) != digest(json.loads((args.output / "runtime-manifest.json").read_text())):
            raise ValueError("Runtime identity changed during the local diagnosis")
        status.update(status="completed", actual_native_frames=broker.completed_frames,
                      runtime_identity_verified_after=True,
                      protected_reserved_unused_seeds=reservation["protected_reserved_unused_seeds"])
    except BaseException as exc:
        status["error"] = type(exc).__name__ + ": " + str(exc)
        raise
    finally:
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill(); child.wait()
        if broker is not None:
            try:
                status["budget"] = broker.status()
            except BaseException as exc:
                status.update(status="failed", budget_capture_error=type(exc).__name__ + ": " + str(exc))
            try:
                broker.close()
            except BaseException as exc:
                status.update(status="failed", close_error=type(exc).__name__ + ": " + str(exc))
        write(args.output / "execution-status.json", status)
        def finish(data, _):
            data["runs"][ID].update(status=status["status"], finished_at=utc(),
                native_frames_charged=status.get("budget", {}).get("charged_native_frames"),
                native_frames_completed=status.get("budget", {}).get("completed_native_frames"),
                protected_reserved_unused_seeds=reservation["protected_reserved_unused_seeds"],
                result_path=str(args.output / "result.json"), execution_status_path=str(args.output / "execution-status.json"))
        registry_update(args.registry, finish)
    if status["status"] != "completed":
        raise RuntimeError("Diagnostic failed during shutdown; retained execution status is authoritative")
    print(json.dumps(status))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "execute"))
    for name in ("source", "runner", "output", "registry", "ledger"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()
    for name in ("source", "runner", "output", "registry", "ledger"):
        setattr(args, name, getattr(args, name).resolve())
    try:
        (prepare if args.mode == "prepare" else execute)(args)
    except BaseException as exc:
        if args.mode == "prepare" and args.output.is_dir():
            write(args.output / "preparation-failure.json", {"status": "failed", "native_frames": 0,
                  "error": type(exc).__name__ + ": " + str(exc), "reservation_retained_if_created": True})
        elif args.output.is_dir() and not (args.output / "execution-status.json").exists():
            write(args.output / "execution-gate-failure.json", {"status": "failed", "at": utc(),
                  "error": type(exc).__name__ + ": " + str(exc), "reservation_and_uncertain_effects_retained": True})
        raise


if __name__ == "__main__":
    main()
