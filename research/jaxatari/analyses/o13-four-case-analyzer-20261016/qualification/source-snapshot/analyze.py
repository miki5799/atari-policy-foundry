#!/usr/bin/env python3
"""Disabled by default. Read four explicitly listed O13 public cases, no imports of their code."""
import argparse
import collections
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import sys

CASES = ((0, 0, "original", 100001796), (1, 0, "bypass", 100001796),
         (2, 1, "bypass", 100001797), (3, 1, "original", 100001797))
FRAME_FIELDS = ("charged_native_frames", "observed_native_frames", "completed_native_frames",
                "uncertain_native_frames_upper_bound")
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_LINE_BYTES = 1024 * 1024


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def finite(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def uint(value, maximum=None):
    return type(value) is int and value >= 0 and (maximum is None or value <= maximum)


def pairs_object(items):
    out = {}
    for key, value in items:
        if key in out:
            raise ValueError("Duplicate JSON key: " + key)
        out[key] = value
    return out


def parse(raw):
    def reject(value):
        raise ValueError("Nonfinite JSON constant: " + value)
    def decimal(text):
        number = float(text)
        if not math.isfinite(number):
            raise ValueError("Nonfinite JSON number")
        return number
    return json.loads(raw, object_pairs_hook=pairs_object, parse_constant=reject, parse_float=decimal)


class Inputs:
    """One buffer per explicit pathname; hashing and parsing use those same bytes."""
    def __init__(self):
        self.buffers = {}
        self.inventory = []

    def read(self, path, role):
        if path is None:
            self.inventory.append({"role": role, "path": None, "status": "not_supplied"})
            return None
        if not isinstance(path, str) or not Path(path).is_absolute():
            raise ValueError("Explicit absolute input path required: " + role)
        if path not in self.buffers:
            try:
                with Path(path).open("rb") as stream:
                    raw = stream.read(MAX_FILE_BYTES + 1)
                if len(raw) > MAX_FILE_BYTES:
                    raise ValueError("Declared input exceeds 64MiB; no full-file hash claimed")
                self.buffers[path] = (raw, None)
            except (OSError, ValueError) as error:
                self.buffers[path] = (None, type(error).__name__ + ": " + str(error))
        raw, error = self.buffers[path]
        self.inventory.append({"role": role, "path": path,
                               "status": "read" if raw is not None else "unavailable",
                               "bytes": len(raw) if raw is not None else None,
                               "sha256": sha(raw) if raw is not None else None, "error": error})
        return raw

    def document(self, path, role):
        raw = self.read(path, role)
        if raw is None:
            return None, "not supplied or unreadable"
        try:
            document = parse(raw)
            if not isinstance(document, dict):
                raise ValueError("Expected JSON object")
            return document, None
        except (ValueError, UnicodeError) as error:
            return None, type(error).__name__ + ": " + str(error)


def object_of(observation, category):
    return next((o for o in observation["objects"] if o["category"] == category), None)


def value(observation, category):
    return object_of(observation, category)["value"]


def public_observation(observation, step):
    if not isinstance(observation, dict) or set(observation) != {"objects", "episode_step"}:
        raise ValueError("Unexpected public observation shape")
    if type(observation["episode_step"]) is not int or observation["episode_step"] != step:
        raise ValueError("Public episode-step order differs")
    fields = {"category", "x", "y", "width", "height", "hud", "orientation", "value"}
    if not isinstance(observation["objects"], list):
        raise ValueError("Public objects must be a list")
    for obj in observation["objects"]:
        if not isinstance(obj, dict) or set(obj) != fields or not isinstance(obj["category"], str) or type(obj["hud"]) is not bool:
            raise ValueError("Unexpected public object fields")
        if not all(finite(obj[k]) for k in ("x", "y", "width", "height")) or min(obj["width"], obj["height"]) < 0:
            raise ValueError("Invalid public BBox")
    for name in ("Lives", "OxygenBar", "CollectedDivers"):
        matches = [o for o in observation["objects"] if o["category"] == name]
        # The selected projection preserves signed public HUD scalars.
        if len(matches) != 1 or type(matches[0]["value"]) is not int or matches[0]["hud"] is not True:
            raise ValueError("Missing/ambiguous public HUD: " + name)


def read_trace(raw):
    out = {"initial": None, "rows": [], "errors": [], "confirmed_trace_frames": 0, "trace_reward": 0.0}
    if raw is None:
        out["errors"].append("Publictrace not supplied or unreadable")
        return out
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw), mode="rb") as stream:
            line = stream.readline(MAX_LINE_BYTES + 1)
            if not line or len(line) > MAX_LINE_BYTES:
                raise ValueError("Missing/oversized initial Public line")
            initial = parse(line)["initial_observation"]
            public_observation(initial, 0)
            out["initial"] = initial
            for index in range(4097):
                line = stream.readline(MAX_LINE_BYTES + 1)
                if not line:
                    break
                if len(line) > MAX_LINE_BYTES or index == 4096:
                    raise ValueError("Public trace exceeds fixed row/line boundary")
                row = parse(line)
                before, after, tr = row["observation_before"], row["observation_after"], row["transition"]
                public_observation(before, index); public_observation(after, index + 1)
                previous = out["rows"][-1]["observation_after"] if out["rows"] else initial
                if before != previous or not uint(row["action"], 17):
                    raise ValueError("Broken Public chain or invalid public action")
                if not uint(tr["native_frames"], 4) or tr["native_frames"] == 0 or not finite(tr["reward"]):
                    raise ValueError("Invalid returned transition accounting")
                if any(type(tr[k]) is not bool for k in ("terminated", "truncated")):
                    raise ValueError("Invalid public end flags")
                reason = "game_over" if tr["terminated"] else "decision_guard" if tr["truncated"] else None
                if tr["termination_reason"] != reason or (tr["terminated"] and tr["truncated"]):
                    raise ValueError("Public end classification contradicts flags")
                if out["rows"] and any(out["rows"][-1]["transition"][k] for k in ("terminated", "truncated")):
                    raise ValueError("Unexpected row after case endpoint")
                row["_jsonl_line_1based"] = index + 2
                row["_source_line_sha256"] = sha(line)
                out["rows"].append(row)
                out["confirmed_trace_frames"] += tr["native_frames"]
                out["trace_reward"] += tr["reward"]
    except (OSError, EOFError, ValueError, KeyError, TypeError, UnicodeError) as error:
        out["errors"].append(type(error).__name__ + ": " + str(error))
    return out


