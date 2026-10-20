"""Small public experiment primitives; see INSTRUMENTS.md. No simulator access."""
import copy
import itertools
import json
import math

from .environment import action_id


class Report(dict):
    """Print the summary; explicit JSON serialization retains all result data."""
    def __repr__(self):
        return json.dumps(self["summary"], ensure_ascii=False)


def compare_evaluations(baseline, candidate):
    """Describe matched finished jobs; partial returns never count as full wins."""
    if (baseline["status"] not in ("completed", "failed", "cancelled")
            or candidate["status"] not in ("completed", "failed", "cancelled")):
        raise ValueError("wait for both evaluation jobs before comparing")
    seeds = baseline["seeds"]
    if (len(set(seeds)) != len(seeds) or sorted(seeds) != sorted(candidate["seeds"])
            or baseline["max_steps"] != candidate["max_steps"]):
        raise ValueError("paired evaluations require the same seeds and step limit")
    left, right = ({e["seed"]: e for e in result["episodes"]}
                   for result in (baseline, candidate))
    rows = []
    for seed in seeds:
        a, b = left.get(seed, {}), right.get(seed, {})
        complete = all(e.get("status") == "completed" and e.get("outcome") == "game_over"
                       for e in (a, b))
        delta = b["return"] - a["return"] if complete else None
        change = "incomplete" if delta is None else "improved" if delta > 0 else "worsened" if delta < 0 else "unchanged"
        rows.append(dict(seed=seed, baseline=a.get("return"), candidate=b.get("return"),
                         delta=delta, change=change,
                         baseline_outcome=a.get("outcome", a.get("status", "missing")),
                         candidate_outcome=b.get("outcome", b.get("status", "missing"))))
    deltas = [row["delta"] for row in rows if row["delta"] is not None]
    summary = {kind: sum(row["change"] == kind for row in rows)
               for kind in ("improved", "worsened", "unchanged", "incomplete")}
    summary["mean_delta_complete_pairs"] = sum(deltas) / len(deltas) if deltas else None
    return Report(summary=summary, rows=rows,
                  baseline=baseline["policy_sha256"], candidate=candidate["policy_sha256"])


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


def history_page(env, *, history=None, start=0, stop=None, fields=None, limit=16, max_bytes=8192):
    if history is None:
        env.observe()
        history = env.history_id
    rows = env.history(history=history, start=start, stop=stop, fields=fields)
    return _page(((row["index"], row) for row in rows), limit, max_bytes,
                 dict(history=history, start=start, stop=stop))


def find_state(env, predicate, *, driver, max_steps, label="found"):
    """Check initial/final observations; advance the supplied driver in place."""
    _integer(max_steps)
    act = getattr(driver, "act", driver)
    if not callable(predicate) or not callable(act):
        raise ValueError("predicate and driver must be callable")
    env.observe()
    checkpoint = None
    for steps in range(max_steps + 1):
        if predicate(copy.deepcopy(env.observation)):
            checkpoint = env.clone(label=label, policy=driver if hasattr(driver, "act") else None)
            status = "found"
            break
        if env.done or steps == max_steps:
            status = "truncated" if env.truncated else "terminated" if env.terminated else "not_found_within_budget"
            break
        env.step(act(copy.deepcopy(env.observation)))
    return dict(status=status, steps=steps, history=env.history_id, checkpoint=checkpoint)


