"""Disabled one-shot O13 Root loop, selected four cases only.

Preparation never grants actual authority. The trusted Root separately reserves,
freezes, claims the Registry and supplies exact final binding/authority bytes.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SOURCE = "47dfea900c668865ccde4c707f4f4a5cf0b669a6"
ADAPTER_SHA = "002db924be3ba5226669684d1906fda96ec572ae494fa85cf56d1e8754c5a895"
FILES = ("controller.py", "cost_receipt.py", "CONTROLLER_CONTRACT.md")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(["/usr/bin/git", "-C", str(ROOT), *args], text=True).strip()


def read(path):
    path = Path(path)
    if not path.is_absolute():
        raise ValueError("Explicit absolute Root metadata path required")
    with path.open("rb") as stream:
        raw = stream.read(32 * 1024 * 1024 + 1)
    if len(raw) > 32 * 1024 * 1024:
        raise ValueError("Root metadata exceeds declared bound")
    return json.loads(raw), raw


def exact_module(name, path, expected):
    raw = Path(path).read_bytes()
    if sha(raw) != expected:
        raise ValueError("Selected component bytes differ before import")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def identity():
    if git("status", "--porcelain"):
        raise ValueError("Clean committed Root source required")
    return {"source_commit": git("rev-parse", "HEAD"),
            "files": {str(HERE / name): sha((HERE / name).read_bytes()) for name in FILES}}


def metadata(binding_path, reservation_path, freeze_path, authority_path, authority_sha256):
    documents = {name: (*read(path), Path(path)) for name, path in
                 (("binding", binding_path), ("reservation", reservation_path), ("runtime_freeze", freeze_path), ("authority", authority_path))}
    binding, reservation, freeze, authority = [documents[name][0] for name in ("binding", "reservation", "runtime_freeze", "authority")]
    if sha(documents["authority"][1]) != authority_sha256 or authority.get("schema") != "o13-root-series-authority-v1" or authority.get("execution_authorized") is not True:
        raise ValueError("Exact separately approved Root authority required")
    own = identity()
    if authority.get("root_controller") != own:
        raise ValueError("Root controller source closure differs")
    for name in ("binding", "reservation", "runtime_freeze"):
        if authority[name] != {"path": str(documents[name][2]), "sha256": sha(documents[name][1])}:
            raise ValueError("Source-bound Root input differs")
    if (authority.get("source_commit") != SOURCE or freeze.get("source_commit") != SOURCE
            or authority.get("case_indices") != [0, 1, 2, 3] or authority.get("maximum_total_native_frames") != 65536):
        raise ValueError("Only fixed Collector47d four-case65536 series")
    for name, expected in own["files"].items():
        if freeze["files"].get(name) != expected:
            raise ValueError("Root controller source missing from frozen files")
    for name in ("series_started_unix", "series_deadline_unix", "output_root", "root_case_commit_root"):
        if authority.get(name) != binding.get(name):
            raise ValueError("Root authority changed original deadline/output")
    started, deadline = binding["series_started_unix"], binding["series_deadline_unix"]
    if any(type(value) not in (int, float) or not math.isfinite(value) for value in (started, deadline)) or deadline != started + 600:
        raise ValueError("Original600s absolute series deadline required")
    records, claim = [Path(authority[name]) for name in ("root_series_record_root", "root_series_claim_path")]
    output = Path(binding["output_root"]).resolve()
    if any(not path.is_absolute() or path.resolve().is_relative_to(output) for path in (records, claim)) or not records.is_dir() or not claim.parent.is_dir():
        raise ValueError("Separate existing retained Root record/claim parents required")
    adapter = exact_module("o13_selected_adapter", HERE / "outer_adapter.py", ADAPTER_SHA)
    if authority.get("adapter") != adapter.adapter_identity():
        raise ValueError("Exact adapter source closure differs")
    cost = exact_module("o13_selected_cost", HERE / "cost_receipt.py", own["files"][str(HERE / "cost_receipt.py")])
    return {"documents": documents, "binding": binding, "reservation": reservation, "freeze": freeze,
            "authority": authority, "authority_sha256": authority_sha256, "adapter": adapter,
            "cost": cost, "records": records, "claim": claim, "identity": own}


def still_bound(context):
    for value, raw, path in context["documents"].values():
        if path.read_bytes() != raw:
            raise ValueError("Bound Root input changed during live one-shot loop")
    if context["identity"] != identity() or context["authority"]["adapter"] != context["adapter"].adapter_identity():
        raise ValueError("Root/adapter code changed during live one-shot loop")


def candidate_after_exit(context, admitted, index, stdout_path):
    """Called only after the actual owned adapter process returned exit0."""
    adapter = context["adapter"]
    response, _ = adapter.read_json(stdout_path, limit=adapter.SMALL_JSON_LIMIT)
    expected_path = Path(context["authority"]["outer_record_root"]) / ("case-" + str(index) + "-COMMIT_CANDIDATE.json")
    if response.get("case") != index or response.get("real_root_commit_created") is not False or response.get("candidate_path") != str(expected_path):
        raise ValueError("Adapter stdout is not the fixed candidate reference")
    candidate, candidate_raw = adapter.read_json(expected_path, limit=adapter.SMALL_JSON_LIMIT)
    if sha(candidate_raw) != response.get("candidate_sha256") or candidate.get("index") != index or candidate.get("status") != "awaiting-external-root-exit-ack" or candidate.get("real_root_commit_created") is not False:
        raise ValueError("Actual candidate bytes/status differ")
    case = context["binding"]["cases"][index]
    outer_dir = Path(context["authority"]["outer_record_root"]) / ("outer-case-" + str(index))
    outer, outer_raw = adapter.read_json(outer_dir / "outer-result.json", limit=adapter.SMALL_JSON_LIMIT)
    if candidate["raw_outer"] != {"path": str(outer_dir / "outer-result.json"), "sha256": sha(outer_raw)}:
        raise ValueError("Candidate actual outer bytes differ")
    result_path = Path(context["binding"]["output_root"]) / ("case-" + str(index) + "-" + case["mode"]) / "result.json"
    result, result_raw = adapter.read_json(result_path, limit=adapter.SMALL_JSON_LIMIT)
    ack, ack_raw = adapter.read_json(outer_dir / "stdout.txt", limit=adapter.SMALL_JSON_LIMIT)
    post_path = Path(context["authority"]["outer_record_root"]) / ("case-" + str(index) + "-POSTFREEZE.json")
    post, post_raw = adapter.read_json(post_path, limit=adapter.SMALL_JSON_LIMIT)
    if post.get("status") != "passed":
        raise ValueError("Actual source/loading postgate receipt failed")
    expected = adapter.completion_record(admitted, index, outer, ack, result, result_raw, ack_raw, sha(post_raw))
    if candidate.get("proposed_root_commit") != expected:
        raise ValueError("Candidate differs from independently reread positive conditions")
    return expected


def raw_paths(context, index):
    case = context["binding"]["cases"][index]
    outer = Path(context["authority"]["outer_record_root"]) / ("outer-case-" + str(index))
    leaf = Path(context["binding"]["output_root"]) / ("case-" + str(index) + "-" + case["mode"])
    return {"outer": outer / "outer-result.json", "stdout_ack": outer / "stdout.txt",
            "progress": leaf / "progress.jsonl", "result": leaf / "result.json"}


def run(context, *, popen=subprocess.Popen, writer=None):
    """A single live Root loop; there is no resume/retry/individual-case mode."""
    adapter = context["adapter"]
    writer = adapter.write_exclusive if writer is None else writer
    still_bound(context)
    # The separate Root has already allocated/consumed the declared development
    # reuse. This terminal O_EXCL series claim is never replaced or inferred from
    # existing positive per-case receipts. Its write must return before any child.
    writer(context["claim"], {"schema": "o13-one-shot-series-claim-v1", "status": "claimed-once",
           "authority_sha256": context["authority_sha256"], "root_controller": context["identity"],
           "case_indices": [0, 1, 2, 3], "output_root": context["binding"]["output_root"]})
    primary, extra_errors, children = None, [], []
    attempts, exits = [False] * 4, [None] * 4
    cost_attempted, cost_rows = [False] * 4, [None] * 4
    started = time.monotonic()

    def emit_cost(index):
        cost_attempted[index] = True
        receipt = context["cost"].build(index, attempted=attempts[index], adapter_exit_code=exits[index],
            raw_paths=raw_paths(context, index), authority_sha256=context["authority_sha256"])
        cost_path = context["records"] / ("case-" + str(index) + "-COST.json")
        cost_sha = writer(cost_path, receipt)
        stored, stored_raw = adapter.read_json(cost_path, limit=adapter.SMALL_JSON_LIMIT)
        if stored != receipt or sha(stored_raw) != cost_sha:
            raise OSError("Actual cost receipt writer readback differs")
        cost_rows[index] = context["cost"].view_row(receipt, cost_path, cost_sha)
        return receipt

    try:
        paths = {name: row[2] for name, row in context["documents"].items()}
        admitted = adapter.admit(paths["binding"], paths["reservation"], paths["runtime_freeze"], paths["authority"], context["authority_sha256"])
        for index in range(4):
            still_bound(context)
            if time.time() + 120 > context["binding"]["series_deadline_unix"]:
                raise TimeoutError("No full next qualified case fits original series deadline")
            command = [context["authority"]["executable_invocation"], "-I", "-B", str(HERE / "outer_adapter.py"), "--execute-case", str(index)]
            for name in ("binding", "reservation", "runtime_freeze", "authority"):
                command += ["--" + name.replace("_", "-"), str(paths[name])]
            command += ["--authority-sha256", context["authority_sha256"]]
            stdout_path = context["records"] / ("adapter-case-" + str(index) + ".stdout.txt")
            stderr_path = context["records"] / ("adapter-case-" + str(index) + ".stderr.txt")
            with stdout_path.open("xb") as output, stderr_path.open("xb") as error:
                # No additional deadline kill interrupts the proven in-progress
                # native supervisor. A completed effect may be documented after
                # wall deadline, but no successor can start then.
                attempts[index] = True  # Even ambiguous Popen failure consumes conservatively.
                child = popen(command, stdin=subprocess.DEVNULL, stdout=output, stderr=error, close_fds=True)
                children.append((index, child))
                exits[index] = child.wait()
                if type(exits[index]) is not int or exits[index] != 0:
                    raise RuntimeError("Actual adapter process did not exit0")
            # Cost/reporting acknowledgement is also a boundary before any
            # successor. A failed write is never retried automatically below.
            receipt = emit_cost(index)
            if receipt["status"] != "started-verified-prefix" or receipt["accounting"]["uncertain_native_frames_upper_bound"] != 0:
                raise ValueError("A positive successor requires reconciled completed-prefix cost evidence")
            still_bound(context)
            candidate = candidate_after_exit(context, admitted, index, stdout_path)
            commit_path = Path(context["binding"]["root_case_commit_root"]) / ("case-" + str(index) + "-ROOT_COMMIT.json")
            # An after-write/close/readback failure raises here and prevents the
            # in-memory successor even if positive bytes already exist.
            committed_sha = writer(commit_path, candidate)
            stored, stored_raw = adapter.read_json(commit_path, limit=adapter.SMALL_JSON_LIMIT)
            if stored != candidate or sha(stored_raw) != committed_sha:
                raise OSError("Actual Rootwriter readback differs")
    except BaseException as error:
        primary = error
    finally:
        # Preserve the original exception. If interrupted, let the already
        # running qualified path finish rather than inventing a new outer kill.
        for index, child in children:
            if exits[index] is None:
                try:
                    exits[index] = child.wait()
                except BaseException as error:
                    extra_errors.append({"phase": "owned_adapter_wait", "index": index, "type": type(error).__name__})
                    if primary is None: primary = error
        for index in range(4):
            if cost_attempted[index]:
                continue
            try:
                emit_cost(index)
            except BaseException as error:
                extra_errors.append({"phase": "cost_receipt", "index": index, "type": type(error).__name__})
                if primary is None: primary = error
        terminal = {"schema": "o13-one-shot-terminal-v1", "status": "completed" if primary is None else "failed",
                    "adapter_launch_attempted": attempts, "adapter_exit_codes": exits,
                    "elapsed_seconds": time.monotonic() - started,
                    "authority_sha256": context["authority_sha256"],
                    "primary_error": None if primary is None else {"type": type(primary).__name__, "message": str(primary)},
                    "extra_errors": extra_errors, "automatic_retry_or_resume": False}
        try:
            terminal_path = context["records"] / "ROOT_TERMINAL.json"
            terminal_sha = writer(terminal_path, terminal)
            costs = [row for row in cost_rows if row is not None]
            view = {"schema": "o13-root-operation-costs-v1", "status": terminal["status"], "cases": costs,
                    "series": {"status": terminal["status"], "raw_root_path": str(terminal_path), "raw_root_sha256": terminal_sha,
                               "outer_elapsed_seconds": terminal["elapsed_seconds"]}, "authority": False}
            # A missing cost receipt is not padded with false zero or a success.
            if len(costs) != 4:
                raise OSError("Cost view incomplete; retained per-case receipts are authoritative evidence")
            writer(context["records"] / "OPERATION_COSTS.json", view)
        except BaseException as error:
            extra_errors.append({"phase": "terminal_reporting", "type": type(error).__name__})
            if primary is None: primary = error
        if primary is not None:
            for extra in extra_errors:
                primary.add_note("Additional " + extra["phase"] + ": " + extra["type"])
            try:
                print(json.dumps({"root_series_failure": terminal, "reporting_errors": extra_errors}, allow_nan=False), file=sys.stderr, flush=True)
            except BaseException:
                pass
    if primary is not None:
        raise primary
    return terminal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--execute-series", action="store_true")
    for name in ("binding", "reservation", "runtime-freeze", "authority"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--authority-sha256")
    args = parser.parse_args()
    if not args.check and not args.execute_series:
        print(json.dumps({"status": "disabled-source-preparation", "native_frames": 0, "root_claim_created": False}))
        return
    if not all((args.binding, args.reservation, args.runtime_freeze, args.authority, args.authority_sha256)):
        parser.error("Explicit source-bound Root documents required")
    context = metadata(args.binding, args.reservation, args.runtime_freeze, args.authority, args.authority_sha256)
    result = run(context) if args.execute_series else {"status": "metadata-checked-no-execution", "root_claim_created": False}
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
