"""Executable public cases and decision tests, composed from existing instruments."""
import copy
import hashlib
import itertools
import json
import math

from instruments import compare_actions, compare_policies
from predictions import CHOICE_RULE, choice_regret, derived_choice, interval, interval_order, observed_order
from reports import Report, measured_utility
from run_conditions import STARTS


def _digest(rows):
    digest = hashlib.sha256()
    for row in rows:
        public = {k: v for k, v in row.items() if k not in ("index", "annotation", "start_kind", "base_history")}
        digest.update(json.dumps(public, sort_keys=True, allow_nan=False).encode() + b"\n")
    return digest.hexdigest()


def record_case(env, *, name, seed, test, test_version, versions, history=None, max_steps=None):
    """JSON recipe; keep named test definitions and versioned sources beside it."""
    if type(seed) is not int or seed < 0 or not all((name, test, test_version, versions)):
        raise ValueError("declare name, seed, test/version and source versions")
    if history is None:
        env.observe()
        history = env.history_id
    rows = list(env.history(history=history))
    if not rows or "initial_observation" not in rows[0]:
        raise ValueError("case needs a complete public history from reset")
    case = dict(name=name, seed=seed, actions=[r["action"] for r in rows if "action" in r],
                max_steps=max_steps, test=test, test_version=test_version, versions=versions,
                evidence_history=history, prefix_sha256=_digest(rows))
    return json.loads(json.dumps(case, allow_nan=False))


def replay_case(env, case):
    """Reproduce a saved public prefix, then return a caller-owned checkpoint."""
    start = env.reset if STARTS else env.repeat
    start(case["seed"], max_steps=case["max_steps"])
    for _ in env.actions(case["actions"]):
        pass
    if _digest(env.history()) != case["prefix_sha256"]:
        raise ValueError("setup_mismatch")
    return env.clone(label=case["name"])


def run_cases(env, cases, factories, tests, *, versions, baseline):
    """Yield one report per case; append each to JSONL to retain partial suites.

    tests[name] = {version: ..., contract: {...run_contract kwargs...}}.
    Fresh factories are conditioned on the recorded observation prefix. They do
    not inherit another candidate's state or prove their own natural arrival.
    """
    if len(factories) < 2 or baseline not in factories or set(versions) != set(factories):
        raise ValueError("declare factories, baseline and a version for every policy")
    if not all(callable(f) for f in factories.values()) or not all(versions.values()):
        raise ValueError("factories must be callable and versions nonempty")
    for case in cases:
        report = dict(case=copy.deepcopy(case), versions=copy.deepcopy(versions),
                      outcome="unknown", setup_native_frames=None, comparison=None)
        checkpoint = None
        try:
            spec = tests[case["test"]]
            if spec["version"] != case["test_version"]:
                raise ValueError("test version mismatch; do not reinterpret an old case")
            checkpoint = replay_case(env, case)
            report["setup_native_frames"] = sum(r.get("native_frames", 0) for r in env.history())
            policies = {name: env.replay_memory(factory(), history=checkpoint.history)
                        for name, factory in factories.items()}
            comparison = compare_policies(env, checkpoint, policies, baseline=baseline,
                memory_provenance={name: "recorded-observation-prefix" for name in policies},
                **spec["contract"])
            report.update(outcome="tested", comparison=comparison)
        except Exception as error:
            # Preserve failures as unknown; never silently pass an unexecuted case.
            report.update(reason="setup_mismatch" if str(error) == "setup_mismatch" else "error",
                          error=type(error).__name__ + ": " + str(error))
        finally:
            if checkpoint is not None:
                checkpoint.release()
        report["observed_history"] = env.history_id
        trials = report["comparison"]["trials"] if report["comparison"] else []
        report["summary"] = dict(case=case["name"], outcome=report["outcome"],
            unknown=sum(t["outcome"] == "unknown" for t in trials) if trials else 1,
            regressions=sum(t["versus_baseline"] == "worse" for t in trials),
            improvements=sum(t["versus_baseline"] == "better" for t in trials))
        yield Report(report)


def test_decisions(env, checkpoint, sequences, predictions, *, model_version,
                   measure=None, tolerance=0):
    """Predeclare utilities. A measurement can return {"utility": value} or omit it."""
    if not model_version or set(predictions) != set(sequences):
        raise ValueError("declare model version and a prediction for every alternative")
    bounds = {name: interval(value) for name, value in predictions.items()}
    if type(tolerance) not in (int, float) or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and nonnegative")

    if measure is not None and not callable(measure):
        raise ValueError("measure must be callable")

    def utility(initial, rows, context):
        if measure is not None:
            targets = measure(initial, rows, context)
            measured_utility(targets)
            return targets
        if context["status"] == "completed":
            return {"utility": sum(row["reward"] for row in rows)}
        return {}

    observed = compare_actions(env, checkpoint, sequences, measure=utility)
    actual = {trial["name"]: measured_utility(trial["measurements"]) for trial in observed["trials"]}
    pairs = []
    for a, b in itertools.combinations(bounds, 2):
        predicted = interval_order(bounds[a], bounds[b], tolerance)
        order = observed_order(actual[a], actual[b], tolerance)
        pairs.append(dict(a=a, b=b, predicted_order=predicted, observed_order=order,
                          correct=None if predicted is None or order is None else predicted == order))
    choice = derived_choice(bounds)
    return Report(summary=dict(pairs=len(pairs), wrong=sum(p["correct"] is False for p in pairs),
                               unknown=sum(p["correct"] is None for p in pairs)),
                  model_version=model_version, predictions=bounds, actual=actual, pairs=pairs,
                  derived_choice=choice, choice_rule=CHOICE_RULE,
                  derived_regret=choice_regret(actual, choice), comparison=observed)