def run_contract(env, policy, *, success, max_steps, violation=None, handoff_steps=0):
    """Test public predicates on context dicts; never reset state or policy memory."""
    _integer(max_steps, 1)
    _integer(handoff_steps)
    if not callable(success) or (violation is not None and not callable(violation)):
        raise ValueError("success and optional violation must be callable")
    env.observe()
    start = env.history_id
    previous, row = env.observation, None
    reward, frames, reached, step = 0, 0, None, 0
    while True:
        context = dict(observation=env.observation, previous_observation=previous,
                       transition=row, step=step, cumulative_reward=reward)
        if violation and violation(copy.deepcopy(context)):
            outcome, reason = "fail", "observed_violation"
            break
        if reached is None and success(copy.deepcopy(context)):
            reached = step
        if env.truncated:
            outcome, reason = "unknown", "truncated"
            break
        if reached is not None and step >= reached + handoff_steps:
            outcome, reason = "pass", "success_and_handoff"
            break
        if env.terminated:
            outcome = "fail" if reached is None else "unknown"
            reason = "terminated_before_success" if reached is None else "terminated_before_handoff"
            break
        if reached is None and step >= max_steps:
            outcome, reason = "unknown", "horizon_exhausted"
            break
        previous = env.observation
        row = env.step(policy.act(copy.deepcopy(previous)))
        reward += row["reward"]
        frames += row["native_frames"]
        step += 1
    return dict(outcome=outcome, reason=reason, success_step=reached, steps=step,
                native_frames=frames, **{"return": reward}, start_history=start, history=env.history_id)


def compare_policies(env, checkpoint, policies, *, memory_provenance, baseline=None, **contract):
    """Exact paired branches. Caller supplies compatible, explicitly described memory."""
    if len(policies) < 2 or set(memory_provenance) != set(policies) or not all(memory_provenance.values()):
        raise ValueError("supply at least two policies and memory provenance for each")
    if not all(callable(getattr(policy, "act", None)) for policy in policies.values()):
        raise ValueError("each policy needs act()")
    if baseline is not None and baseline not in policies:
        raise ValueError("unknown baseline")
    copies = {name: copy.deepcopy(policy) for name, policy in policies.items()}
    trials = []
    for name, policy in copies.items():
        env.restore(checkpoint)
        trials.append(dict(name=name, memory_provenance=memory_provenance[name],
                           **run_contract(env, policy, **contract)))
    baseline = trials[0] if baseline is None else next(t for t in trials if t["name"] == baseline)
    for trial in trials:
        delta = int(trial["outcome"] == "pass") - int(baseline["outcome"] == "pass")
        trial["versus_baseline"] = ("unknown" if "unknown" in (trial["outcome"], baseline["outcome"])
                                    else "better" if delta > 0 else "worse" if delta < 0 else "equal")
        trial["local_return_delta"] = trial["return"] - baseline["return"]
    return Report(summary={kind: sum(t["outcome"] == kind for t in trials) for kind in ("pass", "fail", "unknown")},
                  baseline=baseline["name"], continuation="exact", trials=trials)


def compare_actions(env, checkpoint, sequences, *, baseline=None, measure=None):
    """Compare equal-horizon action lists against an explicitly chosen reference."""
    from .environment import action_id
    if len(sequences) < 2 or not all(isinstance(actions, (list, tuple)) and actions for actions in sequences.values()):
        raise ValueError("supply at least two nonempty action lists")
    if len({len(actions) for actions in sequences.values()}) != 1:
        raise ValueError("action lists must have equal horizons")
    sequences = {name: [action_id(action) for action in actions] for name, actions in sequences.items()}
    baseline = next(iter(sequences)) if baseline is None else baseline
    if baseline not in sequences or (measure is not None and not callable(measure)):
        raise ValueError("invalid reference or measurement callback")
    trials = []
    for name, actions in sequences.items():
        initial = env.restore(checkpoint)
        rows = list(env.actions(actions))
        measured = measure(copy.deepcopy(initial), copy.deepcopy(rows)) if measure else {}
        trials.append(dict(name=name, steps=len(rows), requested_horizon=len(actions),
                           status="observed" if len(rows) == len(actions) else "unknown",
                           history=env.history_id, **{"return": sum(row["reward"] for row in rows)},
                           terminated=env.terminated, truncated=env.truncated, measurements=measured))
    baseline = next(t for t in trials if t["name"] == baseline)
    for trial in trials:
        trial["local_return_delta"] = trial["return"] - baseline["return"]
        trial["comparison_status"] = "unknown" if "unknown" in (trial["status"], baseline["status"]) else "observed"
    return Report(summary=dict(trials=len(trials), unknown=sum(t["status"] == "unknown" for t in trials)),
                  baseline=baseline["name"], continuation="exact", sequences=sequences, trials=trials)