def activation_inputs(rows):
    """Independent finite source reconstruction; no policy execution or private calls."""
    surface, cache, last_lives = False, False, 3
    activations = []
    for index, row in enumerate(rows):
        before = row["observation_before"]
        player = object_of(before, "Player")
        if player is None:
            continue  # Original returns before its HUD/Lives/cache updates.
        lives, oxygen, carried = (value(before, name) for name in ("Lives", "OxygenBar", "CollectedDivers"))
        if lives != last_lives:
            surface, cache = False, False
        last_lives = lives
        if carried == 6 or (oxygen < 10 and player["y"] > 46):
            surface = True
        if player["y"] <= 46 and oxygen >= 63:
            surface = False
        if not surface or player["y"] <= 46:
            cache = False
        if surface and not cache and player["y"] > 46:
            cache = True
            activations.append({"input_index": index, "jsonl_line_1based": row["_jsonl_line_1based"],
                                "source_line_sha256": row["_source_line_sha256"],
                                "x": player["x"], "y": player["y"], "oxygen": oxygen, "carried": carried,
                                "six_divers_trigger": carried == 6, "low_oxygen_trigger": oxygen < 10,
                                "patrol_at_activation": object_of(before, "SurfaceSubmarine") is not None})
    return activations


def public_windows(trace, censor_reason):
    rows = trace["rows"]
    events = []
    for activation in activation_inputs(rows):
        start = activation["input_index"]
        event = {**activation, "transitions": 0, "outcome": "right_censored", "censor": censor_reason,
                 "player_absent_samples": 0, "player_hidden_x0_samples": 0,
                 "refill_samples": 0, "patrol_absent_refill_samples": 0,
                 "visible_refill_pairs": 0, "minimum_public_patrol_gap": None,
                 "life_increase_transitions": []}
        for index in range(start, min(start + 256, len(rows))):
            row = rows[index]
            before, after = row["observation_before"], row["observation_after"]
            player, patrol = object_of(after, "Player"), object_of(after, "SurfaceSubmarine")
            event["transitions"] += 1
            event["end_transition_index"] = index
            event["end_after_index"] = index + 1
            event["end_source_line_sha256"] = row["_source_line_sha256"]
            old, new = value(before, "Lives"), value(after, "Lives")
            if new > old:
                event["life_increase_transitions"].append(index)
            if player is None:
                event["player_absent_samples"] += 1
            elif player["x"] == 0:
                event["player_hidden_x0_samples"] += 1
            if player is not None and player["y"] <= 46:
                event["refill_samples"] += 1
                if patrol is None:
                    event["patrol_absent_refill_samples"] += 1
                else:
                    gap = max(0, patrol["x"] - (player["x"] + player["width"]),
                              player["x"] - (patrol["x"] + patrol["width"]))
                    event["visible_refill_pairs"] += 1
                    prior = event["minimum_public_patrol_gap"]
                    event["minimum_public_patrol_gap"] = gap if prior is None else min(prior, gap)
            if new < old:
                event.update(outcome="life_loss", censor=None, life_loss=old - new)
                break
            if player is not None and player["y"] <= 46 and value(after, "OxygenBar") >= 63 and value(after, "CollectedDivers") == 0:
                event.update(outcome="refill_success", censor=None)
                break
            if event["transitions"] == 256:
                event.update(outcome="window_expired", censor=None)
                break
            if row["transition"]["terminated"] or row["transition"]["truncated"]:
                event["censor"] = row["transition"]["termination_reason"]
                break
        previous = [e for e in events if e["end_transition_index"] >= start]
        event["overlapping_previous_activation_indices"] = [e["input_index"] for e in previous]
        event["overlap_group"] = previous[0]["overlap_group"] if previous else max((e["overlap_group"] for e in events), default=-1) + 1
        events.append(event)
    return events


