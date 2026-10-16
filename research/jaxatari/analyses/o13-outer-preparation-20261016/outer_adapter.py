"""Disabled O13 Root admission adapter; no allocation or default execution.

This trusted coordinator component is not a learner tool. Only the four frozen
development-reuse cases of Collector47d are selectable. A separate Root must
provide a reviewed authority and actual canonical allocation/claim evidence.
"""
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import subprocess
import sys
import time
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COLLECTOR_COMMIT = "47dfea900c668865ccde4c707f4f4a5cf0b669a6"
COLLECTOR_DIR = Path("research/jaxatari/analyses/seaquest-return-skill-20261016")
OUTER_PIN = "f3815358e02417c5bef14354589bce4ea8526007e6074f53b6106d2671322143"
TREE_PIN = "841901ecf025594d9aa258e0c212f180433b4e695e59a767f08fe0b249d2e1c8"
LOADING_PIN = "2033f052ffc09b1c1dca314bfa49745d3fe27fc472ee52051a8c29334d9898c4"
CASE_SECONDS = 120
SMALL_JSON_LIMIT = 2 * 1024 * 1024
LOADING_JSON_LIMIT = 32 * 1024 * 1024
ADAPTER_FILES = ("outer_adapter.py", "CONTRACT.md", "contract.json",
                 "qualified/outer_supervisor.py.txt", "qualified/process_tree.py.txt", "qualified/loading_closure.py.txt")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def absolute(path):
    path = Path(path)
    if not path.is_absolute():
        raise ValueError("Absolute artifact path required")
    return path


def read_json(path, *, limit=LOADING_JSON_LIMIT):
    with absolute(path).open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Bounded metadata document exceeded")
    return json.loads(raw), raw


def file_seal(path):
    """Regular-file streaming identity; not an atomic filesystem snapshot."""
    path = absolute(path)
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("Regular frozen file required")
        hashed, count = hashlib.sha256(), 0
        while chunk := stream.read(65536):
            count += len(chunk)
            hashed.update(chunk)
        after = os.fstat(stream.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns)
    if identity(before) != identity(after) or identity(after) != identity(path.stat()) or count != before.st_size:
        raise ValueError("Frozen file changed during read")
    return {"sha256": hashed.hexdigest(), "bytes": count}


def git(source, *arguments):
    return subprocess.check_output(["/usr/bin/git", "-C", str(source), *arguments], text=True).strip()


def exact_read(path, expected):
    raw = absolute(path).read_bytes()
    if digest(raw) != expected:
        raise ValueError("Source bytes differ before load: " + str(path))
    return raw


def adapter_identity():
    if git(ROOT, "status", "--porcelain"):
        raise ValueError("Clean committed adapter required")
    return {"source_commit": git(ROOT, "rev-parse", "HEAD"),
            "files": {str(HERE / name): file_seal(HERE / name)["sha256"] for name in ADAPTER_FILES}}


def write_exclusive(path, value):
    """No replacement, repair or optimistic successor marker on write failure."""
    raw = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    with absolute(path).open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    if absolute(path).read_bytes() != raw:
        raise OSError("Receipt readback differs")
    return digest(raw)


def load_collector(source):
    """Only stdlib + the exact pure observer; no Runtime or worker imports."""
    source = absolute(source).resolve(strict=True)
    if git(source, "rev-parse", "HEAD") != COLLECTOR_COMMIT or git(source, "status", "--porcelain"):
        raise ValueError("Exact clean Collector47d source required")
    modules = {}
    for name in ("observer", "collector"):
        path = source / COLLECTOR_DIR / (name + ".py")
        expected = subprocess.check_output(["/usr/bin/git", "-C", str(source), "show",
                                           COLLECTOR_COMMIT + ":" + str(COLLECTOR_DIR / (name + ".py"))])
        raw = exact_read(path, digest(expected))
        module = types.ModuleType(name)
        module.__file__ = str(path)
        if name == "collector":
            previous = sys.modules.get("observer")
            sys.modules["observer"] = modules["observer"]
            try:
                exec(compile(raw, str(path), "exec"), module.__dict__)
            finally:
                if previous is None:
                    sys.modules.pop("observer", None)
                else:
                    sys.modules["observer"] = previous
        else:
            exec(compile(raw, str(path), "exec"), module.__dict__)
        modules[name] = module
    return modules["collector"]


