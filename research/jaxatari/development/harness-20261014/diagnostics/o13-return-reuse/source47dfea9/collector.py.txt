#!/usr/bin/env python3
"""Disabled-by-default O13 case collector; actual Runtime/worker imports are lazy.

External Root orchestration must reserve, qualify loading/isolation/outer timeout,
claim the fixed series and call each case once. This file allocates nothing.
"""
import argparse
import ast
import contextlib
import gzip
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
from observer import ReturnObserver

CONTRACT_ID = "seaquest-return-skill-v1"
ORIGINAL_SHA = "e21f2876d0816d0fdf571271b268fa19289125ce46222772b016a8310f40baa3"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_json(path):
    raw = Path(path).read_bytes()
    return json.loads(raw), raw


def policy_identity():
    """Byte-exact ablation, no compilation or policy execution/AST fingerprint."""
    original, bypass = [(HERE / (name + "_policy.py")).read_bytes() for name in ("original", "bypass")]
    if digest(original) != ORIGINAL_SHA:
        raise ValueError("Original learner policy bytes differ")
    text = original.decode()
    method = next(n for n in ast.walk(ast.parse(text)) if isinstance(n, ast.FunctionDef) and n.name == "return_position")
    lines = text.splitlines(keepends=True)
    start, end = sum(map(len, lines[:method.body[0].lineno - 1])), sum(map(len, lines[:method.end_lineno]))
    expected = (text[:start] + "        return x\n" + text[end:]).encode()
    if bypass != expected:
        raise ValueError("Bypass must change only the return_position body")
    return {"original": digest(original), "bypass": digest(bypass)}


def verify(binding, reservation, freeze, freeze_raw):
    """Read-only pre-import gate; external Root attestations are not OS proofs."""
    declared, _ = read_json(HERE / "contract.json")
    for key in ("schema", "game", "base_commit", "family_base", "cases", "controls", "start_scope",
                "null_or_negative_or_inactive_allowed", "retry_replacement_seed_horizon_extension", "guards_or_finals"):
        if json.dumps(binding.get(key), sort_keys=True, allow_nan=False) != json.dumps(declared[key], sort_keys=True, allow_nan=False):
            raise ValueError("Changed declared contract: " + key)
    if binding.get("status") != "frozen" or binding.get("execution_authorized") is not True:
        raise ValueError("No separate Root execution approval")
    if binding.get("policy_sha256") != policy_identity():
        raise ValueError("Actual policy identity differs")
    deadline = binding.get("series_deadline_unix")
    started = binding.get("series_started_unix")
    if any(type(t) not in (int, float) or not math.isfinite(t) for t in (started, deadline)) or deadline != started + 600:
        raise ValueError("Original fixed600-second series deadline required")
    if started > time.time() or time.time() >= deadline:
        raise TimeoutError("Series deadline already expired before import")
    if not isinstance(binding.get("output_root"), str) or not Path(binding["output_root"]).is_absolute():
        raise ValueError("Explicit retained absolute output root required")
    commit_root = binding.get("root_case_commit_root")
    if not isinstance(commit_root, str) or not Path(commit_root).is_absolute() or Path(commit_root).resolve().is_relative_to(Path(binding["output_root"]).resolve()):
        raise ValueError("Separate pinned Root case-commit directory outside leaf output required")
    expected_reservation = {"contract_id": CONTRACT_ID, "game": "seaquest",
                            "seeds": [100001796, 100001797], "modes": ["original", "bypass"],
                            "maximum_total_native_frames": 65536, "development_reuse_declared": True}
    if any(reservation.get(k) != v for k, v in expected_reservation.items()):
        raise ValueError("Prior fixed reuse reservation differs")
    if reservation.get("reserved_before_execution") is not True or not reservation.get("canonical_ledger_revision") or not reservation.get("authoritative_registry_record"):
        raise ValueError("Separate actual Root reservation/ledger/registry evidence required")
    source = binding["source"]
    if digest(freeze_raw) != source["runtime_manifest_sha256"]:
        raise ValueError("Freeze bytes differ")
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    if source["execution_commit"] != commit or freeze.get("source_commit") != commit or Path(freeze.get("source_root", "")).resolve() != ROOT:
        raise ValueError("Actual source identity differs")
    if subprocess.check_output(["git", "-C", str(ROOT), "status", "--porcelain"], text=True).strip():
        raise ValueError("Frozen source checkout is not clean")
    for key in ("runtime_package_asset_closure_complete", "policy_isolation_verified", "outer_hardkill_supervisor_qualified"):
        if freeze.get(key) is not True:
            raise ValueError("Missing separate Root qualification: " + key)
    if not freeze.get("outer_hardkill_supervisor_record_sha256") or freeze.get("status") != "root-qualified-before-execution":
        raise ValueError("Missing source-bound Root supervisor evidence")
    files = freeze.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("Actual frozen file closure missing")
    for name, expected in files.items():
        if not Path(name).is_absolute() or digest(Path(name).read_bytes()) != expected:
            raise ValueError("Frozen file differs: " + name)
    native = Path(freeze["native_game_path"]).resolve(strict=True)
    required = {HERE / n for n in ("collector.py", "observer.py", "contract.json", "original_policy.py", "bypass_policy.py")}
    required.update(ROOT / "research/jaxatari" / n for n in ("policy_process.py", "policy_worker.py"))
    required.update(ROOT / "research/jaxatari/scaffolds/common" / n for n in ("runtime.py", "projection.py"))
    required.update((Path(sys.executable).resolve(), native))
    if not required.issubset({Path(p).resolve() for p in files}):
        raise ValueError("Critical actual source/Python/worker/native file missing")
    return {"source_commit": commit, "runtime_manifest_sha256": digest(freeze_raw),
            "native_game_path": str(native), "scope": "Listed actual bytes verified; full loading/isolation/outer stop remain separately source-bound Root qualification"}