def result_summary(document, expected, expected_source):
    fields = ("gameplay_status", "technical_status", "cleanup_status", "reporting_status", "worker_closure",
              "observed_prefix_return", "bounded_return", "episode_end", "confirmed_native_frames", "decisions",
              "uncertain_native_frames_upper_bound", "pending_effect", "primary_error", "extra_errors", "verification")
    out = {name: document.get(name) if document else None for name in fields}
    reasons = []
    if document is None:
        reasons.append("missing/unreadable result")
    else:
        if any(type(document.get(k)) is not type(v) or document.get(k) != v for k, v in expected.items()):
            reasons.append("fixed case identity differs")
        verification = document.get("verification")
        if document.get("contract_id") != "seaquest-return-skill-v1" or not isinstance(verification, dict) or verification.get("source_commit") != expected_source:
            reasons.append("contract/source identity differs")
        if not uint(out["confirmed_native_frames"], 16384) or not uint(out["decisions"], 4096) or not uint(out["uncertain_native_frames_upper_bound"], 4):
            reasons.append("invalid leaf cost/decision accounting")
        if document.get("gameplay_status") != "completed" or document.get("return_eligible") is not True or not finite(out["bounded_return"]):
            reasons.append("no confirmed finite eligible complete return")
        if not finite(out["observed_prefix_return"]) or out["bounded_return"] != out["observed_prefix_return"]:
            reasons.append("complete return differs from confirmed observed prefix return")
        if out["episode_end"] not in ("game_over", "decision_guard"):
            reasons.append("no declared complete endpoint")
        if uint(out["confirmed_native_frames"]) and uint(out["decisions"]) and not (0 < out["decisions"] <= out["confirmed_native_frames"] <= 4 * out["decisions"]):
            reasons.append("complete return lacks consistent positive native effects")
        if out["episode_end"] == "decision_guard" and (out["confirmed_native_frames"] != 16384 or out["decisions"] != 4096):
            reasons.append("short horizon prefix")
        if document.get("return_eligible") is True and (out["pending_effect"] is not None or out["uncertain_native_frames_upper_bound"] != 0):
            reasons.append("complete return has pending native effect")
    out.update(eligible_complete_return=not reasons, ineligibility_reasons=reasons)
    return out


def first_differences(original, bypass):
    a, b = original["trace"], bypass["trace"]
    ar, br = a["rows"], b["rows"]
    ap = ([a["initial"]] + [r["observation_after"] for r in ar]) if a["initial"] is not None else []
    bp = ([b["initial"]] + [r["observation_after"] for r in br]) if b["initial"] is not None else []
    public = next((i for i, (x, y) in enumerate(zip(ap, bp)) if x != y), None)
    action = next((i for i, (x, y) in enumerate(zip(ar, br)) if x["action"] != y["action"]), None)
    return {"initial_public_equal": ap[0] == bp[0] if ap and bp else None,
            "first_public_difference_observation_index": public,
            "first_action_difference_transition_index": action,
            "different_actions": {"original": ar[action]["action"], "bypass": br[action]["action"]} if action is not None else None,
            "first_action_has_shared_public_prefix": (public is None or public > action) if action is not None else None,
            "common_recorded_transition_count": min(len(ar), len(br)),
            "original_recorded_transitions": len(ar), "bypass_recorded_transitions": len(br),
            "scope": "Equal finite recorded prefixes are not whole-trajectory identity; later events are own trajectories"}


def raw_reference(reference, role, inputs, issues):
    if reference is None:
        return None
    try:
        if not isinstance(reference, dict) or set(reference) != {"path", "sha256", "bytes"} or not uint(reference["bytes"], MAX_FILE_BYTES):
            raise ValueError("Invalid exact Raw reference")
        raw = inputs.read(reference["path"], role)
        if raw is None or len(raw) != reference["bytes"] or sha(raw) != reference["sha256"]:
            raise ValueError("Raw reference bytes/size/hash differ")
        return raw
    except (ValueError, KeyError) as error:
        issues.append(role + ": " + str(error))
        return None


def progress_prefix(raw):
    """Finite declared47d JSONL chronology; no collector import or step execution."""
    if raw is None or (raw and not raw.endswith(b"\n")):
        raise ValueError("Missing or non-newline-terminated progress")
    confirmed, decisions, pending, ended, prefix_return = 0, 0, False, False, 0.0
    for line in raw.splitlines():
        row = parse(line)
        if not isinstance(row, dict) or ended:
            raise ValueError("Invalid progress object or data after endpoint")
        if not pending:
            expected = {"phase", "decision", "action", "confirmed_frames_before", "maximum_additional_native_frames"}
            if set(row) != expected or row["phase"] != "before_step" or type(row["decision"]) is not int or row["decision"] != decisions or decisions >= 4096:
                raise ValueError("Missing alternating ordered before_step")
            if not uint(row["action"], 17) or type(row["confirmed_frames_before"]) is not int or row["confirmed_frames_before"] != confirmed or type(row["maximum_additional_native_frames"]) is not int or row["maximum_additional_native_frames"] != 4 or confirmed + 4 > 16384:
                raise ValueError("Invalid admitted repeat accounting")
            pending = True
        else:
            expected = {"phase", "decision", "confirmed_native_frames", "episode_end", "observed_prefix_return"}
            if set(row) != expected or row["phase"] != "after_step" or type(row["decision"]) is not int or row["decision"] != decisions:
                raise ValueError("Missing matching ordered after_step")
            count = row["confirmed_native_frames"]
            if not uint(count, 16384) or not 1 <= count - confirmed <= 4 or not finite(row["observed_prefix_return"]) or row["episode_end"] not in (None, "game_over", "decision_guard"):
                raise ValueError("Invalid confirmed progress accounting")
            confirmed, decisions, pending = count, decisions + 1, False
            prefix_return = row["observed_prefix_return"]
            ended = row["episode_end"] is not None
            if row["episode_end"] == "decision_guard" and (confirmed != 16384 or decisions != 4096):
                raise ValueError("Short guard in progress")
    return {"confirmed": confirmed, "decisions": decisions, "pending_upper": 4 if pending else 0,
            "observed_prefix_return": prefix_return}