def load_supervise(series_deadline):
    """Exact historical functions, with a new pre-Popen series admission only.

    Old40786 source_identity/run_case are intentionally not executed or reused.
    No statements inside the four selected function definitions are rewritten.
    """
    tree_path = HERE / "qualified/process_tree.py.txt"
    tree_raw = exact_read(tree_path, TREE_PIN)
    tree = types.ModuleType("o13_qualified_tree")
    tree.__file__ = str(tree_path)
    exec(compile(tree_raw, str(tree_path), "exec"), tree.__dict__)
    outer_path = HERE / "qualified/outer_supervisor.py.txt"
    outer_raw = exact_read(outer_path, OUTER_PIN)
    parsed = ast.parse(outer_raw, filename=str(outer_path))
    names = {"write", "write_result", "group_members", "supervise"}
    selected = [node for node in parsed.body if isinstance(node, ast.FunctionDef) and node.name in names]
    if {node.name for node in selected} != names:
        raise ValueError("Historical supervision function inventory differs")

    def guarded_popen(*args, **kwargs):
        # The old monotonic120s deadline starts before this call. No new case
        # starts unless its full bound fits within the original wall deadline.
        if time.time() + CASE_SECONDS > series_deadline:
            raise TimeoutError("Full120s case bound no longer fits original series deadline")
        return subprocess.Popen(*args, **kwargs)

    namespace = {"Path": Path, "os": os, "sys": sys, "time": time, "tree": tree,
                 "subprocess": types.SimpleNamespace(Popen=guarded_popen, DEVNULL=subprocess.DEVNULL), "json": json,
                 "CASE_SECONDS": CASE_SECONDS}
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(outer_path), "exec"), namespace)
    return namespace["supervise"]


def resolved_set(roots):
    return {str(path.resolve(strict=True)) for root in roots for path in absolute(root).rglob("*") if path.is_file()}


def directory_aliases(roots):
    return {str(path): str(path.resolve(strict=True)) for root in roots
            for path in absolute(root).rglob("*") if path.is_symlink() and path.is_dir()}