def write_json(path, value):
    with Path(path).open("x") as stream:
        json.dump(value, stream, allow_nan=False, indent=2)
        stream.write("\n"); stream.flush(); os.fsync(stream.fileno())


def error_record(error):
    return {"type": type(error).__name__, "message": str(error)}


@contextlib.contextmanager
def evidence_streams(directory, result):
    """Save the body exception before any implicit stream finalization."""
    streams = []
    body_error = None
    close_error = None
    try:
        progress = (directory / "progress.jsonl").open("x")
        streams.append(("progress_close", progress))
        trace = gzip.open(directory / "public_trace.jsonl.gz", "wt")
        streams.append(("trace_close", trace))
        yield progress, trace
    except BaseException as error:
        body_error = error
        raise
    finally:
        for phase, stream in reversed(streams):
            try:
                stream.close()
            except BaseException as error:
                result["extra_errors"].append({"phase": phase, **error_record(error)})
                if close_error is None:
                    close_error = error
                    result["stream_close_primary_phase"] = phase
        if body_error is None and close_error is not None:
            raise close_error
        result.pop("stream_close_primary_phase", None)


def verify_predecessor(binding, verification, previous_index, output_root):
    """Leaf checks a separate Root commit; this does not itself prove authority.

    Root must actually capture child exit0, known closure, write ACK, immutable
    result bytes and postfreeze before creating its own consumed-case receipt.
    No receipt, unknown or failed commit means no subsequent Runtime import.
    """
    case = binding["cases"][previous_index]
    directory = Path(output_root) / ("case-" + str(previous_index) + "-" + case["mode"])
    result, result_raw = read_json(directory / "result.json")
    root_path = binding.get("root_case_commit_root")
    if not isinstance(root_path, str):
        raise ValueError("No separate Root case completion authority")
    receipt, _ = read_json(Path(root_path) / ("case-" + str(previous_index) + "-ROOT_COMMIT.json"))
    identity = {"contract_id": CONTRACT_ID, **case}
    if any(result.get(k) != v or receipt.get(k) != v for k, v in identity.items()):
        raise ValueError("Root/leaf predecessor identity differs")
    if (result.get("primary_error") is not None or result.get("extra_errors") or not result.get("return_eligible")
            or result.get("worker_closure") != "selected_worker_close_wait_returned"
            or result.get("technical_status") != "awaiting_root_commit"):
        raise ValueError("Previous case has failure, prefix or unknown cleanup")
    expected = {"schema": "seaquest-return-case-root-commit-v1", "status": "committed",
                "result_sha256": digest(result_raw), "child_exit_code": 0,
                "known_worker_closure": True, "leaf_result_write_acknowledged": True,
                "source_runtime_postcheck_passed": True,
                "source_commit": verification.get("source_commit"),
                "runtime_manifest_sha256": verification.get("runtime_manifest_sha256")}
    if any(type(receipt.get(k)) is not type(v) or receipt.get(k) != v for k, v in expected.items()):
        raise ValueError("Separate Root successful-exit/closure/result/postfreeze commit missing")
    for key in ("root_authority_sha256", "leaf_write_ack_sha256", "postfreeze_receipt_sha256"):
        value = receipt.get(key)
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError("Source-bound Root evidence missing: " + key)