def recompute_case_cost(receipt, index, source, inputs):
    """Check the small Root-reported control-flow model, never grant authority."""
    issues, errors, accounting_verified = [], [], True
    if (not isinstance(receipt, dict) or receipt.get("schema") != "o13-root-case-cost-v1"
            or type(receipt.get("index")) is not int or receipt["index"] != index or receipt.get("source_commit") != source):
        raise ValueError("Cost receipt schema/index/Leafsource differs")
    status = receipt.get("status")
    if status not in ("unstarted-no-launch", "started-verified-prefix", "started-unverifiable"):
        raise ValueError("Unknown cost receipt state")
    raw_refs = receipt.get("raw")
    if not isinstance(raw_refs, dict) or set(raw_refs) != {"outer", "result", "progress", "stdout_ack"}:
        raise ValueError("Exact four Raw cost roles required")
    evidence_errors = receipt.get("evidence_errors", [])
    if not isinstance(evidence_errors, list):
        raise ValueError("Root evidence_errors must be a list")
    raw = {name: raw_reference(ref, "case" + str(index) + "-cost-" + name, inputs, issues) for name, ref in raw_refs.items()}
    docs = {}
    for name in ("outer", "result", "stdout_ack"):
        if raw[name] is not None and not (name == "stdout_ack" and raw[name] == b""):
            try:
                document = parse(raw[name])
                if not isinstance(document, dict):
                    raise ValueError("Expected single JSON object")
                docs[name] = document
            except (ValueError, UnicodeError) as error:
                issues.append(name + ": " + str(error))
    outer = docs.get("outer", {})
    elapsed = outer.get("elapsed_seconds")
    elapsed = elapsed if finite(elapsed) and elapsed >= 0 else None
    duration_verified = receipt.get("outer_elapsed_seconds") == elapsed and type(receipt.get("outer_elapsed_seconds")) is not bool
    if not duration_verified:
        errors.append("Cost receipt duration differs from raw Outer")
    for name in ("adapter_exit_code", "collector_exit_code"):
        if receipt.get(name) is not None and type(receipt[name]) is not int:
            errors.append("Invalid distinct exit-code dimension: " + name)
    if "outer" in docs and (type(outer.get("evaluator_exit_code")) is not type(receipt.get("collector_exit_code")) or outer.get("evaluator_exit_code") != receipt.get("collector_exit_code")):
        issues.append("Collector exit differs from raw Outer; adapter exit is a separate dimension")
    derived = dict.fromkeys(FRAME_FIELDS)
    prefix = None
    if status == "unstarted-no-launch":
        if receipt.get("adapter_launch_attempted") is not False or any(ref is not None for ref in raw_refs.values()) or receipt.get("adapter_exit_code") is not None or receipt.get("collector_exit_code") is not None:
            errors.append("NoLaunch Root control-flow declaration contradicts launched/Raw facts")
            accounting_verified = False
        derived = dict.fromkeys(FRAME_FIELDS, 0)
    else:
        if receipt.get("adapter_launch_attempted") is not True:
            errors.append("Started state lacks Root-reported launch attempt")
            accounting_verified = False
        try:
            prefix = progress_prefix(raw["progress"])
        except (ValueError, UnicodeError, KeyError, TypeError) as error:
            issues.append("Progress: " + str(error))
        if outer.get("known_process_group_empty") is not True:
            issues.append("No known process-group closure in raw Outer")
        identity, command = outer.get("identity"), outer.get("command")
        if (outer.get("remaining_live_process_group_members") != [] or not isinstance(identity, dict)
                or identity.get("source_commit") != source):
            issues.append("Raw Outer remaining-members/Leafsource proof differs")
        if not isinstance(command, list) or command.count("--execute-case") != 1:
            issues.append("Raw Outer lacks exact Collector case invocation")
        elif command.index("--execute-case") + 1 >= len(command) or command[command.index("--execute-case") + 1] != str(index):
            issues.append("Raw Outer invokes another Collector case")
        if any(isinstance(e, dict) and e.get("raw") in ("result", "stdout_ack") for e in evidence_errors):
            issues.append("Root reports present-but-unreadable optional Leaf/ACK")
        leaf = docs.get("result")
        if raw_refs["result"] is not None and leaf is None:
            issues.append("Declared Leaf result not parseable")
        if leaf is not None and prefix is not None:
            expected_case = CASES[index]
            expected = dict(zip(("index", "pair", "mode", "seed"), expected_case))
            verification = leaf.get("verification")
            if (any(type(leaf.get(k)) is not type(v) or leaf.get(k) != v for k, v in expected.items())
                    or leaf.get("contract_id") != "seaquest-return-skill-v1" or not isinstance(verification, dict) or verification.get("source_commit") != source
                    or type(leaf.get("confirmed_native_frames")) is not int or leaf["confirmed_native_frames"] != prefix["confirmed"]
                    or type(leaf.get("decisions")) is not int or leaf["decisions"] != prefix["decisions"]
                    or type(leaf.get("uncertain_native_frames_upper_bound")) is not int or leaf["uncertain_native_frames_upper_bound"] != prefix["pending_upper"]
                    or (leaf.get("pending_effect") is not None) != bool(prefix["pending_upper"])):
                issues.append("Leaf result contradicts strict progress identity/accounting")
        ack = docs.get("stdout_ack")
        if raw["stdout_ack"] not in (None, b""):
            if ack is None or leaf is None or ack.get("leaf_result_write_acknowledged") is not True or ack.get("result_sha256") != sha(raw["result"]):
                issues.append("Collector stdout ACK does not bind Leaf result bytes")
            elif any(ack.get(k) != v or type(ack.get(k)) is not type(v) for k, v in leaf.items() if k != "reporting_status"):
                issues.append("Collector stdout ACK identity/accounting differs")
        if status == "started-verified-prefix" and not issues:
            confirmed, pending = prefix["confirmed"], prefix["pending_upper"]
            derived = {"charged_native_frames": confirmed + pending, "observed_native_frames": confirmed,
                       "completed_native_frames": confirmed, "uncertain_native_frames_upper_bound": pending}
        else:
            derived = {"charged_native_frames": 16384, "observed_native_frames": None,
                       "completed_native_frames": None, "uncertain_native_frames_upper_bound": 16384}
            if status == "started-verified-prefix":
                errors.append("Verified-prefix receipt lacks required Raw chronology/closure/consistency")
                accounting_verified = False
    accounting = receipt.get("accounting")
    if not isinstance(accounting, dict) or set(accounting) != set(FRAME_FIELDS):
        errors.append("Exact accounting fields missing")
        accounting_verified = False
    elif any(type(accounting[k]) is not type(derived[k]) or accounting[k] != derived[k] for k in FRAME_FIELDS):
        errors.append("Root receipt accounting differs from independent declared-rule derivation")
        accounting_verified = False
    return {"derived_accounting": derived, "derived_outer_elapsed_seconds": elapsed, "prefix": prefix,
            "issues": issues, "errors": errors, "receipt_status": status,
            "accounting_verified": accounting_verified, "outer_duration_verified": duration_verified,
            "empty_stdout_is_no_ack": raw["stdout_ack"] == b"",
            "adapter_exit_code": receipt.get("adapter_exit_code"), "collector_exit_code": receipt.get("collector_exit_code"),
            "raw_outer_fields": {k: outer.get(k) for k in ("evaluator_exit_code", "known_process_group_empty", "deadline_reached", "elapsed_seconds")},
            "scope": "Checks bytes and declared Root control-flow rule; NoLaunch/ownership/authority are not independently proved"}


