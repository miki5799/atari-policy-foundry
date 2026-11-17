"""Exactly five synthetic O13 controller groups; no real child or authority."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load(name):
    path = HERE / (name + ".py")
    module = types.ModuleType("qualified_" + name)
    module.__file__ = str(path)
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module


def write(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    with Path(path).open("xb") as stream:
        stream.write(raw)
    return digest(raw)


def read(path, **kwargs):
    raw = Path(path).read_bytes()
    return json.loads(raw), raw


def fixture(controller, directory, *, fail_exit=None, fail_write=None):
    records, commits = directory / "records", directory / "commits"
    records.mkdir(); commits.mkdir()
    events, children = [], []
    adapter = types.SimpleNamespace(SMALL_JSON_LIMIT=2 * 1024 * 1024, read_json=read,
                                    admit=lambda *args: {}, write_exclusive=write)
    def fake_cost(index, *, attempted, adapter_exit_code, **kwargs):
        return {"index": index, "status": "started-verified-prefix" if attempted else "unstarted-no-launch",
                "adapter_exit_code": adapter_exit_code,
                "accounting": {key: 0 for key in controller_cost.FRAME_FIELDS}, "outer_elapsed_seconds": None}
    cost = types.SimpleNamespace(build=fake_cost, view_row=controller_cost.view_row)
    context = {"adapter": adapter, "cost": cost, "records": records, "claim": directory / "SERIES_CLAIM.json",
               "authority_sha256": "a" * 64, "identity": {"source_commit": "synthetic"},
               "documents": {key: ({}, b"{}", directory / (key + ".json")) for key in ("binding", "reservation", "runtime_freeze", "authority")},
               "authority": {"executable_invocation": "/synthetic/never-invoked-python", "outer_record_root": str(directory / "outer")},
               "binding": {"output_root": str(directory / "leaf"), "root_case_commit_root": str(commits),
                           "series_deadline_unix": time.time() + 600, "cases": [{"mode": "synthetic"} for _ in range(4)]}}
    def writer(path, value):
        events.append(("write", Path(path).name))
        result = write(path, value)
        if fail_write == Path(path).name:
            raise OSError("synthetic after-write failure")
        return result
    def popen(command, **kwargs):
        index = int(command[command.index("--execute-case") + 1])
        if index:
            assert (commits / ("case-" + str(index - 1) + "-ROOT_COMMIT.json")).is_file()
        events.append(("launch", index)); children.append(index)
        return types.SimpleNamespace(wait=lambda: 7 if index == fail_exit else 0)
    controller.still_bound = lambda context: None
    controller.candidate_after_exit = lambda context, admitted, index, path: {"index": index, "synthetic": True}
    return context, popen, writer, children, events


def ordering(directory):
    controller = load("controller")
    context, popen, writer, children, events = fixture(controller, directory)
    result = controller.run(context, popen=popen, writer=writer)
    assert result["status"] == "completed" and children == [0, 1, 2, 3]
    assert [row for row in events if row[0] == "launch"] == [("launch", i) for i in range(4)]
    for index in range(1, 4):
        assert events.index(("write", "case-" + str(index - 1) + "-ROOT_COMMIT.json")) < events.index(("launch", index))
    view, _ = read(context["records"] / "OPERATION_COSTS.json")
    assert [row["index"] for row in view["cases"]] == [0, 1, 2, 3]
    terminal, terminal_raw = read(context["records"] / "ROOT_TERMINAL.json")
    assert view["series"]["raw_root_sha256"] == digest(terminal_raw)
    assert view["series"]["outer_elapsed_seconds"] == terminal["elapsed_seconds"]
    try:
        controller.run(context, popen=popen, writer=writer)
    except FileExistsError:
        pass
    else:
        raise AssertionError("Existing terminal series claim allowed reentry")
    assert children == [0, 1, 2, 3]


def after_write(directory):
    controller = load("controller")
    context, popen, writer, children, events = fixture(controller, directory, fail_write="case-0-ROOT_COMMIT.json")
    try:
        controller.run(context, popen=popen, writer=writer)
    except OSError as error:
        assert str(error) == "synthetic after-write failure"
    else:
        raise AssertionError("Root after-write failure was ignored")
    assert children == [0] and (Path(context["binding"]["root_case_commit_root"]) / "case-0-ROOT_COMMIT.json").is_file()
    view, _ = read(context["records"] / "OPERATION_COSTS.json")
    assert view["status"] == "failed" and [row["status"] for row in view["cases"]][1:] == ["unstarted-no-launch"] * 3


def primary(directory):
    controller = load("controller")
    context, popen, writer, children, events = fixture(controller, directory, fail_exit=0, fail_write="ROOT_TERMINAL.json")
    try:
        controller.run(context, popen=popen, writer=writer)
    except RuntimeError as error:
        assert str(error) == "Actual adapter process did not exit0"
        assert any("terminal_reporting" in note for note in error.__notes__)
    else:
        raise AssertionError("Actual failed child lost its primary error")
    assert children == [0]
    assert not list(Path(context["binding"]["root_case_commit_root"]).iterdir())


def costs(directory):
    cost = controller_cost
    paths = {name: directory / name for name in ("outer", "progress", "result", "stdout_ack")}
    outer = {"identity": {"source_commit": cost.SOURCE}, "command": ["synthetic", "--execute-case", "0"],
             "evaluator_exit_code": 0, "known_process_group_empty": True,
             "remaining_live_process_group_members": [], "elapsed_seconds": 1.25}
    result = {"index": 0, "pair": 0, "mode": "original", "seed": 100001796, "contract_id": "seaquest-return-skill-v1",
              "verification": {"source_commit": cost.SOURCE}, "confirmed_native_frames": 4,
              "decisions": 1, "uncertain_native_frames_upper_bound": 4, "pending_effect": {"synthetic": True}}
    rows = [{"phase": "before_step", "decision": 0, "action": 0, "confirmed_frames_before": 0, "maximum_additional_native_frames": 4},
            {"phase": "after_step", "decision": 0, "confirmed_native_frames": 4, "observed_prefix_return": 0, "episode_end": None},
            {"phase": "before_step", "decision": 1, "action": 0, "confirmed_frames_before": 4, "maximum_additional_native_frames": 4}]
    paths["outer"].write_text(json.dumps(outer)); paths["result"].write_text(json.dumps(result))
    paths["progress"].write_bytes(b"".join((json.dumps(row) + "\n").encode() for row in rows))
    paths["stdout_ack"].write_bytes(b"")
    receipt = cost.build(0, attempted=True, adapter_exit_code=9, raw_paths=paths, authority_sha256="a" * 64)
    assert receipt["status"] == "started-verified-prefix"
    assert receipt["collector_exit_code"] == 0 and receipt["adapter_exit_code"] == 9
    assert list(receipt["accounting"].values()) == [8, 4, 4, 4] and receipt["raw"]["stdout_ack"]["bytes"] == 0
    unstarted = cost.build(1, attempted=False, adapter_exit_code=None, raw_paths={}, authority_sha256="a" * 64)
    assert unstarted["status"] == "unstarted-no-launch" and set(unstarted["accounting"].values()) == {0}
    paths["progress"].write_bytes(paths["progress"].read_bytes().rstrip(b"\n"))
    unknown = cost.build(0, attempted=True, adapter_exit_code=9, raw_paths=paths, authority_sha256="a" * 64)
    assert unknown["status"] == "started-unverifiable" and list(unknown["accounting"].values()) == [16384, None, None, 16384]


def candidate(directory):
    controller = load("controller")
    outer_root, leaf = directory / "outer", directory / "leaf"
    outer_root.mkdir(); leaf.mkdir()
    outer_dir, leaf_dir = outer_root / "outer-case-0", leaf / "case-0-synthetic"
    outer_dir.mkdir(); leaf_dir.mkdir()
    proposal = {"schema": "synthetic-proposal", "index": 0}
    outer_sha = write(outer_dir / "outer-result.json", {"synthetic": "outer"})
    write(leaf_dir / "result.json", {"synthetic": "leaf"}); write(outer_dir / "stdout.txt", {"synthetic": "ack"})
    write(outer_root / "case-0-POSTFREEZE.json", {"status": "passed"})
    candidate_path = outer_root / "case-0-COMMIT_CANDIDATE.json"
    candidate_sha = write(candidate_path, {"index": 0, "status": "awaiting-external-root-exit-ack", "real_root_commit_created": False,
               "raw_outer": {"path": str(outer_dir / "outer-result.json"), "sha256": outer_sha}, "proposed_root_commit": proposal})
    stdout = directory / "stdout"
    write(stdout, {"case": 0, "real_root_commit_created": False, "candidate_path": str(candidate_path), "candidate_sha256": candidate_sha})
    context = {"authority": {"outer_record_root": str(outer_root)}, "binding": {"output_root": str(leaf), "cases": [{"mode": "synthetic"}]},
               "adapter": types.SimpleNamespace(read_json=read, SMALL_JSON_LIMIT=2 * 1024 * 1024, completion_record=lambda *args: proposal)}
    assert controller.candidate_after_exit(context, {}, 0, stdout) == proposal
    (outer_dir / "outer-result.json").write_text('{"synthetic":"mutated"}')
    try:
        controller.candidate_after_exit(context, {}, 0, stdout)
    except ValueError as error:
        assert str(error) == "Candidate actual outer bytes differ"
    else:
        raise AssertionError("Candidate accepted changed actual Outer bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    git = lambda *argv: subprocess.check_output(["/usr/bin/git", "-C", str(ROOT), *argv], text=True).strip()
    if git("status", "--porcelain"):
        raise ValueError("Clean source required before qualification")
    source = git("rev-parse", "HEAD")
    files = {str(HERE / name): digest((HERE / name).read_bytes()) for name in ("controller.py", "cost_receipt.py", "CONTROLLER_CONTRACT.md", "qualify_controller.py")}
    if not args.output.is_absolute():
        raise ValueError("Absolute fresh retained output required")
    args.output.mkdir(parents=True, exist_ok=False)
    global controller_cost
    controller_cost = load("cost_receipt")
    groups, real_popen = [], subprocess.Popen
    def forbidden(*args, **kwargs):
        raise AssertionError("Actual Popen is forbidden in metadata qualification")
    subprocess.Popen = forbidden
    try:
        for name, function in (("ordering-exclusive-claim", ordering), ("root-after-write-no-successor", after_write),
                               ("failed-child-primary-reporting", primary), ("strict-cost-prefix", costs), ("candidate-raw-byte-rejection", candidate)):
            with tempfile.TemporaryDirectory(prefix="o13-controller-synthetic-") as temporary:
                try:
                    function(Path(temporary)); groups.append({"name": name, "status": "passed"})
                except BaseException as error:
                    groups.append({"name": name, "status": "failed", "error": {"type": type(error).__name__, "message": str(error)}})
    finally:
        subprocess.Popen = real_popen
    if git("status", "--porcelain") or git("rev-parse", "HEAD") != source or any(digest(Path(path).read_bytes()) != value for path, value in files.items()):
        raise ValueError("Source changed during metadata qualification")
    result = {"schema": "o13-controller-five-groups-v1", "source_commit": source, "source_files": files, "groups": groups,
              "passed": sum(row["status"] == "passed" for row in groups), "failed": sum(row["status"] == "failed" for row in groups),
              "actual_popen": 0, "runtime_worker_sdk_cli_model_auth_registry_authority_game_frames": 0,
              "scope": "Synthetic metadata/fake handles only; unchanged historical adapter qualification is separate"}
    write(args.output / "RESULT.json", result)
    print(json.dumps(result, allow_nan=False))
    if result["failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