def load_loading_helper():
    path = HERE / "qualified/loading_closure.py.txt"
    raw = exact_read(path, LOADING_PIN)
    module = types.ModuleType("o13_qualified_loading")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def loading_gate(freeze):
    """Full selected package set/bytes + actual aliases + current chosen sources.

    Reuses historical snapshot/LC_LOAD records, not their old source40786 claim.
    No Mach-O rescan or Runtime import. Root must construct a new current freeze.
    """
    snapshot_ref, closure_ref = freeze["package_asset_snapshot"], freeze["external_library_closure"]
    snapshot, snapshot_raw = read_json(snapshot_ref["record_path"])
    closure, closure_raw = read_json(closure_ref["record_path"])
    if digest(snapshot_raw) != snapshot_ref["record_sha256"] or digest(closure_raw) != closure_ref["record_sha256"]:
        raise ValueError("Historical selected loading record bytes differ")
    if (closure["snapshot_sha256"] != digest(snapshot_raw)
            or closure["status"] != "resolved-static-load-command-closure"
            or any(closure[name] for name in ("unresolved_dependencies", "unexpanded_rpaths", "tool_or_parser_errors", "snapshot_mismatches"))):
        raise ValueError("Unresolved historical static-loading evidence")
    expected_packages = snapshot["files"]
    roots = snapshot["roots"]
    root_resolutions = {str(absolute(root)): str(absolute(root).resolve(strict=True)) for root in roots}
    if freeze["package_root_resolutions"] != root_resolutions or freeze["package_directory_aliases"] != directory_aliases(roots):
        raise ValueError("Selected package root/directory alias identity differs")
    # Resolved target sets alone miss an added importable file alias to an
    # existing target. Reuse the qualified raw-relative/readlink/component gate.
    loading = freeze["loading_manifest"]
    if loading.get("files") != freeze["files"] or {v["path"] for v in loading.get("trees", {}).values()} != set(roots):
        raise ValueError("Raw tree/file closure must cover exactly the selected package roots and all frozen files")
    if snapshot["file_count"] != len(expected_packages) or snapshot["logical_bytes"] != sum(v["bytes"] for v in expected_packages.values()):
        raise ValueError("Package snapshot count/size differs")
    before = resolved_set(roots)
    if before != set(expected_packages):
        raise ValueError("Selected package full file set differs")
    expected = dict(freeze["files"])
    for name, record in expected_packages.items():
        if expected.get(name) != record["sha256"]:
            raise ValueError("Current freeze omitted/conflicts with selected package bytes")
    if closure_ref["external_files"] != closure["external_files"] or closure_ref["external_load_paths"] != closure["external_load_paths"]:
        raise ValueError("Actual external load mapping differs from historical record")
    for name, value in closure["external_files"].items():
        if expected.get(name) != value:
            raise ValueError("External canonical file omitted from freeze")
    for name, value in closure["external_load_paths"].items():
        if expected.get(name) != value["sha256"] or str(absolute(name).resolve(strict=True)) != value["resolved"]:
            raise ValueError("Actual external loader alias target/bytes differ")
    for name, value in expected.items():
        observed = file_seal(name)
        if observed["sha256"] != value or (name in expected_packages and observed["bytes"] != expected_packages[name]["bytes"]):
            raise ValueError("Selected frozen bytes/size differ: " + name)
    if resolved_set(roots) != before:
        raise ValueError("Selected package full set changed during byte check")
    if ({str(absolute(root)): str(absolute(root).resolve(strict=True)) for root in roots} != root_resolutions
            or freeze["package_directory_aliases"] != directory_aliases(roots)):
        raise ValueError("Selected package root/directory alias changed during byte check")
    for name, value in closure["external_load_paths"].items():
        if str(absolute(name).resolve(strict=True)) != value["resolved"]:
            raise ValueError("Loader alias changed during byte check")
    invocation = absolute(freeze["executable_invocation"])
    binary = freeze["binary_resolved_pin"]
    if str(invocation.resolve(strict=True)) != binary["path"] or expected.get(binary["path"]) != binary["sha256"]:
        raise ValueError("Venv invocation/resolved Python differs")
    if str(Path(snapshot["python"]).resolve(strict=True)) != binary["path"]:
        raise ValueError("Selected package Python differs")
    # These files bind venv behavior without resolving away the invocation route.
    pyvenv = invocation.parent.parent / "pyvenv.cfg"
    if str(pyvenv) not in expected or str(invocation) not in expected:
        raise ValueError("Venv invocation or pyvenv.cfg missing from current freeze")
    # Finish with the raw-relative/readlink gate. In particular, a file alias
    # added during the preceding own hash loop must not hide behind the same
    # canonical target set. This moves the one existing helper pass, not a
    # second full helper hash pass or a continuous-immutability assertion.
    load_loading_helper().verify_manifest(loading)
    if (absolute(snapshot_ref["record_path"]).read_bytes() != snapshot_raw
            or absolute(closure_ref["record_path"]).read_bytes() != closure_raw):
        raise ValueError("Parsed loading record changed during gate")
    return {"status": "passed", "package_file_count": len(expected_packages),
            "package_logical_bytes": snapshot["logical_bytes"], "frozen_path_count": len(expected),
            "external_files": len(closure["external_files"]), "external_load_paths": len(closure["external_load_paths"]),
            "snapshot_sha256": digest(snapshot_raw), "external_record_sha256": digest(closure_raw),
            "scope": "Finite selected set/byte/alias check; static LC_LOAD arm64; no atomic filesystem, OS/dlopen or universal descendant claim"}