def root_costs(document, inputs, source):
    if document is None or document.get("schema") != "o13-root-operation-costs-v1" or not isinstance(document.get("status"), str) or not isinstance(document.get("cases"), list):
        raise ValueError("Explicit Root operation-cost readback v1 required")
    indexed = {}
    for slot in document["cases"]:
        if not isinstance(slot, dict):
            raise ValueError("Root cost slot must be an object")
        index = slot.get("index")
        if not uint(index, 3) or index in indexed or not isinstance(slot.get("status"), str):
            raise ValueError("Duplicate/invalid Root cost slot/status")
        indexed[index] = slot
    if set(indexed) != set(range(4)):
        raise ValueError("Root cost readback must retain all four planned slots")
    out = []
    for index in range(4):
        slot = indexed[index]
        row = {"index": index, "status": slot["status"], "errors": []}
        raw = inputs.read(slot.get("raw_root_path"), "case" + str(index) + "-raw-root")
        bound = raw is not None and sha(raw) == slot.get("raw_root_sha256")
        row["raw_root_bound"] = bound
        if not bound:
            row["errors"].append("Raw Root record absent or hash differs; reported costs unverified")
        for field in FRAME_FIELDS + ("outer_elapsed_seconds",):
            number = slot.get(field)
            valid = number is None or (uint(number, 16384) if field in FRAME_FIELDS else finite(number) and number >= 0)
            if not valid:
                row["errors"].append("Invalid cost dimension: " + field)
            row[field] = number if valid and bound else None
        row["declared_readback"] = slot
        if bound:
            try:
                receipt = parse(raw)
                derivation = recompute_case_cost(receipt, index, source, inputs)
                row["derivation"] = derivation
                row["errors"].extend(derivation["errors"])
                status_differs = slot["status"] != derivation["receipt_status"]
                if status_differs:
                    row["errors"].append("Cost view status differs from bound case receipt")
                for field in FRAME_FIELDS + ("outer_elapsed_seconds",):
                    expected = derivation["derived_outer_elapsed_seconds"] if field == "outer_elapsed_seconds" else derivation["derived_accounting"][field]
                    same = (finite(row[field]) and finite(expected) and math.isclose(row[field], expected, rel_tol=1e-9, abs_tol=1e-9)) if field == "outer_elapsed_seconds" and expected is not None else type(row[field]) is type(expected) and row[field] == expected
                    if not same:
                        row["errors"].append("Cost view differs from independent receipt derivation: " + field)
                        row[field] = None
                if not derivation["accounting_verified"] or status_differs:
                    for field in FRAME_FIELDS:
                        row[field] = None
                if not derivation["outer_duration_verified"]:
                    row["outer_elapsed_seconds"] = None
            except (ValueError, AttributeError, UnicodeError) as error:
                row["errors"].append("Raw Root parse: " + str(error))
                for field in FRAME_FIELDS + ("outer_elapsed_seconds",):
                    row[field] = None
        if all(row[field] is not None for field in FRAME_FIELDS):
            if not row["completed_native_frames"] <= row["observed_native_frames"] <= row["charged_native_frames"]:
                row["errors"].append("Root cost dimensions contradict charged/observed/completed order")
                for field in FRAME_FIELDS:
                    row[field] = None
        out.append(row)
    series = {"status": "not_supplied", "outer_elapsed_seconds": None}
    if document.get("series") is not None:
        declared = document["series"]
        if not isinstance(declared, dict) or not isinstance(declared.get("status"), str):
            raise ValueError("Series cost readback must have explicit status")
        raw = inputs.read(declared.get("raw_root_path"), "series-raw-root")
        bound = raw is not None and sha(raw) == declared.get("raw_root_sha256")
        seconds = declared.get("outer_elapsed_seconds")
        series = {"status": declared.get("status"), "raw_root_bound": bound, "errors": [],
                  "outer_elapsed_seconds": seconds if bound and finite(seconds) and seconds >= 0 else None,
                  "declared_readback": declared}
        if bound:
            try:
                root = parse(raw)
                elapsed = root.get("elapsed_seconds")
                if not finite(elapsed) or series["outer_elapsed_seconds"] is None or not math.isclose(elapsed, series["outer_elapsed_seconds"], rel_tol=1e-9, abs_tol=1e-9):
                    raise ValueError("Series duration disagrees with raw elapsed_seconds")
            except (ValueError, AttributeError, UnicodeError) as error:
                series["errors"].append(str(error))
                series["outer_elapsed_seconds"] = None
    sums = {}
    for field in FRAME_FIELDS + ("outer_elapsed_seconds",):
        known = [r[field] for r in out if r[field] is not None]
        sums[field] = {"complete_sum": sum(known) if len(known) == 4 else None,
                       "known_partial_sum": sum(known), "known_slot_n": len(known),
                       "unknown_slot_ids": [r["index"] for r in out if r[field] is None]}
    return {"status": document.get("status"), "cases": out, "case_sums": sums, "series": series,
            "scope": "Independent declared-rule derivation from bound receipts/Raw progress, not Root control-flow/ownership/authority proof or causal skill CPU estimate; unknown is not zero"}


