#!/usr/bin/env python3
"""Root's bounded byte/Seatbelt qualification; no simulator or seed allocation.

Run only from a clean committed coordinator source. Recheck the exact declared
King Kong draft and use its unchanged normal PolicyProcess for two zero-frame
workers. The resulting receipt covers selected static bytes and actual policy
isolation, never computed dlopen, complete live loading or general descendants.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

DRIVER_COMMIT = "87585956a85fe5298f0a2e0dcf86259b05bda6a0"
CLIENT_COMMIT = "5eef3127f96284290db908b9bace1c65a1573987"
DRAFT_SHA256 = "12d4f5be9b98dde7222f04d08417b0cec943cf32a16ea1b38e0185525baeb9bc"
DRIVER_RELATIVE = Path("research/jaxatari/diagnostics/kingkong_root")
CLIENT_RELATIVE = Path("research/jaxatari/diagnostics/kingkong_variation")
ARTIFACT_NAMES = {"runtime-manifest.json", "loading-manifest.json",
                  "loading-scan-input.json", "static-macho.json"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    with Path(path).open("xb") as stream:
        stream.write((json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+"\n").encode())
        stream.flush()
        os.fsync(stream.fileno())


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def clean_source(root, expected):
    if (git(root, "rev-parse", "HEAD") != expected
            or git(root, "status", "--porcelain")
            or Path(git(root, "rev-parse", "--show-toplevel")).resolve() != root):
        raise ValueError("Exact clean canonical Git checkout required")


def tracked_bytes(root, commit, relative):
    expected = subprocess.check_output(["git", "-C", str(root), "show", commit+":"+str(relative)])
    path = root/relative
    if path.is_symlink() or path.read_bytes() != expected:
        raise ValueError("Import source differs from selected committed bytes")
    return hashlib.sha256(expected).hexdigest()


def qualify(args):
    own = Path(__file__).resolve()
    coordinator = own.parent.parent
    if git(coordinator, "status", "--porcelain"):
        raise ValueError("Commit coordinator qualification source first")
    qualifier_commit, qualifier_sha = git(coordinator, "rev-parse", "HEAD"), sha(own)
    draft_path = args.draft.resolve(strict=True)
    draft_raw = draft_path.read_bytes()
    draft_sha = hashlib.sha256(draft_raw).hexdigest()
    if draft_sha != DRAFT_SHA256:
        raise ValueError("Only the exact reviewed complete Freeze03 draft is qualified")
    draft = json.loads(draft_raw)
    if draft["status"] != "draft-unreserved" or draft["driver_source_commit"] != DRIVER_COMMIT or draft["client_source_commit"] != CLIENT_COMMIT:
        raise ValueError("Only exact reviewed alias-closure preparation")
    # The draft is data, never an authority for choosing Python to import.
    driver_root = (coordinator.parent/"kingkong-root-driver-20261015").resolve(strict=True)
    clean_source(driver_root, DRIVER_COMMIT)
    driver_directory = driver_root/DRIVER_RELATIVE
    expected_driver_files = {str(path): tracked_bytes(driver_root, DRIVER_COMMIT, path.relative_to(driver_root))
                             for path in driver_directory.glob("*.py")}
    if draft["driver_files"] != expected_driver_files:
        raise ValueError("Draft substitutes the canonical driver closure")
    for name in ("contract.py", "runner.py", "loading_closure.py"):
        tracked_bytes(driver_root, DRIVER_COMMIT, CLIENT_RELATIVE/name)
    sys.path.insert(0, str(driver_directory))
    inputs = load("root_kingkong_inputs", driver_directory/"inputs.py")
    inputs.clean_source(inputs.ROOT, draft["driver_source_commit"])
    inputs.clean_source(draft["source_root"], draft["client_source_commit"])
    for name, expected in draft["driver_files"].items():
        if sha(name) != expected:
            raise ValueError("Driver source changed")
    if set(draft["artifacts"]) != ARTIFACT_NAMES:
        raise ValueError("Exactly four declared static artifacts required")
    artifact_bytes = {name: (draft_path.parent/name).read_bytes() for name in ARTIFACT_NAMES}
    for name, expected in draft["artifacts"].items():
        if hashlib.sha256(artifact_bytes[name]).hexdigest() != expected:
            raise ValueError("Draft artifact changed")
    inputs.source_pins(draft["source_root"], draft["policy"], draft["python_invocation"])
    if str(Path(draft["python_invocation"]).resolve(strict=True)) != draft["python_resolved"]:
        raise ValueError("Python invocation alias differs from selected draft")
    runtime_path = draft_path.parent/"runtime-manifest.json"
    loading_path = draft_path.parent/"loading-manifest.json"
    runtime = json.loads(artifact_bytes["runtime-manifest.json"])
    loading = json.loads(artifact_bytes["loading-manifest.json"])
    inputs.contract.verify_manifest(runtime)
    inputs.contract.verify_manifest(loading)
    if inputs.loading_aliases(draft_path.parent/"static-macho.json") != json.loads(artifact_bytes["static-macho.json"]):
        raise ValueError("Static loader artifact changed between read and validation")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    record = {"status": "failed", "diagnostic_id": args.diagnostic_id,
              "source_commit": draft["client_source_commit"],
              "qualifier_source_commit": qualifier_commit,
              "qualifier_sha256": qualifier_sha, "draft_freeze_sha256": draft_sha,
              "runtime_manifest_sha256": draft["artifacts"]["runtime-manifest.json"],
              "loading_manifest_sha256": draft["artifacts"]["loading-manifest.json"],
              "policy_sha256": inputs.contract.POLICY_SHA,
              "policy_process_sha256": inputs.contract.PROCESS_SHA,
              "policy_worker_sha256": inputs.contract.WORKER_SHA,
              "policy_python_sha256": inputs.contract.PYTHON_SHA,
              "actual_native_game_frames": 0, "actual_native_resets": 0,
              "model_requests": 0, "authentication_imported": False,
              "reservations_created": 0, "runtime_imported": False,
              "execution_authorized": False, "workers_created": 0,
              "worker_constructors_attempted": 0,
              "loading_coverage_scope": "Selected explicit files, four package/asset/stdlib trees, declared directory aliases, selected-arm64 static non-system load commands and actual external load paths.",
              "limits": ["No simulator import/reset/step or live complete load observation.",
                         "System/dyld images, computed dlopen and unobserved dynamic imports excluded.",
                         "Policy isolation is normal Seatbelt workers only, not general unknown-lineage closure.",
                         "Parsed artifact bytes are hash-bound with before/after checks, not an atomic host filesystem snapshot.",
                         "No seed reservation, execution authority, learner, final panel or performance claim."]}
    try:
        source = Path(draft["source_root"])
        process_module = load("root_kingkong_policy_process", source/"research/jaxatari/policy_process.py")
        observation = {"objects": [], "episode_step": 0}
        record["worker_constructors_attempted"] += 1
        with process_module.PolicyProcess(Path(draft["policy"]).read_text(), python=draft["python_invocation"]) as worker:
            record["workers_created"] += 1
            worker.reset()
            action = worker.act(observation)
            if type(action) is not int or not 0 <= action < 18:
                raise ValueError("Invalid original-policy zero-frame action")
            record["original_policy_empty_observation_action"] = action
        private = output/"private-probe.txt"
        private.write_text("local qualification sentinel\n")
        denied_write = output/"forbidden-write.txt"
        # Each expected PermissionError is independent. A refused connection to a
        # live/absent server is not equivalent to sandbox network denial.
        probe = ("class Policy:\n"
                 "    def reset(self): pass\n"
                 "    def act(self, observation):\n"
                 "        import pathlib, socket, subprocess\n"
                 "        result = 0\n"
                 "        try: pathlib.Path("+repr(str(private))+").read_bytes()\n"
                 "        except PermissionError: result += 1\n"
                 "        try: pathlib.Path("+repr(str(denied_write))+").write_text('denied')\n"
                 "        except PermissionError: result += 2\n"
                 "        try:\n"
                 "            with socket.socket() as connection:\n"
                 "                connection.settimeout(1)\n"
                 "                connection.connect(('127.0.0.1', 9))\n"
                 "        except PermissionError: result += 4\n"
                 "        try: subprocess.run(['/usr/bin/true'], check=True, timeout=1)\n"
                 "        except PermissionError: result += 8\n"
                 "        return result\n")
        record["worker_constructors_attempted"] += 1
        with process_module.PolicyProcess(probe, python=draft["python_invocation"]) as worker:
            record["workers_created"] += 1
            worker.reset()
            result = worker.act(observation)
            if result != 15 or denied_write.exists():
                raise ValueError("One or more actual Seatbelt isolation probes failed")
            record["isolation_denials"] = {"private_read": True, "write": True, "network_connect": True, "child_process": True}
        inputs.contract.verify_manifest(runtime)
        inputs.contract.verify_manifest(loading)
        inputs.loading_aliases(draft_path.parent/"static-macho.json")
        inputs.clean_source(inputs.ROOT, draft["driver_source_commit"])
        inputs.clean_source(source, draft["client_source_commit"])
        inputs.source_pins(source, draft["policy"], draft["python_invocation"])
        if str(Path(draft["python_invocation"]).resolve(strict=True)) != draft["python_resolved"]:
            raise ValueError("Python invocation alias changed during qualification")
        for name, expected in draft["artifacts"].items():
            if sha(draft_path.parent/name) != expected:
                raise ValueError("Draft artifact changed during qualification")
        if any(sha(name) != expected for name, expected in expected_driver_files.items()):
            raise ValueError("Driver closure changed during qualification")
        if sha(draft_path) != record["draft_freeze_sha256"]:
            raise ValueError("Draft changed during qualification")
        clean_source(coordinator, qualifier_commit)
        if sha(own) != qualifier_sha:
            raise ValueError("Qualifier changed during qualification")
        record.update(status="qualified", verified_before_execution=True,
                      policy_isolation_verified=True, loading_coverage_verified=True,
                      post_identity_verified=True)
    except BaseException as error:
        record["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        primary = sys.exc_info()[1]
        try:
            save(output/"RUNTIME_QUALIFICATION.json", record)
        except BaseException as error:
            if primary is None:
                raise
            primary.add_note("Qualification reporting: "+type(error).__name__)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draft", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--diagnostic-id", required=True)
    result = qualify(parser.parse_args())
    print(json.dumps({key: result[key] for key in ("status", "workers_created", "actual_native_game_frames")}))