def admit(binding_path, reservation_path, freeze_path, authority_path, authority_sha256):
    inputs = {}
    for key, path in (("binding", binding_path), ("reservation", reservation_path),
                      ("runtime_freeze", freeze_path), ("authority", authority_path)):
        value, raw = read_json(path)
        inputs[key] = (value, raw, absolute(path))
    binding, reservation, freeze, authority = [inputs[name][0] for name in ("binding", "reservation", "runtime_freeze", "authority")]
    if digest(inputs["authority"][1]) != authority_sha256:
        raise ValueError("Root-supplied exact authority hash differs")
    if authority.get("schema") != "o13-root-series-authority-v1" or authority.get("execution_authorized") is not True:
        raise ValueError("No separate explicit Root authority")
    for name in ("binding", "reservation", "runtime_freeze"):
        if authority[name] != {"path": str(inputs[name][2]), "sha256": digest(inputs[name][1])}:
            raise ValueError("Root authority input identity differs")
    if authority.get("source_commit") != COLLECTOR_COMMIT or authority.get("case_indices") != [0, 1, 2, 3] or authority.get("maximum_total_native_frames") != 65536:
        raise ValueError("Authority differs from fixed four-case source/budget")
    if authority.get("adapter") != adapter_identity():
        raise ValueError("Exact committed adapter closure differs")
    for key in ("output_root", "root_case_commit_root", "series_started_unix", "series_deadline_unix"):
        if authority.get(key) != binding.get(key):
            raise ValueError("Authority changed output or original deadline")
    output = absolute(binding["output_root"]).resolve()
    commits = absolute(binding["root_case_commit_root"]).resolve(strict=True)
    outer = absolute(authority["outer_record_root"]).resolve(strict=True)
    if any(p.is_relative_to(output) for p in (commits, outer, inputs["authority"][2].resolve())) or commits == outer:
        raise ValueError("Root authority/outer/commit records must be separate from leaf output")
    source = absolute(freeze["source_root"]).resolve(strict=True)
    collector = load_collector(source)
    verification = collector.verify(binding, reservation, freeze, inputs["runtime_freeze"][1])
    invocation = absolute(freeze["executable_invocation"])
    required = {str(HERE / name) for name in ADAPTER_FILES}
    required.update((str(source / COLLECTOR_DIR / "SOURCE_CLOSURE.json"), str(source / COLLECTOR_DIR / "CONTRACT.md")))
    if not required.issubset(freeze["files"]):
        raise ValueError("New adapter/collector contracts absent from current source freeze")
    if authority.get("executable_invocation") != str(invocation):
        raise ValueError("Root must preserve exact venv invocation path")
    common = Path(git(source, "rev-parse", "--git-common-dir"))
    if not common.is_absolute():
        common = source / common
    installation = str(common.resolve(strict=True).parent / ".local/jaxatari")
    if authority.get("installation_root") != installation:
        raise ValueError("Explicit installation route differs from this repository")
    # Actual Registry/committed Main ledger validation remains Root's trusted
    # pre-allocation/pre-invocation obligation, not a JSON declaration here.
    if authority.get("canonical_allocation_claimed_before_execution") is not True or not authority.get("canonical_allocation_evidence"):
        raise ValueError("Separate Root canonical allocation/claim evidence missing")
    return {"inputs": inputs, "binding": binding, "freeze": freeze, "authority": authority,
            "verification": verification, "collector": collector, "source": source,
            "invocation": invocation, "outer_root": outer, "commits": commits,
            "authority_sha256": authority_sha256}


def full_gate(context):
    for value, raw, path in context["inputs"].values():
        if path.read_bytes() != raw:
            raise ValueError("Bound Root input changed after same-byte parse/hash")
    if context["authority"]["adapter"] != adapter_identity():
        raise ValueError("Adapter changed after Root admission")
    if git(context["source"], "rev-parse", "HEAD") != COLLECTOR_COMMIT or git(context["source"], "status", "--porcelain"):
        raise ValueError("Collector source changed after admission")
    result = loading_gate(context["freeze"])
    if git(context["source"], "rev-parse", "HEAD") != COLLECTOR_COMMIT or git(context["source"], "status", "--porcelain"):
        raise ValueError("Collector source changed during loading check")
    if context["authority"]["adapter"] != adapter_identity():
        raise ValueError("Adapter changed during loading check")
    for value, raw, path in context["inputs"].values():
        if path.read_bytes() != raw:
            raise ValueError("Root input changed during loading check")
    return result


