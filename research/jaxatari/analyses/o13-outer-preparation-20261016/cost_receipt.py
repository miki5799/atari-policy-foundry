"""Passive finite O13 cost receipts; no Runtime, allocation or authority."""
import hashlib
import json
import math
import os
from pathlib import Path
import stat

SOURCE = "47dfea900c668865ccde4c707f4f4a5cf0b669a6"
CAP = 16384
FRAME_FIELDS = ("charged_native_frames", "observed_native_frames", "completed_native_frames", "uncertain_native_frames_upper_bound")
CASES = ((0, "original", 100001796), (0, "bypass", 100001796),
         (1, "bypass", 100001797), (1, "original", 100001797))


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def read_raw(path, *, limit):
    path = Path(path)
    if not path.is_absolute():
        raise ValueError("Explicit absolute raw path required")
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("Regular raw evidence required")
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    identity = lambda row: (row.st_dev, row.st_ino, row.st_size, row.st_mtime_ns)
    if len(raw) > limit or len(raw) != before.st_size or identity(before) != identity(after) or identity(after) != identity(path.stat()):
        raise ValueError("Oversize or unstable raw evidence")
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}, raw


def progress_prefix(raw):
    """Strict complete journal, final before_step permits conservative repeat4."""
    if raw and not raw.endswith(b"\n"):
        raise ValueError("Incomplete progress JSONL")
    count, decision, pending, ended = 0, 0, False, False
    for line in raw.splitlines():
        row = json.loads(line)
        if not isinstance(row, dict) or ended or type(row.get("decision")) is not int or row["decision"] != decision or not 0 <= decision < 4096:
            raise ValueError("Nonsequential progress decision")
        if not pending:
            if (set(row) != {"phase", "decision", "action", "confirmed_frames_before", "maximum_additional_native_frames"}
                    or row.get("phase") != "before_step" or type(row.get("action")) is not int or not 0 <= row["action"] <= 17
                    or type(row.get("confirmed_frames_before")) is not int
                    or row["confirmed_frames_before"] != count or type(row.get("maximum_additional_native_frames")) is not int
                    or row["maximum_additional_native_frames"] != 4 or count + 4 > CAP):
                raise ValueError("Progress admission differs")
            pending = True
        else:
            current = row.get("confirmed_native_frames")
            if (set(row) != {"phase", "decision", "confirmed_native_frames", "episode_end", "observed_prefix_return"}
                    or row.get("phase") != "after_step" or type(current) is not int or not count < current <= min(count + 4, CAP)
                    or not finite(row.get("observed_prefix_return")) or row.get("episode_end") not in (None, "game_over", "decision_guard")):
                raise ValueError("Progress returned-effect accounting differs")
            count, decision, pending = current, decision + 1, False
            ended = row["episode_end"] is not None
            if row["episode_end"] == "decision_guard" and (count, decision) != (CAP, 4096):
                raise ValueError("Short decision guard in progress")
    return count, decision, 4 if pending else 0


def validate_leaf(index, source, count, decisions, pending, result_raw, ack_raw):
    result = None
    if result_raw is not None:
        result = json.loads(result_raw)
        pair, mode, seed = CASES[index]
        if (not isinstance(result, dict) or type(result.get("index")) is not int or result["index"] != index
                or type(result.get("pair")) is not int or result["pair"] != pair or result.get("mode") != mode
                or type(result.get("seed")) is not int or result["seed"] != seed or result.get("contract_id") != "seaquest-return-skill-v1"
                or result.get("verification", {}).get("source_commit") != source
                or type(result.get("confirmed_native_frames")) is not int or result["confirmed_native_frames"] != count
                or type(result.get("decisions")) is not int or result["decisions"] != decisions
                or type(result.get("uncertain_native_frames_upper_bound")) is not int or result["uncertain_native_frames_upper_bound"] != pending
                or (result.get("pending_effect") is not None) != bool(pending)):
            raise ValueError("Leaf result disagrees with progress dimensions")
    # The outer opens stdout even when a failing Collector emits no ACK.
    # Preserve the empty raw reference, but do not invent an ACK from it.
    if ack_raw not in (None, b""):
        ack = json.loads(ack_raw)
        if (not isinstance(ack, dict) or result is None or ack.get("leaf_result_write_acknowledged") is not True
                or ack.get("result_sha256") != hashlib.sha256(result_raw).hexdigest()
                or any(ack.get(key) != value for key, value in result.items() if key != "reporting_status")):
            raise ValueError("Collector stdout ACK disagrees with exact result")


