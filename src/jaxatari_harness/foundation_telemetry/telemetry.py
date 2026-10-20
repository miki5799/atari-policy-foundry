"""Private v2 metadata events; observed boundaries and unavailable values stay distinct."""
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import threading
import time
import uuid

SCHEMA = "foundry-event-v2"
BUDGET = {"charged_native_frames", "completed_native_frames", "execution_observed_native_frames",
          "uncertain_charged_native_frames", "uncertain_settled_native_frames", "uncertain_reserved_native_frames",
          "uncheckpointed_settled_native_frames", "native_frame_budget", "public_history_native_frames",
          "public_history_bytes", "seconds_remaining", "wall_deadline_unix"}
METRICS = ("input_tokens", "uncached_input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens",
           "reasoning_output_tokens", "total_tokens")
DETAILS = {"source_line", "native_type", "native_item_type", "execution_status", "exit_code", "succeeded",
           "error_type", "http_status", "reason", "next_attempt", "input_characters", "input_utf8_bytes",
           "before_characters", "after_characters", "before_utf8_bytes", "after_utf8_bytes", "context_sha256",
           "local_input_tokens", "commit_scope", "outcome", "resumed", "stop_reason",
           "state", "learner_status", "gameplay_status", "reporting_status", "primary_failure", "correlation_status"}
CORRELATION = {"request_id", "attempt", "session_id", "tool_call_id", "item_id"}
BOUNDARIES = {"native_cli", "sdk_call", "http_attempt", "broker_dispatch", "explicit_projection", "coordinator_run"}
ORIGINS = {"unobserved", "native_cli_turn", "native_cli_synthetic", "sdk_synthetic", "sdk_reported", "transport_synthetic", "transport_reported"}
CURRENT = object()


class TelemetryFailure(BaseException):
    """Terminal broker control flow, outside ordinary request/episode errors."""
    def __init__(self, original):
        self.original_error = original
        super().__init__("telemetry stream failed (" + type(original).__name__ + "); instrumented work stopped")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def usage(values=None, *, origin="unobserved"):
    values = values if isinstance(values, dict) else {}
    return {"origin": origin, "metrics": {key: value if type(value := values.get(key)) is int and value >= 0 else None
                                           for key in METRICS}}


def public_budget(value):
    value = value or {}
    if any(type(value.get(key)) in (int, float) and (not math.isfinite(value[key]) or value[key] < 0) for key in BUDGET):
        raise ValueError("Invalid budget metadata")
    return {key: value.get(key) if type(value.get(key)) in (int, float) and math.isfinite(value[key]) else None
            for key in sorted(BUDGET)}


def safe_details(details):
    if set(details) - DETAILS:
        raise ValueError("Unapproved telemetry field")
    for value in details.values():
        if value is not None and type(value) not in (str, bool, int, float):
            raise ValueError("Telemetry details cannot carry nested private content")
        if isinstance(value, str) and (len(value) > 160 or "\n" in value):
            raise ValueError("Unbounded telemetry metadata")
    return details