def completion_record(context, index, outer, ack, result, result_raw, ack_raw, post_sha256):
    """Pure positive-admission predicate; declarations alone are no OS proof."""
    case = context["binding"]["cases"][index]
    if (outer.get("status") != "exited" or type(outer.get("evaluator_exit_code")) is not int or outer["evaluator_exit_code"] != 0
            or outer.get("deadline_reached") is not False or outer.get("known_process_group_empty") is not True
            or outer.get("remaining_live_process_group_members") != [] or outer.get("hardkill_performed") is not False):
        raise ValueError("Actual outer exit0/known closure/operative completion missing")
    identity = {"contract_id": context["collector"].CONTRACT_ID, **case}
    if any(result.get(k) != v or ack.get(k) != v for k, v in identity.items()):
        raise ValueError("Result/ACK case identity differs")
    if (result.get("primary_error") is not None or result.get("extra_errors") != []
            or result.get("technical_status") != "awaiting_root_commit"
            or result.get("reporting_status") != "pending_write_ack"
            or result.get("cleanup_status") != "complete" or result.get("gameplay_status") != "completed"
            or result.get("worker_closure") != "selected_worker_close_wait_returned" or result.get("return_eligible") is not True
            or result.get("next_case_allowed") is not False
            or ack.get("leaf_result_write_acknowledged") is not True or ack.get("result_sha256") != digest(result_raw)
            or ack.get("reporting_status") != "complete"):
        raise ValueError("Leaf successful write ACK/gameplay/known cleanup missing")
    if any(ack.get(key) != value for key, value in result.items() if key != "reporting_status"):
        raise ValueError("ACK contradicts exact persisted leaf result")
    if result.get("verification") != context["verification"]:
        raise ValueError("Result source/freeze verification differs")
    frames, decisions, score = [result.get(k) for k in ("confirmed_native_frames", "decisions", "bounded_return")]
    if (type(frames) is not int or not 0 < frames <= 16384 or type(decisions) is not int or not 0 < decisions <= 4096
            or result.get("pending_effect") is not None or result.get("uncertain_native_frames_upper_bound") != 0
            or type(score) not in (int, float) or not math.isfinite(score)
            or score != result.get("observed_prefix_return")):
        raise ValueError("Completed result accounting differs")
    if (result.get("episode_end") not in ("game_over", "decision_guard")
            or (result["episode_end"] == "decision_guard" and (frames, decisions) != (16384, 4096))):
        raise ValueError("Incomplete bounded endpoint cannot authorize successor")
    return {"schema": "seaquest-return-case-root-commit-v1", "status": "committed", **identity,
            "result_sha256": digest(result_raw), "child_exit_code": 0, "known_worker_closure": True,
            "leaf_result_write_acknowledged": True, "source_runtime_postcheck_passed": True,
            "source_commit": COLLECTOR_COMMIT, "runtime_manifest_sha256": context["verification"]["runtime_manifest_sha256"],
            "root_authority_sha256": context["authority_sha256"], "leaf_write_ack_sha256": digest(ack_raw),
            "postfreeze_receipt_sha256": post_sha256}