def build(index, *, attempted, adapter_exit_code, raw_paths, authority_sha256):
    if type(index) is not int or index not in range(4) or type(attempted) is not bool:
        raise ValueError("Exact fixed slot and launch dimension required")
    if adapter_exit_code is not None and type(adapter_exit_code) is not int:
        raise ValueError("Adapter exit must be integer or unknown")
    receipt = {"schema": "o13-root-case-cost-v1", "index": index, "source_commit": SOURCE,
               "authority_sha256": authority_sha256, "adapter_launch_attempted": attempted,
               "adapter_exit_code": adapter_exit_code, "collector_exit_code": None,
               "raw": {name: None for name in ("outer", "result", "progress", "stdout_ack")},
               "outer_elapsed_seconds": None, "evidence_errors": [], "authority": False}
    if not attempted:
        if adapter_exit_code is not None:
            raise ValueError("NoLaunch cannot have an adapter exit")
        receipt.update(status="unstarted-no-launch", accounting=dict.fromkeys(FRAME_FIELDS, 0),
                       no_launch_scope="Retained live Root control flow did not enter Popen; not an independent OS absence proof")
        return receipt
    # Conservative terminal default; upgrade only with the complete stated proof.
    receipt.update(status="started-unverifiable", accounting={"charged_native_frames": CAP,
                   "observed_native_frames": None, "completed_native_frames": None,
                   "uncertain_native_frames_upper_bound": CAP})
    values = {}
    for name in receipt["raw"]:
        path = raw_paths.get(name)
        if path is None:
            continue
        try:
            reference, raw = read_raw(path, limit=16 * 1024 * 1024 if name == "progress" else 2 * 1024 * 1024)
            receipt["raw"][name], values[name] = reference, raw
        except (OSError, ValueError) as error:
            receipt["evidence_errors"].append({"raw": name, "type": type(error).__name__})
    try:
        outer = json.loads(values["outer"])
        if not isinstance(outer, dict):
            raise ValueError("Raw outer must be an object")
        receipt["collector_exit_code"] = outer.get("evaluator_exit_code")
        if receipt["collector_exit_code"] is not None and type(receipt["collector_exit_code"]) is not int:
            receipt["collector_exit_code"] = None
            raise ValueError("Collector exit must be integer or unknown")
        elapsed = outer.get("elapsed_seconds")
        if finite(elapsed) and elapsed >= 0:
            receipt["outer_elapsed_seconds"] = elapsed
        if (outer.get("known_process_group_empty") is not True or outer.get("remaining_live_process_group_members") != []
                or outer.get("identity", {}).get("source_commit") != SOURCE):
            raise ValueError("Known Collector closure/source not established")
        command = outer.get("command", [])
        if not isinstance(command, list) or command.count("--execute-case") != 1 or command[command.index("--execute-case") + 1] != str(index):
            raise ValueError("Raw Collector case identity differs")
        count, decisions, pending = progress_prefix(values["progress"])
        validate_leaf(index, SOURCE, count, decisions, pending, values.get("result"), values.get("stdout_ack"))
        # A present-but-unreadable result or ACK is not silently treated absent.
        if any(row["raw"] in ("result", "stdout_ack") for row in receipt["evidence_errors"]):
            raise ValueError("Retained optional leaf/ACK could not be checked")
        receipt.update(status="started-verified-prefix", accounting={"charged_native_frames": count + pending,
                       "observed_native_frames": count, "completed_native_frames": count,
                       "uncertain_native_frames_upper_bound": pending})
    except (KeyError, IndexError, AttributeError, TypeError, ValueError) as error:
        receipt["evidence_errors"].append({"phase": "prefix_reconciliation", "type": type(error).__name__})
    return receipt


def view_row(receipt, path, raw_sha256):
    return {"index": receipt["index"], "status": receipt["status"], "raw_root_path": str(path),
            "raw_root_sha256": raw_sha256, **receipt["accounting"], "outer_elapsed_seconds": receipt["outer_elapsed_seconds"]}