def analyze(spec, inputs):
    if spec.get("schema") != "o13-four-case-analysis-inputs-v1" or not isinstance(spec.get("cases"), list):
        raise ValueError("Explicit four-case analysis input inventory required")
    source = spec.get("expected_execution_source")
    if not isinstance(source, str) or len(source) != 40 or any(c not in "0123456789abcdef" for c in source):
        raise ValueError("Pinned actual execution source required")
    slots = {}
    for slot in spec["cases"]:
        if not isinstance(slot, dict):
            raise ValueError("Case input slot must be an object")
        index = slot.get("index")
        if not uint(index, 3) or index in slots:
            raise ValueError("Duplicate/unknown fixed case slot")
        slots[index] = slot
    if set(slots) != set(range(4)):
        raise ValueError("All four planned slots required, paths nullable for missing data")
    # Optional public metadata identities only; no Runtime/State import or authority check.
    for name in ("binding_path", "reservation_path", "runtime_freeze_path"):
        if name in spec:
            inputs.read(spec[name], name)
    cases = []
    for index, pair, mode, seed in CASES:
        expected = {"index": index, "pair": pair, "mode": mode, "seed": seed}
        result, error = inputs.document(slots[index].get("result_path"), "case" + str(index) + "-result")
        summary = result_summary(result, expected, source)
        trace = read_trace(inputs.read(slots[index].get("public_trace_path"), "case" + str(index) + "-public-trace"))
        warnings = [error] if error else []
        if uint(summary["confirmed_native_frames"]) and trace["confirmed_trace_frames"] > summary["confirmed_native_frames"]:
            warnings.append("Trace contains more confirmed frames than result")
            summary["eligible_complete_return"] = False
            summary["ineligibility_reasons"].append("contradictory trace/result accounting")
        if uint(summary["decisions"]) and len(trace["rows"]) > summary["decisions"]:
            summary["eligible_complete_return"] = False
            summary["ineligibility_reasons"].append("validated trace has more decisions than result")
        if trace["rows"] and trace["rows"][-1]["transition"]["termination_reason"] is not None:
            if len(trace["rows"]) != summary["decisions"] or trace["rows"][-1]["transition"]["termination_reason"] != summary["episode_end"]:
                summary["eligible_complete_return"] = False
                summary["ineligibility_reasons"].append("actual public endpoint contradicts result decisions/end")
        if trace["rows"] and not trace["errors"] and len(trace["rows"]) == summary["decisions"]:
            if trace["confirmed_trace_frames"] != summary["confirmed_native_frames"]:
                summary["eligible_complete_return"] = False
                summary["ineligibility_reasons"].append("complete trace/result frame counts contradict")
            final_end = trace["rows"][-1]["transition"]["termination_reason"]
            if summary["eligible_complete_return"] and final_end != summary["episode_end"]:
                summary["eligible_complete_return"] = False
                summary["ineligibility_reasons"].append("complete trace/result endpoints contradict")
            if finite(summary["observed_prefix_return"]) and not math.isclose(trace["trace_reward"], summary["observed_prefix_return"], rel_tol=1e-12, abs_tol=1e-9):
                warnings.append("Complete trace reward differs from stored observed prefix return")
                summary["eligible_complete_return"] = False
                summary["ineligibility_reasons"].append("complete trace/result rewards contradict")
        public_incomplete = bool(trace["errors"]) or (uint(summary["decisions"]) and len(trace["rows"]) < summary["decisions"])
        if public_incomplete and not trace["errors"]:
            warnings.append("Public rows end before leaf confirmed decisions; no missing after-state imputation")
        events = public_windows(trace, "incomplete_public_evidence" if public_incomplete else summary["episode_end"] or "technical_interruption")
        reach = {"reconstructed_activation_n": len(events), "six_divers_trigger_n": sum(e["six_divers_trigger"] for e in events),
                 "low_oxygen_trigger_n": sum(e["low_oxygen_trigger"] for e in events),
                 "both_triggers_n": sum(e["six_divers_trigger"] and e["low_oxygen_trigger"] for e in events),
                 "patrol_present_at_activation_n": sum(e["patrol_at_activation"] for e in events),
                 "overlap_group_n": len({e["overlap_group"] for e in events}),
                 "outcomes": dict(collections.Counter(e["outcome"] for e in events)),
                 "scope": "Reach on recorded own trajectory; groups/events are not independent replications"}
        cases.append({**expected, "result": summary, "trace": trace, "public_windows": events, "reach": reach, "warnings": warnings})
    pairs = []
    for pair in range(2):
        members = [c for c in cases if c["pair"] == pair]
        by_mode = {c["mode"]: c for c in members}
        complete = all(c["result"]["eligible_complete_return"] for c in members)
        delta = by_mode["original"]["result"]["bounded_return"] - by_mode["bypass"]["result"]["bounded_return"] if complete else None
        pairs.append({"pair": pair, "complete": complete, "original_minus_bypass": delta,
                      "differences": first_differences(by_mode["original"], by_mode["bypass"])})
    cost_document, cost_error = inputs.document(spec.get("root_costs_path"), "root-cost-readback")
    if cost_error:
        raise ValueError("Explicit Root cost readback unavailable: " + cost_error)
    costs = root_costs(cost_document, inputs, source)
    for case, cost in zip(cases, costs["cases"]):
        observed = cost["observed_native_frames"]
        if observed is not None and uint(case["result"]["confirmed_native_frames"]) and observed != case["result"]["confirmed_native_frames"]:
            case["warnings"].append("Root observed count differs from leaf confirmed count; retain both dimensions")
    return {"schema": "o13-four-case-analysis-v1", "cases": cases, "pairs": pairs,
            "expected_case_n": 4, "eligible_case_n": sum(c["result"]["eligible_complete_return"] for c in cases),
            "expected_pair_n": 2, "complete_pair_n": sum(p["complete"] for p in pairs),
            "mean_paired_delta": sum(p["original_minus_bypass"] for p in pairs) / 2 if all(p["complete"] for p in pairs) else None,
            "costs": costs, "raw_inventory": inputs.inventory,
            "limitations": ["Two seen development starts; no independent learner replication", "Own trajectories after divergence; reconstructed activations are not private calls", "Null/negative/inactive findings allowed; no seed/horizon/selection change", "Total operating costs, not causal skill CPU time; no Root authority or O13 closure proved"]}