def run_case(context, index):
    if type(index) is not int or index not in range(4):
        raise ValueError("Only four fixed cases")
    for previous in range(index):
        context["collector"].verify_predecessor(context["binding"], context["verification"], previous, context["binding"]["output_root"])
    before = full_gate(context)
    # O_EXCL is terminal for this case even if later admission/start/report fails.
    # It is not a new seed allocation, and no automatic retry path exists.
    write_exclusive(context["outer_root"] / ("case-" + str(index) + "-ATTEMPT.json"),
                    {"schema": "o13-outer-attempt-v1", "index": index,
                     "authority_sha256": context["authority_sha256"], "precheck": before})
    source = context["source"]
    command = [str(context["invocation"]), "-I", "-B", str(source / COLLECTOR_DIR / "collector.py"),
               "--execute-case", str(index)]
    for name in ("binding", "reservation", "runtime_freeze"):
        command += ["--" + name.replace("_", "-"), str(context["inputs"][name][2])]
    command += ["--output-root", context["binding"]["output_root"]]
    identity = {"source_root": str(source), "source_commit": COLLECTOR_COMMIT,
                "installation_root": context["authority"]["installation_root"],
                "executable_invocation": str(context["invocation"]), "binary_resolved_pin": context["freeze"]["binary_resolved_pin"],
                "outer_supervisor_sha256": OUTER_PIN, "owned_process_helper_sha256": TREE_PIN,
                "root_authority_sha256": context["authority_sha256"],
                "known_topology": "Collector47d trusted root; selected synchronous PolicyProcess inherits PGID; Seatbelt policy cannot start processes"}
    primary = None
    try:
        supervise = load_supervise(context["binding"]["series_deadline_unix"])
        outer = supervise(command, context["outer_root"] / ("outer-case-" + str(index)), identity)
    except BaseException as error:
        primary = error
    try:
        post = full_gate(context)
        post_sha = write_exclusive(context["outer_root"] / ("case-" + str(index) + "-POSTFREEZE.json"), post)
    except BaseException as error:
        if primary is None:
            primary = error
        else:
            primary.add_note("Postfreeze/reporting failed separately: " + type(error).__name__)
    if primary is not None:
        raise primary
    case = context["binding"]["cases"][index]
    result, result_raw = read_json(absolute(context["binding"]["output_root"]) / ("case-" + str(index) + "-" + case["mode"]) / "result.json", limit=SMALL_JSON_LIMIT)
    ack, ack_raw = read_json(context["outer_root"] / ("outer-case-" + str(index)) / "stdout.txt", limit=SMALL_JSON_LIMIT)
    record = completion_record(context, index, outer, ack, result, result_raw, ack_raw, post_sha)
    # This process never writes a real ROOT_COMMIT. The external Root must first
    # observe this adapter's successful exit and exact candidate bytes. A late
    # candidate-write/close/readback error cannot itself authorize a successor.
    outer_path = context["outer_root"] / ("outer-case-" + str(index)) / "outer-result.json"
    stored_outer, outer_raw = read_json(outer_path, limit=SMALL_JSON_LIMIT)
    if stored_outer != outer:
        raise ValueError("Persisted outer result differs from observed supervision")
    candidate = {"schema": "o13-root-commit-candidate-v1", "status": "awaiting-external-root-exit-ack",
                 "index": index, "proposed_root_commit": record,
                 "raw_outer": {"path": str(outer_path), "sha256": digest(outer_raw)},
                 "real_root_commit_created": False}
    path = context["outer_root"] / ("case-" + str(index) + "-COMMIT_CANDIDATE.json")
    candidate_sha = write_exclusive(path, candidate)
    return {"candidate_path": str(path), "candidate_sha256": candidate_sha, "case": index,
            "real_root_commit_created": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--execute-case", type=int, choices=range(4))
    for name in ("binding", "reservation", "runtime-freeze", "authority"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--authority-sha256")
    args = parser.parse_args()
    if not args.check and args.execute_case is None:
        print(json.dumps({"status": "disabled-source-preparation", "native_frames": 0, "authority_created": False}))
        return
    if not all((args.binding, args.reservation, args.runtime_freeze, args.authority, args.authority_sha256)):
        parser.error("Exact separate Root binding/reservation/freeze/authority/hash required")
    context = admit(args.binding, args.reservation, args.runtime_freeze, args.authority, args.authority_sha256)
    result = full_gate(context) if args.execute_case is None else run_case(context, args.execute_case)
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
