"""Standard provider-reported token usage and API-equivalent cost reporting."""
from __future__ import annotations

from datetime import datetime, timezone
import gzip
import json
from pathlib import Path

from . import storage
from .foundation_telemetry.telemetry import METRICS

SCHEMA = "jaxatari-usage-report-v1"

# Dated public API rates (USD per 1M tokens). Estimates are never account charges.
MODEL_PRICES = {
    "gpt-6.1-sol": {
        "rates_date": "2026-11-16",
        "pricing_source": "https://developers.openai.com/api/docs/models/gpt-6.1-sol",
        "tier": "standard",
        "input_per_1m": 2.0,
        "cached_input_per_1m": 0.10,
        "output_per_1m": 10.0,
        "context_tier": {
            "threshold_input_tokens": 272_000,
            "input_scale": 2.0,
            "output_scale": 1.5,
        },
        "cache_write_charges_included": False,
    },
}
MODEL_ALIASES = {
    "openai/gpt-6.1-sol": "gpt-6.1-sol",
}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _nonneg_int(value):
    return value if type(value) is int and value >= 0 else None


def _read_json_optional(path):
    path = Path(path)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _resolve_stream(path):
    path = Path(path)
    gz = path.with_name(path.name + ".gz")
    if path.is_file():
        return path, False
    if gz.is_file():
        return gz, True
    return None, False


def _iter_jsonl(path, *, live=False):
    resolved, is_gz = _resolve_stream(path)
    if resolved is None:
        return None, []
    rows = []
    opener = gzip.open if is_gz else open
    try:
        with opener(resolved, "rt", encoding="utf-8", errors="replace") as stream:
            for line_no, raw in enumerate(stream, 1):
                if not raw.strip():
                    continue
                try:
                    item = json.loads(raw)
                except ValueError:
                    # Live writers may have an incomplete trailing line.
                    if live and not raw.endswith("\n"):
                        break
                    continue
                if isinstance(item, dict):
                    rows.append((line_no, item))
    except OSError:
        return str(resolved), rows
    return str(resolved), rows


def _normalize_usage(raw):
    if not isinstance(raw, dict):
        return {key: None for key in METRICS}, False
    normalized = {key: _nonneg_int(raw.get(key)) for key in METRICS}
    if normalized["uncached_input_tokens"] is None:
        incoming = normalized["input_tokens"]
        cached = normalized["cached_input_tokens"]
        if incoming is not None and cached is not None and 0 <= cached <= incoming:
            normalized["uncached_input_tokens"] = incoming - cached
    has_any = any(normalized[key] is not None for key in METRICS)
    return normalized, has_any


def _extract_native_cli_requests(path, *, live=False, prefix="turn"):
    resolved, rows = _iter_jsonl(path, live=live)
    if resolved is None:
        return None, []
    requests = []
    pending_starts = []
    for line_no, event in rows:
        kind = event.get("type")
        if kind == "turn.started":
            pending_starts.append(line_no)
        elif kind == "turn.completed":
            start_line = pending_starts.pop(0) if pending_starts else None
            usage_raw = event.get("usage")
            metrics, has_any = _normalize_usage(usage_raw)
            requests.append({
                "request_ref": f"{prefix}:line-{line_no}",
                "start_line": start_line,
                "line": line_no,
                "status": "completed",
                "usage_reported": has_any,
                "metrics": metrics,
            })
        elif kind in ("turn.failed", "error"):
            start_line = pending_starts.pop(0) if pending_starts else None
            usage_raw = event.get("usage")
            metrics, has_any = _normalize_usage(usage_raw)
            requests.append({
                "request_ref": f"{prefix}:line-{line_no}",
                "start_line": start_line,
                "line": line_no,
                "status": kind,
                "usage_reported": has_any,
                "metrics": metrics,
            })
        elif kind == "step_finish":
            part = event.get("part") if isinstance(event.get("part"), dict) else {}
            tokens = part.get("tokens") if isinstance(part.get("tokens"), dict) else event.get("usage")
            if isinstance(tokens, dict):
                cache = tokens.get("cache") if isinstance(tokens.get("cache"), dict) else {}
                mapped = {
                    "input_tokens": tokens.get("input"),
                    "cached_input_tokens": cache.get("read"),
                    "cache_write_input_tokens": cache.get("write"),
                    "output_tokens": tokens.get("output"),
                    "reasoning_output_tokens": tokens.get("reasoning"),
                    "total_tokens": tokens.get("total"),
                }
                if all(v is None for v in mapped.values()):
                    mapped = tokens
                metrics, has_any = _normalize_usage(mapped)
            else:
                metrics, has_any = _normalize_usage(None)
            requests.append({
                "request_ref": f"{prefix}:line-{line_no}",
                "line": line_no,
                "status": "step_finish",
                "usage_reported": has_any,
                "metrics": metrics,
            })
    return resolved, requests


