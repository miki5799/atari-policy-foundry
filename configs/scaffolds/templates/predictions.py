"""Public multi-step forecasts and observed-prefix scoring."""
import copy
import math

from environment import action_id


class Report(dict):
    """Print the summary; explicit JSON serialization retains all result data."""
    def __repr__(self):
        return json.dumps(self["summary"], ensure_ascii=False)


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