def text_value(value):
    return "N/A" if value is None else str(value).replace("|", "/").replace("\n", " ")


def tables(report):
    lines = ["# O13: vier feste Fälle", "", "| Index | Arm/Start | Gameplay/Technik | Return eligible | voller Return | Präfixreturn | Frames/pending≤ | Ende |", "|---:|---|---|---|---:|---:|---|---|"]
    events = ["# Öffentliche eigene Trajektorien", "", "Rekonstruierte Fenster, keine privaten Calls oder unabhängigen Eventreplikationen.", "", "| Fall | Input/JSONL-Zeile | Trigger6/O2 | Patrol bei Start | Fenster | Outcome/Zensur | Refill sichtb./abwes. | minGap | Player fehlt/x0 |", "|---:|---|---|---|---:|---|---|---:|---|"]
    case_notes = []
    for case in report["cases"]:
        r = case["result"]
        lines.append("| " + " | ".join(map(text_value, (case["index"], case["mode"] + "/" + str(case["seed"]), str(r["gameplay_status"]) + "/" + str(r["technical_status"]), r["eligible_complete_return"], r["bounded_return"], r["observed_prefix_return"], str(r["confirmed_native_frames"]) + "/" + str(r["uncertain_native_frames_upper_bound"]), r["episode_end"]))) + " |")
        case_notes.extend(("", "Fall " + str(case["index"]) + ": " + json.dumps(case["reach"], sort_keys=True) + ". Publicfehler: " + json.dumps(case["trace"]["errors"]) + "."))
        for e in case["public_windows"]:
            cells = (case["index"], str(e["input_index"]) + "/" + str(e["jsonl_line_1based"]), str(int(e["six_divers_trigger"])) + "/" + str(int(e["low_oxygen_trigger"])), e["patrol_at_activation"], e["transitions"], e["outcome"] + "/" + str(e["censor"]), str(e["visible_refill_pairs"]) + "/" + str(e["patrol_absent_refill_samples"]), e["minimum_public_patrol_gap"], str(e["player_absent_samples"]) + "/" + str(e["player_hidden_x0_samples"]))
            events.append("| " + " | ".join(map(text_value, cells)) + " |")
    lines.extend(case_notes)
    lines.extend(("", "| Paar | vollständig | original − bypass | erste Aktionsdiff | erste Publicdiff |", "|---:|---|---:|---:|---:|"))
    for pair in report["pairs"]:
        diff = pair["differences"]
        lines.append("| " + " | ".join(map(text_value, (pair["pair"], pair["complete"], pair["original_minus_bypass"], diff["first_action_difference_transition_index"], diff["first_public_difference_observation_index"]))) + " |")
    lines.extend(("", "Vollständige Paare: " + str(report["complete_pair_n"]) + "/2; primärer Paardeltamittelwert: " + text_value(report["mean_paired_delta"]) + ".", "", "| Fall | Rootstatus | charged | observed | completed | uncertain≤ | äußere Sekunden |", "|---:|---|---:|---:|---:|---:|---:|"))
    for row in report["costs"]["cases"]:
        lines.append("| " + " | ".join(map(text_value, (row["index"], row["status"], *(row[k] for k in FRAME_FIELDS), row["outer_elapsed_seconds"]))) + " |")
    lines.extend(("", "Tatsächliche Serien-Outerzeit: " + text_value(report["costs"]["series"]["outer_elapsed_seconds"]) + "; Falldauern separat, keine Skill-CPU-Kausalität.", "", "Unbekannte Werte bleiben N/A, bekannte Teilsummen stehen nur im JSON ausdrücklich als Teilsumme. Alle vier geplanten Slots bleiben sichtbar."))
    return "\n".join(lines) + "\n", "\n".join(events) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analyze", action="store_true")
    parser.add_argument("--inputs", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.analyze:
        print(json.dumps({"status": "disabled-analysis-source", "files_read": 0, "native_frames": 0}))
        return
    if args.inputs is None or args.output is None or not args.inputs.is_absolute() or not args.output.is_absolute():
        parser.error("Explicit absolute --inputs and absent --output required")
    if args.output.exists():
        raise FileExistsError("Retained analysis output already exists; no overwrite")
    inputs = Inputs()
    spec, error = inputs.document(str(args.inputs), "input-inventory")
    if error:
        raise ValueError(error)
    report = analyze(spec, inputs)
    report["analyzer_source_sha256"] = sha(Path(__file__).read_bytes())
    report["metadata_interpreter"] = {"version": sys.version, "executable": sys.executable}
    summary, windows = tables(report)
    # Preserve compact analysis facts, not a second full copy of all Public rows.
    for case in report["cases"]:
        case["trace"]["recorded_transition_n"] = len(case["trace"].pop("rows"))
        case["trace"].pop("initial")
    args.output.mkdir(parents=True, exist_ok=False)
    outputs = {"ANALYSIS.json": json.dumps(report, indent=2, allow_nan=False) + "\n", "TABLES.md": summary, "PUBLIC_WINDOWS.md": windows}
    manifest = {"schema": "o13-four-case-analysis-output-v1", "files": {}}
    for name, text in outputs.items():
        raw = text.encode()
        with (args.output / name).open("xb") as stream:
            stream.write(raw)
        manifest["files"][name] = {"bytes": len(raw), "sha256": sha(raw)}
    with (args.output / "MANIFEST.json").open("x") as stream:
        json.dump(manifest, stream, indent=2); stream.write("\n")
    print(json.dumps({"status": "read-only-four-case-analysis", "complete_pairs": report["complete_pair_n"], "native_frames_executed": 0}))


if __name__ == "__main__":
    main()