def index_events(env, *, before, after, history=None, predicates=None, detector_version="public-events-v1",
                 start=0, stop=None, max_rows=10000, max_windows=512):
    """Merge public event windows. Return references, counts and explicit scan coverage."""
    for value in (before, after, start):
        _integer(value)
    for value in (max_rows, max_windows):
        _integer(value, 1)
    if stop is not None:
        _integer(stop, start)
    predicates = {} if predicates is None else predicates
    if predicates and detector_version == "public-events-v1":
        raise ValueError("custom predicates require an explicit detector_version")
    if set(predicates) & {"reward", "terminated", "truncated"} or not all(map(callable, predicates.values())):
        raise ValueError("custom event predicates must be callable and have nonreserved names")
    if history is None:
        env.observe()
        history = env.history_id
    windows, scanned, cursor, complete = [], 0, start, True
    for row in env.history(history=history, start=start, stop=stop):
        index = row["index"]
        if scanned == max_rows:
            cursor, complete = index, False
            break
        tags = [name for name in ("reward", "terminated", "truncated") if row.get(name)]
        tags += [name for name, predicate in predicates.items() if predicate(copy.deepcopy(row))]
        low, high = max(0, index - before), index + after + 1
        merges = bool(windows and low <= windows[-1]["stop"])
        if tags and not merges and len(windows) == max_windows:
            cursor, complete = index, False
            break
        if tags:
            if not merges:
                windows.append(dict(start=low, stop=high, first_event=index, last_event=index,
                                    event_count=0, tags={}, pre_complete=index >= before))
            window = windows[-1]
            window.update(stop=max(window["stop"], high), last_event=index)
            window["event_count"] += 1
            for tag in tags:
                window["tags"][tag] = window["tags"].get(tag, 0) + 1
        scanned, cursor = scanned + 1, index + 1
    for window in windows:
        window.update(observed_stop=min(window["stop"], cursor), post_complete=window["stop"] <= cursor)
    return Report(summary=dict(windows=len(windows), event_rows=sum(w["event_count"] for w in windows),
                               scanned_rows=scanned, scan_complete=complete, next_start=None if complete else cursor),
                  history=history, detector_version=detector_version, custom_predicates=list(predicates),
                  scan=dict(start=start, stop=stop, observed_stop=cursor, before=before, after=after), windows=windows)


def _prediction_score(prediction, actual):
    """Score one declared value without imposing a game-specific state model."""
    if isinstance(prediction, dict):
        if set(prediction) == {"probability"}:
            probability = prediction["probability"]
            if not isinstance(probability, (int, float)) or isinstance(probability, bool) or not 0 <= probability <= 1:
                raise ValueError("probability predictions must be numbers in [0, 1]")
            if type(actual) is not bool:
                raise ValueError("probability predictions require a boolean measured value")
            return {"brier": (float(probability) - float(actual)) ** 2}
        if not set(prediction).issubset({"value", "tolerance"}) or "value" not in prediction:
            raise ValueError("prediction objects use value plus optional tolerance, or probability")
        value, tolerance = prediction["value"], prediction.get("tolerance", 0)
        if not isinstance(tolerance, (int, float)) or isinstance(tolerance, bool) or not math.isfinite(tolerance) or tolerance < 0:
            raise ValueError("prediction tolerance must be a nonnegative number")
    else:
        value, tolerance = prediction, 0
    if (isinstance(value, (int, float)) and not isinstance(value, bool) and
            isinstance(actual, (int, float)) and not isinstance(actual, bool)):
        if not math.isfinite(value) or not math.isfinite(actual):
            raise ValueError("numeric predictions and measurements must be finite")
        error = abs(float(value) - float(actual))
        return {"absolute_error": error, "within_tolerance": error <= tolerance}
    return {"correct": value == actual}