class EventWriter:
    """One process owns one stream; telemetry is not an atomic budget ledger."""
    def __init__(self, path, *, identity=None, budget=None, run_id=None):
        self.path, self.budget = Path(path), budget
        identity = identity or {}
        self.identity = {key: identity.get(key) for key in ("harness", "version", "model", "provider", "source_commit", "catalog_sha256")}
        self.identity["identity_sha256"] = digest(json.dumps(identity, sort_keys=True, allow_nan=False).encode())
        if any(value is not None and (not isinstance(value, str) or len(value) > 160 or "\n" in value) for value in self.identity.values()):
            raise ValueError("Bounded runtime identity metadata required")
        self.run_id = run_id or digest(str(self.path.parent.resolve()).encode())
        if not isinstance(self.run_id, str) or len(self.run_id) > 160 or "\n" in self.run_id:
            raise ValueError("Bounded run identity required")
        self.stream = str(uuid.uuid4())
        self.sequence = 0
        self.lock = threading.RLock()

    def emit(self, kind, *, boundary, observation="direct", correlation=None, reported_usage=None,
             event_time="now", source_ref=None, budget_snapshot=CURRENT, **details):
        if boundary not in BOUNDARIES:
            raise ValueError("Explicit observed boundary required")
        if any(not isinstance(value, str) or len(value) > 160 or "\n" in value for value in (kind, observation)):
            raise ValueError("Bounded event metadata required")
        correlation = correlation or {}
        if set(correlation) - CORRELATION or any(type(v) not in (str, int) or isinstance(v, str) and (len(v) > 160 or "\n" in v) for v in correlation.values()):
            raise ValueError("Only correlation identities are allowed")
        if source_ref is not None and (set(source_ref) != {"sha256", "line"} or not re.fullmatch(r"[0-9a-f]{64}", source_ref["sha256"]) or type(source_ref["line"]) is not int or source_ref["line"] < 1):
            raise ValueError("Only source digest/line references allowed")
        if event_time is not None and event_time != "now":
            if not isinstance(event_time, dict) or set(event_time) != {"unix_ns", "monotonic_ns", "clock_id"}:
                raise ValueError("Only typed source clock metadata allowed")
            if any(value is not None and (type(value) is not int or value < 0) for value in (event_time['unix_ns'], event_time['monotonic_ns'])):
                raise ValueError("Invalid source clock")
            clock_id = event_time['clock_id']
            if clock_id is not None and (not isinstance(clock_id, str) or len(clock_id) > 160 or "\n" in clock_id):
                raise ValueError("Bounded source clock identity required")
        reported_usage = reported_usage or usage()
        if set(reported_usage) != {"origin", "metrics"} or reported_usage["origin"] not in ORIGINS or set(reported_usage["metrics"]) != set(METRICS):
            raise ValueError("Typed usage provenance required")
        if any(value is not None and (type(value) is not int or value < 0) for value in reported_usage["metrics"].values()):
            raise ValueError("Invalid usage value")
        safe_details(details)
        # Avoid writer/broker lock inversion when several worker threads report.
        current_budget = public_budget(budget_snapshot if budget_snapshot is not CURRENT else self.budget() if self.budget else None)
        now = {"unix_ns": time.time_ns(), "monotonic_ns": time.monotonic_ns(), "clock_id": self.stream}
        with self.lock:
            self.sequence += 1
            event = {"schema": SCHEMA, "run_id": self.run_id, "stream_id": self.stream, "sequence": self.sequence, "type": kind,
                "boundary": boundary, "observation": observation, "runtime": self.identity,
                "recorded_clock": now, "event_clock": now if event_time == "now" else event_time,
                "correlation": correlation, "budget": current_budget,
                "usage": reported_usage, "source_ref": source_ref, "details": details}
            encoded = json.dumps(event, allow_nan=False) + "\n"
            self._append(encoded)
            return event

    def _append(self, encoded):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as stream:
            stream.write(encoded)


def import_native(path, writer, *, synthetic=False):
    """Codex0.160 JSONL metadata only; turn completion is not run completion."""
    path = Path(path); raw_bytes = path.read_bytes()
    text = gzip.decompress(raw_bytes).decode() if path.suffix == ".gz" else raw_bytes.decode()
    ref = digest(raw_bytes)
    for number, line in enumerate(text.splitlines(), 1):
        raw = json.loads(line); native_type = raw.get("type", "unknown"); item = raw.get("item") or {}
        kind = {"thread.started": "session_started", "turn.started": "turn_started", "turn.completed": "turn_completed",
                "turn.failed": "turn_failed", "error": "learner_error", "request.retry": "retry",
                "context.compacted": "compaction"}.get(native_type, "context_item_observed")
        if item.get("type") == "command_execution" and native_type in ("item.started", "item.completed"):
            kind = "tool_started" if native_type == "item.started" else "tool_completed"
        correlation = {key: value for key, value in {"session_id": raw.get("thread_id"), "item_id": item.get("id")}.items() if value is not None}
        writer.emit(kind, boundary="native_cli", observation="native_event_import", event_time=None,
            correlation=correlation, source_ref={"sha256": ref, "line": number},
            reported_usage=usage(raw.get("usage"), origin=("native_cli_synthetic" if synthetic else "native_cli_turn") if raw.get("usage") is not None else "unobserved"),
            native_type=native_type, native_item_type=item.get("type"), execution_status=item.get("status"), exit_code=item.get("exit_code"))
    return ref


def import_pi(path, writer, *, synthetic):
    """Qualified Pi1.0.2 v1 metadata -> v2; no retrospective HTTP claims."""
    raw_bytes = Path(path).read_bytes(); ref = digest(raw_bytes)
    mapping = {"input": "uncached_input_tokens", "cacheRead": "cached_input_tokens", "cacheWrite": "cache_write_input_tokens",
               "output": "output_tokens", "totalTokens": "total_tokens"}
    for number, line in enumerate(raw_bytes.decode().splitlines(), 1):
        raw = json.loads(line)
        if raw.get("schema") != "foundry-event-v1" or raw.get("actor") != "pi_sdk":
            raise ValueError("Unexpected pinned Pi adapter event source")
        if raw.get("identity", {}).get("sdk_version") != "1.0.2":
            raise ValueError("Unqualified Pi SDK telemetry version")
        numeric = {mapping[key]: value for key, value in (raw.get("provider_usage") or {}).items() if key in mapping}
        kind = {"auto_retry_start": "retry_started", "auto_retry_end": "retry_completed",
                "auto_compaction_start": "compaction_started", "auto_compaction_end": "compaction_completed"}.get(raw["type"], raw["type"])
        details = {key: raw[key] for key in DETAILS if key in raw}
        if kind == "request_completed":
            reason = raw.get("stop_reason")
            details["succeeded"] = reason not in ("aborted", "error") if reason is not None else None
            if not raw.get("correlation", {}).get("request_id"):
                details["correlation_status"] = "unavailable_in_source"
        # V1 does not pin process origins of its monotonic clock. Preserve wall
        # observation only; never compare performance.now() across SDK restarts.
        event_clock = {"unix_ns": int(raw["time"] * 1e9), "monotonic_ns": None, "clock_id": None} if type(raw.get("time")) in (int, float) else None
        writer.emit(kind, boundary="sdk_call", observation="sdk_event_import", event_time=event_clock,
            correlation={key: value for key, value in raw.get("correlation", {}).items() if key in CORRELATION},
            source_ref={"sha256": ref, "line": number}, budget_snapshot=raw.get("budget"),
            reported_usage=usage(numeric, origin="sdk_synthetic" if synthetic else "sdk_reported"), **details)
    return ref


