"""Executable hypotheses, bounded discriminating search and replayable experiments."""
import copy
import itertools
import json
import math

from environment import local_path
from instruments import find_state
from predictions import CHOICE_RULE, choice_regret, derived_choice, interval, interval_order, observed_order
from reports import Report, _error, _integer, measure_targets, measured_utility, run_branch
from policy_bundle import capture_policy
from repair import replay_case


def _json(value):
    return json.loads(json.dumps(value, allow_nan=False))


def _forecast(models, context, names, horizon, choose, tolerance):
    if not models or not all(callable(m) for m in models.values()):
        raise ValueError("provide executable model callbacks")
    if len(names) < 2 or type(tolerance) not in (int, float) or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("at least two alternatives and finite nonnegative tolerance required")
    if choose is not None and (set(choose) != set(models) or not all(callable(f) for f in choose.values())):
        raise ValueError("choose maps every model to its actual decision callback")
    predictions = {m: {a: interval(predict(_json(context), a, horizon)) for a in names}
                   for m, predict in models.items()}
    declared = {m: choose[m](_json(context), _json(p)) for m, p in predictions.items()} if choose else {}
    if any(choice not in names for choice in declared.values()):
        raise ValueError("decision callback returned an unknown alternative")
    derived = {m: derived_choice(bounds) for m, bounds in predictions.items()}
    pairs = list(itertools.combinations(names, 2))
    orders = {m: [interval_order(p[a], p[b], tolerance) for a, b in pairs] for m, p in predictions.items()}
    disagreement = any(len({row[i] for row in orders.values() if row[i] is not None}) > 1
                       for i in range(len(pairs))) or len(set(declared.values())) > 1
    disagreement |= any(max(p[a][0] for p in predictions.values()) > min(p[a][1] for p in predictions.values()) + tolerance
                        for a in names)
    return dict(predictions=predictions, derived_choice=derived, choice_rule=CHOICE_RULE,
                **({"declared_choice": declared} if declared else {}),
                pairs=pairs, orders=orders, disagreement=disagreement)


def find_disagreement(env, models, alternatives, *, driver, context, horizon,
                      max_steps, checkpoint=None, choose=None, tolerance=0):
    """Find a public arrival with incompatible forecasts; this is not yet a CE.

    context(observation, driver) supplies JSON features/parameters from public memory.
    When checkpoint is provided, driver must already have compatible memory.
    The returned checkpoint owns a copy of the advanced driver; release it after use.
    """
    _integer(horizon, 1)
    driver = copy.deepcopy(driver)
    if checkpoint is not None:
        env.restore(checkpoint)
    latest = {}
    def interesting(observation):
        state = _json(context(observation, driver))
        prediction = _forecast(models, state, list(alternatives), horizon, choose, tolerance)
        latest.update(context=state, forecast=prediction)
        return prediction["disagreement"]
    found = find_state(env, interesting, driver=driver, max_steps=max_steps, label="model-disagreement")
    return dict(**found, **latest, scope="bounded search; not-found is not verification")


def test_hypotheses(env, checkpoint, models, alternatives, *, context, sources,
                    measure, metric, max_steps, memory_provenance, choose=None, tolerance=0):
    """Compute forecasts before observing any closed-loop alternative.

    models[name](context, alternative_name, max_steps) -> utility or [low, high].
    Alternatives are compatible stateful policies; their act() may replan.
    measure(initial, rows, context) returns {"utility": value} when determined.
    sources is a policy file/directory containing model, controller and test code.
    Source capture records declared provenance, not a proof of callback dependency closure.
    """
    _integer(max_steps, 1)
    if not metric or not callable(measure) or set(memory_provenance) != set(alternatives) or not all(memory_provenance.values()):
        raise ValueError("declare metric, measurement and memory provenance for every alternative")
    policies = {name: copy.deepcopy(policy) for name, policy in alternatives.items()}
    if not all(callable(getattr(p, "act", None)) for p in policies.values()):
        raise ValueError("alternatives must supply act(observation)")
    _, files, manifest = capture_policy(local_path(sources))
    context = _json(context)
    forecast = _forecast(models, context, list(policies), max_steps, choose, tolerance)
    trials, actual = [], {}
    for name, policy in policies.items():
        initial, rows, execution = run_branch(env, checkpoint, max_steps,
                                               lambda: env.rollout(policy, max_steps=max_steps))
        value, measured = None, {}
        try:
            measured = measure_targets(measure, initial, rows, execution)
            value = measured_utility(measured)
        except Exception as error:
            execution["measurement_error"] = _error(error)
        actual[name] = value
        trials.append(dict(name=name, value=value, measurements=measured,
                           observed_return=sum(row["reward"] for row in rows) if initial is not None else None, **execution))
    checks = []
    for model, predictions in forecast["predictions"].items():
        for name, (low, high) in predictions.items():
            value = actual[name]
            checks.append(dict(model=model, alternative=name, predicted=[low, high], actual=value,
                               violated=None if value is None else not low-tolerance <= value <= high+tolerance))
    ranking = []
    for model, orders in forecast["orders"].items():
        for (a, b), predicted in zip(forecast["pairs"], orders):
            observed = observed_order(actual[a], actual[b], tolerance)
            ranking.append(dict(model=model, a=a, b=b, predicted=predicted, observed=observed,
                                wrong=None if predicted is None or observed is None else predicted != observed))
    regrets = {key: {model: choice_regret(actual, choice) for model, choice in forecast[key].items()}
               for key in ("derived_choice", "declared_choice") if key in forecast}
    return Report(summary=dict(violations=sum(c["violated"] is True for c in checks),
                               wrong_rankings=sum(r["wrong"] is True for r in ranking),
                               unknown=sum(c["violated"] is None for c in checks)),
                  context=context, start_history=checkpoint.history,
                  metric=metric, max_steps=max_steps, tolerance=tolerance, forecast=forecast,
                  regret=regrets, checks=checks, rankings=ranking, trials=trials,
                  memory_provenance=_json(memory_provenance), source_manifest=manifest, sources=files)


def run_hypothesis_cases(env, cases, build):
    """Replay {recipe, experiment} records; build(env, checkpoint, case) gives test kwargs.

    Keep the original metric, horizon and tolerance when testing a repaired model.
    New representations and appropriately reconstructed policy memory belong in build.
    Each yielded report can be persisted immediately, preserving partial suites.
    """
    for case in cases:
        checkpoint = None
        try:
            checkpoint = replay_case(env, case["recipe"])
            kwargs = build(env, checkpoint, case)
            if any(kwargs[k] != case["experiment"][k] for k in ("metric", "max_steps", "tolerance")):
                raise ValueError("changed test meaning; create a separately identified experiment")
            if set(kwargs["alternatives"]) != {trial["name"] for trial in case["experiment"]["trials"]}:
                raise ValueError("changed alternatives; create a separately identified experiment")
            report = test_hypotheses(env, checkpoint, **kwargs)
        except Exception as exc:
            report = Report(summary=dict(outcome="unknown", case=case["recipe"]["name"]),
                         error=type(exc).__name__ + ": " + str(exc))
        finally:
            if checkpoint is not None:
                checkpoint.release()
        yield report
