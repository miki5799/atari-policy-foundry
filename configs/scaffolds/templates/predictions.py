"""Public multi-step forecasts and observed-prefix scoring."""
import copy
import math

from environment import action_id
from reports import Report, _error, measure_targets, prefix_context, run_branch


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
    measure(initial, rows, context) can supply additional targets, including
    those determined from a partial prefix. Return a dict; omit unknown targets.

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
    if measure is not None and not callable(measure):
        raise ValueError("measure must be callable")
    initial, rows, execution = run_branch(env, checkpoint, largest,
                                          lambda: env.actions(requested_actions[:largest]))
    reports = []
    errors = []
    for horizon, predictions in sorted(normalized.items()):
        prefix = rows[:horizon]
        context = prefix_context(
            prefix, horizon, error=execution.get("error") if len(prefix) < horizon else None,
            empty_end=execution["reason"] if not rows else None,
        )
        observed = dict(reward=sum(row["reward"] for row in prefix),
                        terminated=any(row["terminated"] for row in prefix) or
                        (not rows and execution["reason"] == "natural_end"),
                        truncated=any(row["truncated"] for row in prefix))
        determined = len(prefix) == horizon or observed["terminated"]
        actual = dict(observed) if determined else {}
        try:
            measured = measure_targets(measure, initial, prefix, context)
            if measured.keys() & observed.keys():
                raise ValueError("measurement cannot replace built-in targets")
            actual.update(measured)
        except Exception as error:
            errors.append({"horizon": horizon, "error": _error(error)})
        targets = {}
        for name, prediction in predictions.items():
            value = actual.get(name)
            score, reason = None, None
            if value is not None:
                try:
                    score = _prediction_score(prediction, value)
                except Exception as error:
                    errors.append({"horizon": horizon, "target": name, "error": _error(error)})
                    reason = "scoring_error"
            else:
                reason = "target_unavailable" if len(prefix) == horizon else "horizon_not_observed"
            targets[name] = dict(prediction=prediction, actual=value, score=score, reason=reason)
        reports.append(dict(horizon=horizon, execution=context, observed=observed, targets=targets))
    if errors:
        execution["measurement_errors"] = errors
    unknown = sum(target["score"] is None for report in reports for target in report["targets"].values())
    return Report(summary=dict(horizons=len(reports), unknown_targets=unknown), label=label,
                  checkpoint=getattr(checkpoint, "id", checkpoint), continuation="exact",
                  horizons=reports, **execution)


CHOICE_RULE = "largest interval midpoint; input order breaks ties"


def interval(value):
    bounds = list(value) if isinstance(value, (list, tuple)) else [value, value]
    if len(bounds) != 2 or any(type(x) not in (int, float) or not math.isfinite(x) for x in bounds) or bounds[0] > bounds[1]:
        raise ValueError("prediction must be a finite value or ordered [lower, upper]")
    return bounds


def interval_order(left, right, tolerance):
    low, high = left
    other_low, other_high = right
    if low > other_high + tolerance:
        return 1
    if other_low > high + tolerance:
        return -1
    return 0 if low == high and other_low == other_high and abs(low - other_low) <= tolerance else None


def observed_order(left, right, tolerance):
    if left is None or right is None:
        return None
    delta = left - right
    return 1 if delta > tolerance else -1 if delta < -tolerance else 0


def derived_choice(bounds):
    return max(bounds, key=lambda name: bounds[name][0] / 2 + bounds[name][1] / 2)


def choice_regret(actual, choice):
    """Regret requires the selected and all compared alternatives to be measured."""
    if choice is None or any(value is None for value in actual.values()):
        return None
    return max(actual.values()) - actual[choice]