def _extract_custom_transcript(path, *, live=False):
    resolved, rows = _iter_jsonl(path, live=live)
    if resolved is None:
        return None, []
    attempts = {}
    order = []
    for line_no, row in rows:
        kind = row.get("kind")
        attempt = row.get("attempt")
        if kind == "model_request":
            key = attempt if attempt is not None else f"line-{line_no}"
            if key not in attempts:
                order.append(key)
                attempts[key] = {
                    "request_ref": f"attempt-{key}",
                    "line": line_no,
                    "status": "requested",
                    "usage_reported": False,
                    "metrics": {m: None for m in METRICS},
                }
        elif kind == "model_exchange":
            key = attempt if attempt is not None else f"line-{line_no}"
            if key not in attempts:
                order.append(key)
            usage_obj = row.get("usage") if isinstance(row.get("usage"), dict) else {}
            origin = usage_obj.get("origin")
            raw_metrics = usage_obj.get("metrics") if origin == "transport_reported" else None
            metrics, has_any = _normalize_usage(raw_metrics)
            attempts[key] = {
                "request_ref": f"attempt-{key}",
                "line": line_no,
                "status": "exchanged",
                "usage_reported": has_any,
                "metrics": metrics,
            }
    return resolved, [attempts[key] for key in order]


def _extract_telemetry_events(path, *, live=False):
    resolved, rows = _iter_jsonl(path, live=live)
    if resolved is None:
        return None, []
    requests = []
    for line_no, row in rows:
        usage_obj = row.get("usage")
        if not isinstance(usage_obj, dict):
            continue
        origin = usage_obj.get("origin")
        if origin not in ("transport_reported", "sdk_reported", "native_cli_turn"):
            continue
        metrics, has_any = _normalize_usage(usage_obj.get("metrics"))
        requests.append({
            "request_ref": f"event:line-{line_no}",
            "line": line_no,
            "status": str(row.get("kind") or "event"),
            "usage_reported": has_any,
            "metrics": metrics,
        })
    return resolved, requests


def _collect_requests(directory, *, live=False):
    directory = Path(directory)
    private = directory / "private"
    sources = []
    requests = []

    custom_path, custom_reqs = _extract_custom_transcript(private / "custom-transcript.jsonl", live=live)
    if custom_path is not None:
        sources.append(custom_path)
        requests.extend(custom_reqs)

    learner_path, learner_reqs = _extract_native_cli_requests(private / "learner-events.jsonl", live=live)
    if learner_path is not None:
        sources.append(learner_path)
        requests.extend(learner_reqs)

    generations = directory / "generations"
    if generations.is_dir():
        for slot_dir in sorted(generations.glob("slot-*")):
            if not slot_dir.is_dir():
                continue
            slot_path, slot_reqs = _extract_native_cli_requests(
                slot_dir / "native-stdout.jsonl", live=live, prefix=slot_dir.name)
            if slot_path is not None:
                sources.append(slot_path)
                requests.extend(slot_reqs)

    if not requests:
        telemetry_path, telemetry_reqs = _extract_telemetry_events(private / "events.jsonl", live=live)
        if telemetry_path is not None:
            sources.append(telemetry_path)
            requests.extend(telemetry_reqs)

    return sources, requests


def _price_spec(model):
    if not isinstance(model, str):
        return None
    canonical_model = MODEL_ALIASES.get(model, model)
    return MODEL_PRICES.get(canonical_model)