def summarize_cases(results):
    """Fixed paired estimand; missing/error prefixes never silently fill pairs."""
    declared, _ = read_json(HERE / "contract.json")
    indexed = {}
    for result in results:
        index = result["index"]
        if type(index) is not int or not 0 <= index < 4 or index in indexed:
            raise ValueError("Duplicate/unknown case identity")
        case = declared["cases"][index]
        if any(result.get(k) != case[k] for k in ("pair", "mode", "seed")):
            raise ValueError("Case identity differs from fixed design")
        indexed[index] = result
    pairs = []
    for pair in range(2):
        cases = [indexed.get(pair * 2 + offset) for offset in range(2)]
        eligible = all(r is not None and r.get("return_eligible") is True and r.get("gameplay_status") == "completed"
                       and type(r.get("bounded_return")) in (int, float) and math.isfinite(r["bounded_return"]) for r in cases)
        returns = {r["mode"]: r["bounded_return"] for r in cases} if eligible else None
        pairs.append({"pair": pair, "complete": eligible, "returns": returns,
                      "original_minus_bypass": returns["original"] - returns["bypass"] if eligible else None})
    return {"pairs": pairs, "complete_pair_n": sum(p["complete"] for p in pairs), "expected_pairs": 2,
            "mean_paired_delta": sum(p["original_minus_bypass"] for p in pairs) / 2 if all(p["complete"] for p in pairs) else None,
            "available_case_n": len(indexed), "expected_cases": 4,
            "confirmed_native_frames": sum(r["confirmed_native_frames"] for r in indexed.values()),
            "known_pending_upper_bound": sum(r["uncertain_native_frames_upper_bound"] for r in indexed.values()),
            "missing_case_ids": [i for i in range(4) if i not in indexed], "charged_native_frames": None}


