#!/usr/bin/env python3
"""Root-only serial gate for the four pre-reserved local repair cases.

No model or learner is started. A durable Root claim and authoritative registry
claim precede the qualified external supervisor. Claims survive every failure;
this command never substitutes a new seed, retries, or changes the output root.
"""
import argparse
import datetime
import fcntl
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ID = "seaquest-vertical-shark-local-mechanism-v1-20261015"
SOURCE_COMMIT = "40786dfbf43ae2ceb391d3915a3658a60e769469"


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def verify_loader_aliases(freeze):
    """Bind static non-system loader aliases as well as resolved file bytes."""
    closure = freeze["external_library_closure"]
    if sha(closure["record_path"]) != closure["record_sha256"]:
        raise ValueError("External library closure record changed")
    record = json.loads(Path(closure["record_path"]).read_text())
    aliases = closure["external_load_paths"]
    if record.get("status") != "resolved-static-load-command-closure" or aliases != record["external_load_paths"]:
        raise ValueError("External loader aliases differ from qualified static closure")
    for name, identity in aliases.items():
        path = Path(name)
        if str(path.resolve(strict=True)) != identity["resolved"] or sha(path) != identity["sha256"]:
            raise ValueError("External loader alias target or bytes changed: " + name)


def save(path, value, *, exclusive=False):
    path = Path(path)
    with path.open("x" if exclusive else "w") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        stream.flush()
        import os
        os.fsync(stream.fileno())


