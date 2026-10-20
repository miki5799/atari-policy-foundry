"""One externally started generation: bounded artifacts, no start or authority."""

import hashlib
import json
import math
import os
from pathlib import Path
import stat
import subprocess
import time


TOKEN_FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens",
                "reasoning_output_tokens", "total_tokens")


def _positive(value, name):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError(name + " must be positive and finite")


def observe_started(process, capture, *, deadline_monotonic, cleanup_seconds, stop_owned):
    """Attach existing NativeCapture; ownership/stop authority belongs to caller."""
    _positive(deadline_monotonic, "deadline_monotonic")
    _positive(cleanup_seconds, "cleanup_seconds")
    if not callable(stop_owned):
        raise ValueError("external owned-process stop callback required")
    started = time.monotonic()
    reason, stop_error = "natural_exit", None
    capture.attach(process)
    while True:
        now = time.monotonic()
        if now >= deadline_monotonic:
            reason = "deadline"
            break
        if process.poll() is not None:
            break
        try:
            capture.check()
        except Exception:
            reason = "capture_error"
            break
        time.sleep(min(0.01, deadline_monotonic - now))
    if reason != "natural_exit" and process.poll() is None:
        try:
            stop_owned(process)
        except Exception as error:
            stop_error = type(error).__name__
    try:
        process.wait(timeout=cleanup_seconds)
    except subprocess.TimeoutExpired:
        stop_error = stop_error or "TimeoutExpired"
    drain_error = None
    try:
        capture.close()
    except Exception as error:
        drain_error = type(error).__name__
    return {"exit_code": process.poll(), "stop_reason": reason,
            "deadline_monotonic": deadline_monotonic,
            "observation_seconds": time.monotonic() - started,
            "stop_error_type": stop_error, "drain_error_type": drain_error,
            "capture": capture.snapshot(), "process_tree_closure": "not_verified_here"}


