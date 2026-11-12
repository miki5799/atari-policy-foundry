"""Shared result display, public history pages and measured branch prefixes."""
import copy
import itertools
import json
import math

from lab import request


class Report(dict):
    """Print the summary; explicit JSON serialization retains all result data."""
    def __repr__(self):
        details = [field for field in self if field != "summary"]
        return json.dumps({"summary": self["summary"], "details": details}, ensure_ascii=False)


def _integer(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"expected an integer >= {minimum}")


def _page(items, limit, max_bytes, reference):
    _integer(limit, 1)
    _integer(max_bytes, 1024)
    result = dict(reference=reference, rows=[], next_start=None, complete=False, blocked_index=None)
    for index, row in items:
        if len(result["rows"]) == limit:
            result["next_start"] = index
            break
        result["rows"].append(row)
        # Reserve space for cursor metadata. Never split or silently skip a row.
        if len(json.dumps(result, ensure_ascii=False, allow_nan=False).encode()) > max_bytes - 256:
            result["rows"].pop()
            result["next_start"] = index
            if not result["rows"]:
                result["blocked_index"] = index
            break
    else:
        result["complete"] = True
    if len(json.dumps(result, ensure_ascii=False, allow_nan=False).encode()) > max_bytes:
        raise ValueError("reference metadata exceeds the output budget")
    return result


def page(rows, *, start=0, limit=8, max_bytes=8192):
    """Page a report's records; next_start is the first unreturned record."""
    _integer(start)
    return _page(enumerate(itertools.islice(rows, start, None), start), limit, max_bytes, {})


def history_rows(history, *, start=0, stop=None, fields=None):
    """Iterate an owned public history with the broker's access checks."""
    while stop is None or start < stop:
        count = 128 if stop is None else min(128, stop - start)
        result = request("history", history=history, start=start, count=count, fields=fields)
        yield from result["rows"]
        start = result["next_start"]
        if start is None:
            return


def history_page(history, *, start=0, stop=None, fields=None, limit=16, max_bytes=8192):
    """Return a bounded page of one public history plus its continuation cursor."""
    _integer(start)
    if stop is not None:
        _integer(stop, start)
    rows = history_rows(history, start=start, stop=stop, fields=fields)
    return _page(((row["index"], row) for row in rows), limit, max_bytes,
                 dict(history=history, start=start, stop=stop))


def compare_evaluations(baseline, candidate):
    """Pair finished policy tests with identical public starts and return metric."""
    terminal = ("completed", "failed", "cancelled", "completed_with_limitations")
    if any(result["status"] not in terminal for result in (baseline, candidate)):
        raise ValueError("wait for both policy tests before comparing")
    starts = baseline.get("starts")
    if not starts or starts != candidate.get("starts"):
        raise ValueError("paired policy tests require identical public start conditions")
    fields = ("metric", "frames")
    metric = {key: baseline["scoring"][key] for key in fields}
    if metric != {key: candidate["scoring"][key] for key in fields}:
        raise ValueError("paired policy tests require the same return metric and horizon")
    seeds = starts["seeds"]
    expected = set(seeds)
    if len(seeds) != len(expected):
        raise ValueError("paired policy tests require distinct start identifiers")

    def episodes_by_seed(result):
        rows = result["episodes"]
        indexed = {row["seed"]: row for row in rows}
        if len(indexed) != len(rows) or set(indexed) - expected:
            raise ValueError("duplicate or undeclared episode start in policy test")
        return indexed

    left, right = map(episodes_by_seed, (baseline, candidate))
    rows = []
    for seed in seeds:
        a, b = left.get(seed, {}), right.get(seed, {})
        valid = all(row.get("scoring_eligible") is True for row in (a, b))
        delta = b["bounded_return"] - a["bounded_return"] if valid else None
        if delta is None:
            change = "incomplete"
        else:
            change = "improved" if delta > 0 else "worsened" if delta < 0 else "unchanged"
        rows.append(dict(seed=seed, baseline=_episode(a), candidate=_episode(b),
                         delta=delta, change=change,
                         reason=None if valid else "missing_or_ineligible_episode"))
    deltas = [row["delta"] for row in rows if row["delta"] is not None]
    summary = {kind: sum(row["change"] == kind for row in rows)
               for kind in ("improved", "worsened", "unchanged", "incomplete")}
    summary.update(valid_pairs=len(deltas),
                   mean_delta_valid_pairs=sum(deltas) / len(deltas) if deltas else None)
    return Report(summary=summary, scoring=metric, rows=rows,
                  baseline=baseline["policy_sha256"], candidate=candidate["policy_sha256"])


def _episode(row):
    return {key: row.get(key) for key in ("status", "return", "return_scope", "decisions",
                                         "native_frames", "episode_end", "outcome", "error")}


def _error(error):
    return f"{type(error).__name__}: {error}"


def prefix_context(rows, requested_steps, *, error=None, empty_end=None):
    last = rows[-1] if rows else {}
    reason = last.get("termination_reason")
    if error:
        status, reason = "failed", "execution_error"
    elif last.get("terminated") or empty_end == "natural_end":
        status, reason = "completed", reason or "natural_end"
    elif len(rows) == requested_steps:
        status, reason = "completed", reason or "horizon"
    else:
        status, reason = "incomplete", reason or empty_end or "stopped_early"
    return dict(status=status, reason=reason, requested_steps=requested_steps,
                steps=len(rows), native_frames=sum(row["native_frames"] for row in rows))


def run_branch(env, checkpoint, requested_steps, play):
    """Restore, execute and retain any successful prefix, including after failure."""
    initial, start, error = None, None, None
    rows = []
    try:
        initial = env.restore(checkpoint)
        start = env.history_id
        for row in play():
            rows.append(row)
    except Exception as exc:
        error = _error(exc)
        if start is not None:
            # A failed chunk can have committed rows before its public reply.
            try:
                first = request("history", history=start, count=1)["total"]
                rows.extend(env.history(start=first + len(rows)))
            except Exception:
                pass  # The already delivered prefix is still evidence.
    empty_end = None
    if initial is not None and not rows:
        empty_end = "natural_end" if env.terminated else "truncated" if env.truncated else None
    context = prefix_context(rows, requested_steps, error=error, empty_end=empty_end)
    return initial, rows, {**context, "history": env.history_id if initial is not None else None,
                           **({"error": error} if error else {})}


def measure_targets(measure, initial, rows, context):
    if measure is None or initial is None:
        return {}
    targets = measure(copy.deepcopy(initial), copy.deepcopy(rows), dict(context))
    if not isinstance(targets, dict) or any(not isinstance(key, str) for key in targets):
        raise ValueError("measurement must return a dictionary of named targets")
    json.dumps(targets, allow_nan=False)
    return targets


def measured_utility(targets):
    value = targets.get("utility")
    if value is not None and (type(value) not in (int, float) or not math.isfinite(value)):
        raise ValueError("measured utility must be a finite number or null")
    return value