def reconstruct(events):
    """Count only observed boundaries; usage scopes are never added together."""
    counts, sequences, committed, usage_totals, usage_coverage = {}, {}, set(), {}, {}
    started, ended = set(), set()
    last_budget = None
    for event in events:
        if event.get("schema") != SCHEMA:
            raise ValueError("Unexpected telemetry schema")
        stream = event["stream_id"]; sequence = sequences.get(stream, 0) + 1
        if event["sequence"] != sequence:
            raise ValueError("Missing, reordered or duplicate stream sequence")
        sequences[stream] = sequence
        kind, boundary = event["type"], event["boundary"]
        key = boundary + ":" + kind; counts[key] = counts.get(key, 0) + 1
        if kind == "request_completed" and event["details"].get("succeeded") is False:
            counts[boundary + ":failed_request_outcome"] = counts.get(boundary + ":failed_request_outcome", 0) + 1
        request = (event["run_id"], event["correlation"].get("request_id"))
        if boundary in ("http_attempt", "sdk_call") and kind in ("request_started", "request_completed", "request_failed"):
            attempt = event["correlation"].get("attempt") if boundary == "http_attempt" else 1
            key_attempt = (*request, boundary, attempt)
            unpaired_import = (not request[1] and boundary == "sdk_call" and kind != "request_started"
                and event["observation"] == "sdk_event_import" and event["details"].get("correlation_status") == "unavailable_in_source")
            if unpaired_import:
                counts["sdk_call:uncorrelated_request_end"] = counts.get("sdk_call:uncorrelated_request_end", 0) + 1
            elif not request[1] or type(attempt) is not int or attempt < 1:
                raise ValueError("Request boundary lacks explicit identity/attempt")
            elif kind == "request_started":
                if key_attempt in started: raise ValueError("Duplicate observed request attempt")
                started.add(key_attempt)
            else:
                if key_attempt not in started or key_attempt in ended: raise ValueError("Request end lacks unique observed start")
                ended.add(key_attempt)
        if kind == "retry" and boundary == "http_attempt":
            attempt = event["correlation"].get("attempt")
            if (*request, boundary, attempt) not in ended or event["details"].get("next_attempt") != attempt + 1:
                raise ValueError("Retry lacks its completed attempt/next-attempt link")
        if kind == "effect_committed":
            if not request[1] or request in committed:
                raise ValueError("Duplicate or uncorrelated committed effect")
            committed.add(request)
        if kind == "effect_replayed" and event["details"].get("outcome") == "committed" and request not in committed:
            # A prior process can have committed before emitting telemetry.
            counts["broker_dispatch:replay_without_observed_commit"] = counts.get("broker_dispatch:replay_without_observed_commit", 0) + 1
        if boundary == "broker_dispatch":
            last_budget = event["budget"]
        if kind in ("request_completed", "turn_completed"):
            origin = event["usage"]["origin"]
            total = usage_totals.setdefault(origin, {metric: None for metric in METRICS})
            cover = usage_coverage.setdefault(origin, {metric: 0 for metric in METRICS})
            for metric, value in event["usage"]["metrics"].items():
                if value is not None:
                    total[metric] = (total[metric] or 0) + value; cover[metric] += 1
    return {"counts": counts, "usage_by_origin": usage_totals, "usage_observation_counts": usage_coverage,
        "last_observed_broker_budget": last_budget, "provider_requests_total": None, "hidden_retries": None,
        "hidden_compactions": None, "observed_http_attempts": counts.get("http_attempt:request_started", 0),
        "observed_sdk_calls": counts.get("sdk_call:request_started", 0),
        "starts_without_paired_end": len(started - ended),
        "complete_provider_usage": None, "limitation": "Observed lower bounds; import clocks are not source duration; ledger remains authoritative."}