def _estimate_cost(model, requests):
    spec = _price_spec(model)
    base = {
        "lower": None,
        "upper": None,
        "priced_requests": 0,
        "unpriced_requests": len(requests),
        "pricing_status": "unpriced_model" if spec is None else "insufficient_usage",
        "rates_date": spec["rates_date"] if spec else None,
        "pricing_source": spec["pricing_source"] if spec else None,
        "tier": spec["tier"] if spec else None,
        "context_tier_applied_requests": 0,
        "cache_write_charges_included": spec["cache_write_charges_included"] if spec else None,
        "scope": "Estimated API-equivalent cost from dated public rates; distinct from account allowance, subscription quota, or actual charges.",
    }
    if spec is None or not requests:
        return base

    lower = 0.0
    upper = 0.0
    priced = 0
    tiered = 0
    ctx_cfg = spec.get("context_tier") or {}
    threshold = ctx_cfg.get("threshold_input_tokens")

    for req in requests:
        metrics = req["metrics"]
        incoming = metrics["input_tokens"]
        output = metrics["output_tokens"]
        if incoming is None or output is None:
            continue
        cached = metrics["cached_input_tokens"]
        cache_known = cached is not None and 0 <= cached <= incoming
        input_scale = 1.0
        output_scale = 1.0
        if threshold is not None and incoming > threshold:
            input_scale = ctx_cfg.get("input_scale", 1.0)
            output_scale = ctx_cfg.get("output_scale", 1.0)
            tiered += 1
        low_cache = cached if cache_known else incoming
        high_cache = cached if cache_known else 0
        in_rate = spec["input_per_1m"]
        cache_rate = spec["cached_input_per_1m"]
        out_rate = spec["output_per_1m"]
        lower += ((in_rate * (incoming - low_cache) + cache_rate * low_cache) * input_scale
                  + out_rate * output * output_scale) / 1_000_000
        upper += ((in_rate * (incoming - high_cache) + cache_rate * high_cache) * input_scale
                  + out_rate * output * output_scale) / 1_000_000
        priced += 1

    if priced:
        base.update({
            "lower": round(lower, 6),
            "upper": round(upper, 6),
            "priced_requests": priced,
            "unpriced_requests": len(requests) - priced,
            "pricing_status": "estimated" if priced == len(requests) else "partial",
            "context_tier_applied_requests": tiered,
        })
    return base


def build_usage_report(directory, *, live=None):
    """Aggregate provider-reported usage and API-equivalent cost for one run directory."""
    directory = Path(directory).resolve()
    config = _read_json_optional(directory / "config.json")
    recipe = _read_json_optional(directory / "recipe.json")
    reservation = _read_json_optional(directory / "reservation.json")
    contract = recipe.get("contract") if isinstance(recipe.get("contract"), dict) else {}

    run_id = reservation.get("run_id") or config.get("run_id") or directory.name
    model = contract.get("model") or config.get("model")
    backend = contract.get("backend") or config.get("backend") or reservation.get("backend")

    if live is None:
        live = not (directory / "terminal-report.json").is_file()

    sources, requests = _collect_requests(directory, live=live)
    totals = {}
    missing_counts = {}
    for metric in METRICS:
        values = [req["metrics"][metric] for req in requests if req["metrics"][metric] is not None]
        totals[metric] = sum(values) if values else None
        missing_counts[metric] = sum(1 for req in requests if req["metrics"][metric] is None)

    missing_requests = [
        {"request_ref": req["request_ref"], "status": req["status"]}
        for req in requests if not req["usage_reported"]
    ]

    return {
        "schema": SCHEMA,
        "run_id": run_id,
        "directory": str(directory),
        "backend": backend,
        "model": model,
        "live": bool(live),
        "generated_at": _now(),
        "sources": sources,
        "requests_total": len(requests),
        "requests_with_usage": sum(1 for req in requests if req["usage_reported"]),
        "requests_missing_usage": len(missing_requests),
        "missing_usage_requests": missing_requests,
        "missing_metric_counts": missing_counts,
        "reported_token_sums": totals,
        "api_equivalent_usd": _estimate_cost(model, requests),
    }


def write_usage_report(directory):
    """Write final usage.json into the run directory."""
    directory = Path(directory).resolve()
    report = build_usage_report(directory, live=False)
    storage.atomic_json(directory / "usage.json", report)
    return report