def collect_case(binding, verification, index, output_root, *, runtime_factory, worker_factory,
                 clock=time, result_writer=write_json):
    """The two explicit factories permit pure canned metadata fault checks only.

    The production CLI below always verifies and supplies the selected real
    Runtime/PolicyProcess; no alternate production backend is selectable.
    """
    case = binding["cases"][index]
    if case["index"] != index or not 0 <= index < 4:
        raise ValueError("Different fixed case")
    controls = binding["controls"]
    remaining = binding["series_deadline_unix"] - clock.time()
    if remaining <= 0:
        raise TimeoutError("Series expired before case claim/import")
    # Never infer successor authority from a positive flag written by this leaf.
    for previous_index in range(index):
        verify_predecessor(binding, verification, previous_index, output_root)
    directory = Path(output_root) / ("case-" + str(index) + "-" + case["mode"])
    directory.mkdir(parents=True, exist_ok=False)
    claim = {"contract_id": CONTRACT_ID, **case, "started_unix": clock.time(),
             "series_deadline_unix": binding["series_deadline_unix"], "verification": verification,
             "case_max_native_frames": 16384, "automatic_retry": False}
    write_json(directory / "CLAIM.json", claim)
    result = {**claim, "gameplay_status": "not_started", "technical_status": "failed",
              "reporting_status": "pending", "worker_closure": "not_started",
              "confirmed_native_frames": 0, "decisions": 0, "observed_prefix_return": 0.0,
              "episode_end": None, "bounded_return": None, "return_eligible": False,
              "pending_effect": None, "uncertain_native_frames_upper_bound": 0,
              "primary_error": None, "extra_errors": [],
              "charged_native_frames": None,
              "cost_scope": "Confirmed direct Runtime prefix plus uncertain pending repeat; Root reservation/charge is a separate external authority, not inferred as zero"}
    deadline = clock.monotonic() + min(120, remaining)
    worker = None
    observer = ReturnObserver()
    primary = None
    phase = "runtime_initialization"
    try:
        runtime = runtime_factory(verification)
        phase = "worker_initialization"
        result["worker_closure"] = "unknown_initialization"
        worker = worker_factory(case["mode"])
        worker.reset()
        phase = "runtime_reset"
        observation = runtime.reset(case["seed"])
        result["gameplay_status"] = "prefix"
        phase = "reporting"
        with evidence_streams(directory, result) as (progress, trace):
            def record(row):
                progress.write(json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n")
                progress.flush(); os.fsync(progress.fileno())
            trace.write(json.dumps({"initial_observation": observation}) + "\n"); trace.flush()
            for decision in range(4096):
                phase = "operational_deadline"
                if clock.monotonic() >= deadline or clock.time() >= binding["series_deadline_unix"]:
                    raise TimeoutError("Original operational deadline before action")
                phase = "public_observer"
                activation = observer.before(observation, decision)
                phase = "policy"
                action = worker.act(observation)
                phase = "operational_deadline"
                if clock.monotonic() >= deadline or clock.time() >= binding["series_deadline_unix"]:
                    raise TimeoutError("Original deadline before simulator step")
                if result["confirmed_native_frames"] + 4 > 16384:
                    raise ValueError("Next full repeat exceeds fixed frame horizon")
                admission = {"phase": "before_step", "decision": decision, "action": action,
                             "confirmed_frames_before": result["confirmed_native_frames"], "maximum_additional_native_frames": 4}
                phase = "reporting"
                record(admission)
                result["pending_effect"] = admission
                phase = "runtime_step"
                transition = runtime.step(action)
                frames = transition["native_frames"]
                if type(frames) is not int or not 0 < frames <= 4:
                    raise ValueError("Native repeat accounting differs")
                result["confirmed_native_frames"] += frames
                result["decisions"] += 1
                result["pending_effect"] = None
                reward = transition["reward"]
                if type(reward) not in (int, float) or not math.isfinite(reward):
                    raise ValueError("Nonfinite/invalid public reward after confirmed native effect")
                result["observed_prefix_return"] += reward
                end = transition["termination_reason"]
                if transition["terminated"] or transition["truncated"]:
                    if end == "game_over" and transition["terminated"]:
                        result.update(gameplay_status="completed", episode_end=end)
                    elif end == "decision_guard" and result["confirmed_native_frames"] == 16384 and result["decisions"] == 4096:
                        result.update(gameplay_status="completed", episode_end=end)
                    else:
                        raise ValueError("Short/inconsistent prefix cannot complete the declared endpoint")
                    result.update(bounded_return=result["observed_prefix_return"], return_eligible=True)
                phase = "operational_deadline"
                if clock.monotonic() >= deadline or clock.time() >= binding["series_deadline_unix"]:
                    result.update(bounded_return=None, return_eligible=False)
                    raise TimeoutError("Original deadline after simulator return; confirmed gameplay retained")
                phase = "public_observer"
                observer.after(observation, transition["observation"], decision)
                phase = "reporting"
                trace.write(json.dumps({"observation_before": observation, "action": action,
                                        "observation_after": transition["observation"],
                                        "transition": {k: v for k, v in transition.items() if k != "observation"},
                                        "reconstructed_return_activation": activation}, allow_nan=False) + "\n")
                trace.flush()
                record({"phase": "after_step", "decision": decision,
                        "confirmed_native_frames": result["confirmed_native_frames"], "episode_end": end,
                        "observed_prefix_return": result["observed_prefix_return"]})
                observation = transition["observation"]
                if result["gameplay_status"] == "completed":
                    result["technical_status"] = "awaiting_root_commit"
                    break
            else:
                raise ValueError("No natural or complete fixed-horizon endpoint")
    except BaseException as error:
        primary = error
        result["primary_error"] = {"phase": result.pop("stream_close_primary_phase", phase), **error_record(error)}
    finally:
        result["uncertain_native_frames_upper_bound"] = 4 if result["pending_effect"] else 0
        try:
            result["observer"] = observer.finish(result["episode_end"] or "technical_interruption")
        except BaseException as error:
            result["extra_errors"].append({"phase": "observer_finish", **error_record(error)})
            if primary is None:
                primary = error
                result["primary_error"] = {"phase": "observer_finish", **error_record(error)}
        if worker is not None:
            try:
                worker.close()
                result["worker_closure"] = "selected_worker_close_wait_returned"
            except BaseException as error:
                result["worker_closure"] = "unknown"
                result["extra_errors"].append({"phase": "worker_close", **error_record(error)})
                if primary is None:
                    primary = error
                    result["primary_error"] = {"phase": "worker_close", **error_record(error)}
        reporting_phases = {"reporting", "public_observer", "observer_finish", "trace_close", "progress_close", "result_write"}
        reporting_failed = any(e["phase"] in reporting_phases for e in result["extra_errors"]) or (result["primary_error"] is not None and result["primary_error"]["phase"] in reporting_phases)
        result["cleanup_status"] = "failed" if any(e["phase"] in {"trace_close", "progress_close", "worker_close"} for e in result["extra_errors"]) else "complete"
        result["technical_status"] = "failed" if primary is not None else "awaiting_root_commit"
        result["reporting_status"] = "failed" if reporting_failed else "pending_write_ack"
        result["next_case_allowed"] = False  # Root authority is never committed by this writer.
        try:
            result_writer(directory / "result.json", result)
            result["leaf_result_write_acknowledged"] = True  # RAM/stdout only after writer.close/fsync returned.
            result["result_sha256"] = digest((directory / "result.json").read_bytes())
            if not reporting_failed:
                result["reporting_status"] = "complete"
        except BaseException as error:
            result.update(technical_status="failed", reporting_status="failed", next_case_allowed=False,
                          leaf_result_write_acknowledged=False)
            result["extra_errors"].append({"phase": "result_write", **error_record(error)})
            if primary is None:
                primary = error
                result["primary_error"] = {"phase": "result_write", **error_record(error)}
            # Independent outer stderr capture may survive a broken filesystem.
            try:
                print(json.dumps({"terminal_reporting_failure": result}, allow_nan=False), file=sys.stderr, flush=True)
            except BaseException as fallback_error:
                result["extra_errors"].append({"phase": "terminal_fallback", "type": type(fallback_error).__name__})
        if primary is not None:
            for extra in result["extra_errors"]:
                primary.add_note("Additional " + extra["phase"] + ": " + extra["type"])
    if primary is not None:
        raise primary
    return result


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def actual_factories():
    def runtime_factory(verification):
        common = ROOT / "research/jaxatari/scaffolds/common"
        sys.path.insert(0, str(common))
        module = load_module("o13_frozen_runtime", common / "runtime.py")
        runtime = module.Runtime("seaquest", training=False, max_decisions=4096)
        if Path(sys.modules["projection"].__file__).resolve() != common / "projection.py" or Path(sys.modules["jaxatari.games.jax_seaquest"].__file__).resolve() != Path(verification["native_game_path"]):
            raise ValueError("Actual projection/native import route differs")
        return runtime

    def worker_factory(mode):
        module = load_module("o13_frozen_policy_process", ROOT / "research/jaxatari/policy_process.py")
        return module.PolicyProcess((HERE / (mode + "_policy.py")).read_text(), python=Path(sys.executable).resolve(), timeout=2.0)
    return runtime_factory, worker_factory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("binding", "reservation", "runtime-freeze", "output-root"):
        parser.add_argument("--" + arg, type=Path)
    parser.add_argument("--verify-frozen", action="store_true")
    parser.add_argument("--execute-case", type=int, choices=range(4))
    args = parser.parse_args()
    if not args.verify_frozen and args.execute_case is None:
        print(json.dumps({"status": "disabled-source-preparation", "native_frames": 0, "reservation": False}))
        return
    if not all((args.binding, args.reservation, args.runtime_freeze)):
        parser.error("Separate frozen binding/reservation/runtime required")
    binding, binding_raw = read_json(args.binding)
    reservation, reservation_raw = read_json(args.reservation)
    freeze, freeze_raw = read_json(args.runtime_freeze)
    verification = verify(binding, reservation, freeze, freeze_raw)
    if args.execute_case is None:
        print(json.dumps({"status": "verified-before-import", **verification}))
        return
    if args.output_root is None or args.output_root.resolve() != Path(binding["output_root"]).resolve():
        parser.error("Actual output must equal frozen output root")
    # Stop a changed input after verification; no JSON parse/hash buffer split.
    for path, raw in ((args.binding, binding_raw), (args.reservation, reservation_raw), (args.runtime_freeze, freeze_raw)):
        if path.read_bytes() != raw:
            raise ValueError("Reviewed input bytes changed before case")
    runtime_factory, worker_factory = actual_factories()
    result = collect_case(binding, verification, args.execute_case, args.output_root,
                          runtime_factory=runtime_factory, worker_factory=worker_factory)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
