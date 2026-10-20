"""Pure current S/R K4 study data rules; no evaluator, launcher, or isolation boundary."""

import hashlib
import math


SCHEMA_VERSION = 1
ATTEMPT_STATUSES = {"not_started", "completed", "aborted"}
POLICY_STATUSES = {
    "not_submitted", "not_checked", "valid", "syntax_error", "interface_error"
}
PANEL_STATUSES = {"not_evaluated", "incomplete", "complete", "technical_error"}


class SchemaError(ValueError):
    """Malformed input or broken candidate/measurement identity binding."""


def _require(condition, message):
    if not condition:
        raise SchemaError(message)


def _positive_int(value, name):
    _require(type(value) is int and value > 0, name + " must be a positive integer")


def candidate_sha(code):
    """Hash exactly the UTF-8 source text, without executing or normalizing it."""
    _require(type(code) is str, "code must be text")
    try:
        return hashlib.sha256(code.encode("utf-8")).hexdigest()
    except UnicodeEncodeError as error:
        raise SchemaError("code must be UTF-8 encodable") from error


def new_slots(k):
    """Create an explicit K-slot inventory; never refill failures with successes."""
    _positive_int(k, "k")
    return [
        {"slot": index, "attempt_status": "not_started",
         "policy_status": "not_submitted", "code": None, "candidate_sha": None}
        for index in range(1, k + 1)
    ]


def _records(k, records):
    _positive_int(k, "k")
    _require(type(records) is list and len(records) == k,
             "records must retain exactly k slots, including failures and unstarted slots")
    indexed = {}
    for record in records:
        _require(type(record) is dict, "slot record must be an object")
        _require({"slot", "attempt_status", "policy_status", "code", "candidate_sha"}
                 <= record.keys(), "missing slot fields")
        slot = record["slot"]
        _positive_int(slot, "slot")
        _require(slot <= k and slot not in indexed, "duplicate or out-of-range slot")
        attempt, policy = record["attempt_status"], record["policy_status"]
        _require(type(attempt) is str and attempt in ATTEMPT_STATUSES,
                 "unknown attempt_status")
        _require(type(policy) is str and policy in POLICY_STATUSES,
                 "unknown policy_status")
        code, digest = record["code"], record["candidate_sha"]
        if code is None:
            _require(digest is None and policy == "not_submitted",
                     "absent code requires absent hash and not_submitted status")
        else:
            _require(type(digest) is str and digest == candidate_sha(code),
                     "candidate_sha does not bind exact code")
            _require(policy != "not_submitted", "submitted code needs policy status")
        if attempt == "not_started":
            _require(code is None and record.get("a_panel") is None
                     and record.get("v_panel") is None,
                     "not_started slot cannot contain code or evaluations")
        indexed[slot] = record
    return [indexed[index] for index in range(1, k + 1)]


def _episode_ids(episode_ids):
    _require(type(episode_ids) in (list, tuple) and len(episode_ids) > 0,
             "expected episode IDs must be a nonempty list or tuple")
    _require(all(type(item) is str and item for item in episode_ids),
             "expected episode IDs must be nonempty strings")
    _require(len(set(episode_ids)) == len(episode_ids), "duplicate expected episode ID")
    return set(episode_ids)


def _panel_summary(panel, digest, expected_ids):
    """Only a complete valid externally specified roster has a numeric mean."""
    if panel is None:
        return {"status": "not_evaluated"}
    _require(type(panel) is dict, "panel must be an object or null")
    _require(panel.get("candidate_sha") == digest,
             "panel candidate_sha does not match candidate")
    status = panel.get("status")
    _require(type(status) is str and status in PANEL_STATUSES, "unknown panel status")
    results = panel.get("results")
    _require(type(results) is list, "panel results must be a list")
    seen, values, technical_error = set(), [], status == "technical_error"
    for result in results:
        _require(type(result) is dict, "episode result must be an object")
        episode_id = result.get("episode_id")
        _require(type(episode_id) is str and episode_id in expected_ids
                 and episode_id not in seen, "unexpected or duplicate episode ID")
        seen.add(episode_id)
        result_status = result.get("status")
        _require(result_status in ("valid", "technical_error"), "unknown result status")
        value = result.get("return")
        if result_status == "technical_error":
            _require(value is None, "technical error cannot carry a score")
            technical_error = True
        else:
            _require(type(value) in (int, float), "valid return must be numeric, not bool")
            try:
                value = float(value)
            except (OverflowError, ValueError) as error:
                raise SchemaError("return must be finite") from error
            _require(math.isfinite(value), "return must be finite")
            values.append(value)
    if status == "not_evaluated":
        _require(not results, "not_evaluated panel cannot contain results")
    if technical_error:
        return {"status": "technical_error"}
    if status != "complete" or seen != expected_ids:
        return {"status": "not_evaluated" if status == "not_evaluated" else "incomplete"}
    mean = math.fsum(value / len(values) for value in values)
    _require(math.isfinite(mean), "panel mean must be finite")
    return {"status": "complete", "mean_return": mean}


def select_policy(k, records, v_episode_ids):
    """Choose complete valid V mean, then lowest slot; return the bound SHA."""
    expected = _episode_ids(v_episode_ids)
    eligible = []
    for record in _records(k, records):
        if record["attempt_status"] != "completed" or record["policy_status"] != "valid":
            continue
        summary = _panel_summary(record.get("v_panel"), record["candidate_sha"], expected)
        if summary["status"] == "complete":
            eligible.append((summary["mean_return"], record["slot"], record["candidate_sha"]))
    if not eligible:
        return {"schema_version": SCHEMA_VERSION, "status": "missing",
                "reason": "no_eligible_policy", "slot": None,
                "candidate_sha": None, "mean_return": None}
    mean, slot, digest = max(eligible, key=lambda item: (item[0], -item[1]))
    return {"schema_version": SCHEMA_VERSION, "status": "selected",
            "slot": slot, "candidate_sha": digest, "mean_return": mean}


def export_feedback(arm, k, next_slot, records, a_episode_ids):
    """Construct a fresh whitelist object; never copy raw record/panel objects."""
    _require(type(arm) is str and arm in {"S", "R"}, "current search arm must be S or R")
    ordered = _records(k, records)
    _positive_int(next_slot, "next_slot")
    _require(next_slot <= k, "next_slot must be an assigned generation slot")
    _require(all(record["attempt_status"] == "not_started"
                 for record in ordered[next_slot - 1:]),
             "current and future slots must not have started")
    exported = {"schema_version": SCHEMA_VERSION, "arm": arm, "next_slot": next_slot}
    if arm == "S":
        return exported
    if arm == "R":
        expected = _episode_ids(a_episode_ids)
    prior = []
    for record in ordered[:next_slot - 1]:
        public = {"slot": record["slot"], "attempt_status": record["attempt_status"],
                  "policy_status": record["policy_status"],
                  "code": record["code"], "candidate_sha": record["candidate_sha"]}
        if arm == "R":
            if record["attempt_status"] == "completed" and record["policy_status"] == "valid":
                public["a_feedback"] = _panel_summary(
                    record.get("a_panel"), record["candidate_sha"], expected)
            else:
                public["a_feedback"] = {"status": "policy_unavailable"}
        prior.append(public)
    exported["prior_attempts"] = prior
    return exported