def _read_regular(path, ceiling):
    """Bound intake, reject final-component symlinks/nonregular/changing files."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                return None, {"status": "not_regular"}
            if before.st_size > ceiling:
                return None, {"status": "oversize", "bytes": before.st_size}
            raw = stream.read(ceiling + 1)
            after = os.fstat(stream.fileno())
        identity = lambda row: (row.st_dev, row.st_ino, row.st_size, row.st_mtime_ns)
        if identity(before) != identity(after) or len(raw) != before.st_size:
            return None, {"status": "changed"}
        return raw, {"status": "ok", "bytes": len(raw),
                     "sha256": hashlib.sha256(raw).hexdigest()}
    except FileNotFoundError:
        return None, {"status": "missing"}
    except OSError as error:
        return None, {"status": "read_error", "error_type": type(error).__name__}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _json(raw):
    def invalid_constant(value):
        raise ValueError("nonstandard JSON constant: " + value)
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                      parse_constant=invalid_constant)


def _native_events(raw, ref, provenance):
    events = []
    for number, line in enumerate(raw.splitlines(), 1):
        event = _json(line)
        if type(event) is not dict or type(event.get("type")) is not str:
            raise ValueError("native JSONL event object/type required")
        events.append((number, event))
    starts = sum(event["type"] == "turn.started" for _, event in events)
    completed = [(number, event) for number, event in events if event["type"] == "turn.completed"]
    failed = any(event["type"] in ("turn.failed", "error") for _, event in events)
    if failed:
        status = "failed"
    elif starts == 1 and len(completed) == 1:
        start_line = next(number for number, event in events if event["type"] == "turn.started")
        status = "completed" if start_line < completed[0][0] else "ambiguous"
    else:
        status = "missing" if not starts and not completed else "ambiguous"
    usage_events = [{"source_ref": {"sha256": ref["sha256"], "line": number},
                     "raw_usage": event.get("usage")} for number, event in completed]
    metrics = {}
    for field in TOKEN_FIELDS:
        values = [entry["raw_usage"].get(field) for entry in usage_events
                  if type(entry["raw_usage"]) is dict]
        values = [value for value in values if type(value) is int and value >= 0]
        observed = sum(values) if values else None
        metrics[field] = {"observed_sum": observed, "covered_turns": len(values),
                          "observed_completed_turns": len(completed),
                          "total_for_observed_turns": observed
                          if completed and len(values) == len(completed) else None}
    usage = {"origin": "native_cli_synthetic" if provenance == "synthetic" else "native_cli_turn",
             "source_provenance": provenance, "events": usage_events, "metrics": metrics,
             "coverage_scope": "observed turn.completed events only",
             "observed_retry_events": sum(event["type"] == "request.retry" for _, event in events),
             "provider_requests_total": None, "hidden_retries": None, "complete_provider_usage": None}
    return {"status": status, "turn_starts": starts, "turn_completions": len(completed)}, usage


def accept_artifacts(private, last_response, observation, *, limits, provenance):
    """Accept one naturally completed JSON-source response; no repair or fallback.

    limits requires positive stdout_bytes/stderr_bytes/response_bytes/source_bytes.
    Observation is the owner's lifecycle receipt, not authenticated by this reader.
    """
    for field in ("stdout_bytes", "stderr_bytes", "response_bytes", "source_bytes"):
        if type(limits.get(field)) is not int or limits[field] <= 0:
            raise ValueError("positive integer byte limit required: " + field)
    if provenance not in ("synthetic", "native_cli_artifact"):
        raise ValueError("explicit synthetic/native_cli_artifact provenance required")
    private = Path(private)
    stdout, stdout_ref = _read_regular(private / "learner-events.jsonl", limits["stdout_bytes"])
    stderr, stderr_ref = _read_regular(private / "learner-stderr.log", limits["stderr_bytes"])
    response, response_ref = _read_regular(last_response, limits["response_bytes"])
    artifacts = {"stdout": stdout_ref, "stderr": stderr_ref, "last_response": response_ref}
    snapshot = observation.get("capture", {})
    drained = (snapshot.get("status") == "drained" and snapshot.get("error_type") is None
               and snapshot.get("drain_threads_stopped") is True
               and observation.get("drain_error_type") is None
               and stdout is not None and stderr is not None
               and snapshot.get("stdout_bytes") == len(stdout)
               and snapshot.get("stderr_bytes") == len(stderr))
    native, usage = {"status": "capture_incomplete"}, {
        "origin": "unobserved", "source_provenance": provenance, "events": [], "metrics": {},
        "coverage_scope": "not parsed from incomplete/invalid capture",
        "observed_retry_events": None, "provider_requests_total": None,
        "hidden_retries": None, "complete_provider_usage": None}
    if drained:
        try:
            native, usage = _native_events(stdout, stdout_ref, provenance)
        except (ValueError, UnicodeError):
            native = {"status": "malformed_jsonl"}
    natural = (drained and native["status"] == "completed"
               and type(observation.get("exit_code")) is int and observation["exit_code"] == 0
               and observation.get("stop_reason") == "natural_exit"
               and observation.get("stop_error_type") is None)
    result = {"schema_version": 1, "attempt_status": "completed" if natural else "aborted",
              "native_turn": native, "exit_code": observation.get("exit_code"),
              "stop_reason": observation.get("stop_reason"), "capture_complete": drained,
              "submission_status": "blocked_lifecycle", "policy_status": "not_submitted",
              "code": None, "candidate_sha": None, "artifacts": artifacts, "native_usage": usage}
    if not natural:
        return result
    if response is None:
        result["submission_status"] = "missing_response" if response_ref["status"] == "missing" else "invalid_response"
        return result
    try:
        decoded = _json(response)
    except (ValueError, UnicodeError):
        result["submission_status"] = "invalid_response"
        return result
    if type(decoded) is not dict or set(decoded) != {"source"} or type(decoded["source"]) is not str:
        result["submission_status"] = "invalid_response"
        return result
    source = decoded["source"]
    try:
        source_bytes = source.encode("utf-8")
    except UnicodeError:
        result["submission_status"] = "invalid_source"
        return result
    if not source.strip() or len(source_bytes) > limits["source_bytes"]:
        result["submission_status"] = "invalid_source"
        return result
    result.update(submission_status="source_received", policy_status="not_checked", code=source,
                  candidate_sha=hashlib.sha256(source_bytes).hexdigest(), source_bytes=len(source_bytes))
    return result