def registry_update(path, change):
    # Missing shared state is an error, never an empty new namespace.
    path = path.resolve(strict=True)
    with path.with_name("run-registry.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = json.loads(path.read_text())
        result = change(data["runs"][ID])
        temporary = path.with_name(path.name + ".seaquest-tmp")
        save(temporary, data, exclusive=True)
        temporary.replace(path)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--case", type=int, choices=range(4), required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    binding_path, receipt_path, freeze_path = [root / name for name in
                                             ("binding.json", "reservation.json", "runtime-freeze.json")]
    binding = json.loads(binding_path.read_text())
    receipt = json.loads(receipt_path.read_text())
    freeze = json.loads(freeze_path.read_text())
    authority = binding["root_execution_gate"]
    args.registry = args.registry.resolve(strict=True)
    args.ledger = args.ledger.resolve(strict=True)
    if args.registry != Path(authority["registry_path"]).resolve(strict=True) or args.ledger != Path(authority["canonical_ledger_path"]).resolve(strict=True):
        raise ValueError("Actual canonical ledger or authoritative registry path differs from the frozen authority")
    if binding["contract_id"] != ID or binding["source"]["frozen_execution_commit"] != SOURCE_COMMIT:
        raise ValueError("Different local repair contract or source")
    if sha(__file__) != authority["coordinator_driver_sha256"]:
        raise ValueError("Root driver changed after freezing")
    for path, digest in authority["files"].items():
        if sha(path) != digest:
            raise ValueError("Qualified supervisor or evidence changed: " + path)
    if str(Path(authority["supervisor_path"]).resolve(strict=True)) not in authority["files"]:
        raise ValueError("Actual imported supervisor is absent from the reviewed closure")
    if sha(receipt_path) != authority["reservation_sha256"] or sha(freeze_path) != binding["source"]["runtime_manifest_sha256"]:
        raise ValueError("Root reservation or runtime manifest drift")
    verify_loader_aliases(freeze)
    if Path(binding["retained_output_root"]).resolve() != root / "cases":
        raise ValueError("Output-root substitution would evade preserved case claims")
    ledger_root = Path(subprocess.check_output(["git", "-C", str(args.ledger.parent), "rev-parse", "--show-toplevel"], text=True).strip())
    relative = args.ledger.resolve().relative_to(ledger_root)
    committed = subprocess.check_output(["git", "-C", str(ledger_root), "show", "HEAD:" + str(relative)])
    if committed != args.ledger.read_bytes():
        raise ValueError("Canonical reservation ledger is not committed")
    entry = json.loads(committed)["seaquest_vertical_shark_local_20261015"]
    if entry["binding_sha256"] != sha(binding_path) or entry["status"] not in ("reserved-unused", "in-progress"):
        raise ValueError("Committed canonical ledger does not bind this unused local contract")
    if entry["maximum_total_native_frames"] != 131072 or entry["seeds"] != binding["design"]["fresh_exploration_seeds"]:
        raise ValueError("Canonical panel or frame ceiling differs")
    source = Path(freeze["source_root"])
    if subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip() != SOURCE_COMMIT or subprocess.check_output(["git", "-C", str(source), "status", "--porcelain"], text=True).strip():
        raise ValueError("Repair source is no longer clean at its frozen commit")
    previous_path = root / ("root-case-" + str(args.case - 1) + "-terminal.json")
    if args.case:
        previous = json.loads(previous_path.read_text())
        if previous.get("contract_id") != ID or previous.get("case") != args.case - 1 or previous.get("closure_verified") is not True:
            raise ValueError("Previous case has no verified process closure; serial continuation refused")
    claim_path = root / ("root-case-" + str(args.case) + "-claim.json")
    pair, within = divmod(args.case, 2)
    expected_case = dict(index=args.case, seed=binding["design"]["fresh_exploration_seeds"][pair],
                         mode=binding["design"]["mode_order_by_pair"][pair][within], maximum_native_frames=32768)
    claim = dict(contract_id=ID, case=args.case, started_at=utc(), binding_sha256=sha(binding_path),
                 maximum_native_frames=32768, provider_requests=0, learner_requests=0)
    save(claim_path, claim, exclusive=True)

    def claim_registry(record):
        if record["binding_sha256"] != sha(binding_path) or record["source_commit"] != SOURCE_COMMIT or record["all_reserved_seeds"] != binding["design"]["fresh_exploration_seeds"]:
            raise ValueError("Authoritative reservation drift")
        case = record["cases"][str(args.case)]
        if any(case.get(key) != value for key, value in expected_case.items()):
            raise ValueError("Authoritative case seed, mode, index or frame limit differs from the frozen design")
        if args.case:
            previous = record["cases"][str(args.case - 1)]
            if previous.get("status") != "consumed-terminal" or previous.get("root_terminal_sha256") != sha(previous_path):
                raise ValueError("Previous terminal receipt differs from authoritative registry")
        if case["status"] != "reserved-unused":
            raise ValueError("This case was already claimed; no retry")
        case.update(status="consumed-before-execution", claimed_at=utc(), root_claim_sha256=sha(claim_path))
        record.update(status="in-progress")
    registry_update(args.registry, claim_registry)
    result = dict(**claim, status="failed", closure_verified=False,
                  native_frame_scope="See preserved evaluator result/progress; never assume zero after interruption")
    try:
        spec = importlib.util.spec_from_file_location("qualified_o14_outer_supervisor", authority["supervisor_path"])
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        result["supervisor"] = module.run_case(source, Path(authority["python_invocation"]), binding_path,
                                               receipt_path, freeze_path, args.case, root / "outer")
        outer = result["supervisor"]
        result["closure_verified"] = (outer.get("known_process_group_empty") is True and
                                      outer.get("remaining_live_process_group_members") == [] and
                                      not outer.get("error") and not outer.get("cleanup_error"))
        if not result["closure_verified"]:
            raise RuntimeError("Supervisor did not verify process closure; no later case may start")
        result["status"] = "supervisor-returned"
    except BaseException as error:
        result["error"] = type(error).__name__ + ": " + str(error)
        raise
    finally:
        original_error_active = sys.exc_info()[0] is not None
        result["finished_at"] = utc()
        terminal_path = root / ("root-case-" + str(args.case) + "-terminal.json")
        reporting_errors = []
        try:
            save(terminal_path, result, exclusive=True)
        except BaseException as error:
            reporting_errors.append(type(error).__name__)
        def terminal(record):
            case = record["cases"][str(args.case)]
            if record.get("binding_sha256") != claim["binding_sha256"] or case.get("status") != "consumed-before-execution" or case.get("root_claim_sha256") != sha(claim_path):
                raise ValueError("Authoritative in-flight claim changed; terminal update refused")
            case.update(status="consumed-terminal", finished_at=result["finished_at"],
                        root_terminal_sha256=sha(terminal_path))
        if not reporting_errors:
            try:
                registry_update(args.registry, terminal)
            except BaseException as error:
                reporting_errors.append(type(error).__name__)
        if reporting_errors:
            print(json.dumps({"terminal_reporting_errors": reporting_errors, "claim_preserved": True}), file=sys.stderr)
            if not original_error_active:
                raise RuntimeError("Root terminal persistence failed; prior effects remain consumed")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