def test_predictions(env, checkpoint, actions, predictions, *, measure=None,
                     label=""):
    """Execute a predeclared action sequence and score multi-step predictions.

    predictions maps positive horizons to flat target dictionaries. Built-in
    targets are cumulative ``reward``, ``terminated`` and ``truncated``.
    measure(initial_observation, transition_prefix) may add public,
    learner-defined targets such as death, phase or tracked positions.

    A target prediction is either an exact value, ``{"value": x,
    "tolerance": n}``, or ``{"probability": p}`` for a boolean target.
    The call restores first, advances only to the largest requested horizon,
    and leaves the session at the resulting branch. Every step is charged.
    """
    if not isinstance(predictions, dict) or not predictions:
        raise ValueError("predictions must map horizons to target dictionaries")
    normalized = {}
    for horizon, targets in predictions.items():
        if isinstance(horizon, str) and horizon.isdigit():
            horizon = int(horizon)
        if type(horizon) is not int or horizon < 1 or not isinstance(targets, dict) or not targets:
            raise ValueError("each positive prediction horizon needs a nonempty target dictionary")
        if horizon in normalized:
            raise ValueError("duplicate prediction horizon")
        for prediction in targets.values():
            # Validate declarations before spending frames, independently of measurements.
            example = (False if isinstance(prediction, dict) and "probability" in prediction
                       else prediction.get("value") if isinstance(prediction, dict) else prediction)
            _prediction_score(prediction, example)
        normalized[horizon] = copy.deepcopy(targets)
    requested_actions = [action_id(action) for action in actions]
    largest = max(normalized)
    if largest > len(requested_actions):
        raise ValueError("the action sequence must cover every prediction horizon")
    initial = env.restore(checkpoint)
    rows = list(env.actions(requested_actions[:largest]))
    reports = []
    for horizon in sorted(normalized):
        prefix = rows[:horizon]
        actual = {
            "reward": sum(row["reward"] for row in prefix),
            "terminated": any(row["terminated"] for row in prefix),
            "truncated": any(row["truncated"] for row in prefix),
        }
        if len(prefix) < horizon:
            reports.append({
                "horizon": horizon, "steps_observed": len(prefix),
                "ended_before_horizon": True, "status": "unknown",
                "prediction": normalized[horizon], "observed_prefix": actual,
                "actual": {name: None for name in normalized[horizon]},
                "scores": {name: {"status": "unknown", "reason": "horizon_not_observed"}
                           for name in normalized[horizon]},
            })
            continue
        if measure is not None:
            measured = measure(copy.deepcopy(initial), copy.deepcopy(prefix))
            if not isinstance(measured, dict) or any(key in actual for key in measured):
                raise ValueError("measure must return a dictionary without reserved target names")
            actual.update(measured)
        unknown = set(normalized[horizon]) - set(actual)
        if unknown:
            raise ValueError("prediction has no measured target: " + ", ".join(sorted(unknown)))
        scores = {name: _prediction_score(prediction, actual[name])
                  for name, prediction in normalized[horizon].items()}
        reports.append({
            "horizon": horizon,
            "steps_observed": len(prefix),
            "ended_before_horizon": len(prefix) < horizon,
            "status": "scored",
            "prediction": normalized[horizon],
            "actual": {name: actual[name] for name in normalized[horizon]},
            "scores": scores,
        })
    return Report({
        "summary": {"horizons": len(reports), "unknown": sum(r["status"] == "unknown" for r in reports)},
        "label": label,
        "checkpoint": getattr(checkpoint, "id", checkpoint),
        "continuation": "exact",
        "history": env.history_id,
        "horizons": reports,
    })
