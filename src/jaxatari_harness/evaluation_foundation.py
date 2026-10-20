"""Pure Foundation bounded complete-panel scoring, separate from natural-only IQM.

Source functions below retain exact ASTs from common/result_contract.py and
common/scoring_contract.py at Pi fd486b4123f311013165729f5a72da6d80f045a0.
The voluntary-Journal profile's runtime is 9e4afc0452305f2cf712a25a36833309c4c8a6ac
(instruction selection edb8e4fbd39d0423b96964a44922a1d8d286f0d1); both modules
are byte-identical across those runtime pins. SHA-256, respectively:
fbb600d6ad6d0edeb5b053217bb158fea94866e8d0c20ef6f5458af53f123c8f
16d3080d0d5b4e19262c659b0740dbd069631247426993fef623bd83c60abdbd

Adaptation: combine the two pure modules and add an explicit resolved-profile
adapter. No JAX, games, model, filesystem, retries, reservations or lifecycle.
"""
from __future__ import annotations

import math
from collections import Counter

SCHEMA = "foundry-result-v1"
NATURAL = {"game_over", "natural_terminal"}
HORIZON = {"decision_guard", "frame_guard", "frame_horizon", "decision_horizon"}
ERRORS = {"learner_error", "simulator_error", "broker_error", "unknown_execution_error"}


def dimensions(record):
    """Derive additive fields from explicit ends; ambiguous errors stay unknown."""
    outcome = record.get("outcome") or record.get("termination_reason")
    status = record.get("status", "unknown")
    if ((status in ("failed", "cancelled") or record.get("execution_status") in ("failed","interrupted","unknown")) and outcome in NATURAL | HORIZON) or (status == "censored" and outcome in NATURAL):
        end, execution, censor = "conflicting_end_evidence", "unknown", "conflicting_end_evidence"
    elif outcome in NATURAL:
        end, execution, censor = "natural", "succeeded", None
    elif outcome in HORIZON:
        end, execution, censor = "horizon", "succeeded", "declared_horizon"
    elif outcome == "operational_timeout":
        end, execution, censor = "operational_timeout", "interrupted", "operational_timeout"
    elif outcome in ("user_cancelled", "evaluation_cancelled") or status == "cancelled":
        end, execution, censor = "user_cancelled", "interrupted", "user_cancelled"
    elif outcome in ERRORS or status == "failed":
        end, execution, censor = outcome if outcome in ERRORS else "unknown_execution_error", "failed", "execution_error"
    else:
        end, execution, censor = "unknown", "running" if status in ("running", "queued") else "unknown", None
    value = record.get("return")
    valid = (execution == "succeeded" and isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
             and record.get("valid_completed_return") is not False and not record.get("semantic_conflict"))
    return dict(result_schema=SCHEMA, execution_status=execution, episode_end=end,
                censor_reason=censor, return_scope="natural_episode" if end == "natural" else
                "declared_horizon" if end == "horizon" else "incomplete_prefix",
                valid_completed_return=valid,
                semantic_conflict=end == "conflicting_end_evidence" or bool(record.get("semantic_conflict")),
                error_scope=end if execution == "failed" else None)


def episode(record):
    return {**record, **dimensions(record)}


def _estimate(values, denominator):
    values = sorted(values)
    n = len(values)
    return dict(n=n, denominator=denominator, missing=max(0, denominator-n), excess=max(0, n-denominator),
                mean=sum(values)/n if n else None,
                median=(values[(n-1)//2]+values[n//2])/2 if n else None)


def aggregate(records, *, expected, expected_seeds=None, frozen_policy_unchanged=True, learner_status="unknown",
              reporting_errors=()):
    records = [episode(record) for record in records]
    valid = [r for r in records if r["valid_completed_return"]]
    natural = [r for r in valid if r["episode_end"] == "natural"]
    identifiers = [r.get("seed") for r in records]
    identifiers_valid = all(type(seed) is int and seed >= 0 for seed in identifiers)
    panel_matches = identifiers_valid and len(records) == expected and len(set(identifiers)) == len(identifiers)
    if expected_seeds is not None:
        panel_matches = (panel_matches and len(expected_seeds) == expected and
                         all(type(seed) is int and seed >= 0 for seed in expected_seeds) and
                         len(set(expected_seeds)) == len(expected_seeds) and set(identifiers) == set(expected_seeds))
    complete = frozen_policy_unchanged and len(valid) == expected and panel_matches
    return dict(result_schema=SCHEMA,
                gameplay_status="completed" if complete else "completed_with_limitations",
                learner_status=learner_status,
                reporting_status="failed" if reporting_errors else "succeeded",
                reporting_errors=list(reporting_errors),
                expected_episodes=expected, recorded_episodes=len(records),
                missing_episode_records=max(0, expected-len(records)),
                excess_episode_records=max(0, len(records)-expected), panel_identity_complete=panel_matches,
                episode_end_counts=dict(Counter(r["episode_end"] for r in records)),
                bounded_returns=_estimate([r["return"] for r in valid], expected),
                natural_returns=_estimate([r["return"] for r in natural], expected),
                natural_subset_note="Conditional subset, not an unconditional policy estimate; horizon censoring may be informative.",
                episodes=records)


def reporting_failure(result, error):
    """A downstream failure preserves gameplay and all original score evidence."""
    return {**result, "reporting_status": "failed",
            "reporting_errors": [*result.get("reporting_errors", []), str(error)]}


REVISION = "jaxatari-bounded-raw-return-v1"


def contract(native_frame_horizon, max_decisions, action_repeat=4):
    for value in (native_frame_horizon, max_decisions, action_repeat):
        if type(value) is not int or value <= 0:
            raise ValueError("Positive integer scoring bounds required")
    if action_repeat != 4 or max_decisions * action_repeat != native_frame_horizon:
        raise ValueError("This scoring revision requires matching native/decision horizons at repeat4")
    return {"revision": REVISION, "native_frame_horizon": native_frame_horizon,
            "max_decisions": max_decisions, "action_repeat": action_repeat,
            "estimand": "unmodified raw return until min(natural termination, common native frame horizon)",
            "primary_statistic": "mean over every predeclared panel start; unavailable if panel is incomplete",
            "natural_end_convention": "episode ends; zero reward after termination, no restart and no survival bonus",
            "missingness": "no deletion, imputation, automatic retry or available-case promotion to complete primary score"}


def validate_configuration(config):
    expected = contract(config["final_episode_native_frames"], config["evaluation_max_decisions"], config["action_repeat"])
    if config.get("scoring_contract") != expected:
        raise ValueError("New scoring revision/horizon must be explicit in config and reservation")


def scored_episode(record, *, native_frame_horizon, max_decisions, action_repeat=4):
    declared = contract(native_frame_horizon, max_decisions, action_repeat)
    normalized = episode(record)
    prior_errors = record.get("scoring_errors", [])
    errors = list(prior_errors) if isinstance(prior_errors, list) and all(isinstance(e, str) for e in prior_errors) else ["invalid-prior-scoring-errors"]
    frames, decisions = record.get("native_frames"), record.get("decisions")
    accounting = (type(frames) is int and type(decisions) is int and
                  1 <= decisions <= max_decisions and 1 <= frames <= native_frame_horizon and
                  (decisions - 1) * action_repeat < frames <= decisions * action_repeat)
    if not accounting:
        errors.append("missing-or-inconsistent-native-decision-accounting")
    if normalized["episode_end"] == "horizon" and (frames != native_frame_horizon or decisions != max_decisions):
        errors.append("declared-horizon-not-fully-reached")
    for field, expected in (("scoring_contract", declared),):
        if field in record and record[field] != expected:
            errors.append("conflicting-declared-scoring-contract")
    if normalized["episode_end"] not in {"natural", "horizon"}:
        errors.append("no-natural-or-complete-horizon-end")
    if record.get("status") not in {"completed", "censored"} or record.get("error") or record.get("technical_status") in {"failed", "error", "interrupted"}:
        errors.append("execution-not-successfully-completed")
    if not normalized["valid_completed_return"] and not errors:
        errors.append("invalid-result-contract-evidence")
    errors = list(dict.fromkeys(errors))
    eligible = normalized["valid_completed_return"] and not errors
    return {**normalized, "scoring_contract": declared, "scoring_eligible": bool(eligible),
            "scoring_errors": errors, "valid_completed_return": bool(eligible),
            "return_scope": normalized["return_scope"] if eligible else "incomplete_or_invalid_prefix",
            "bounded_return": normalized["return"] if eligible else None,
            "observed_prefix_return": record.get("return")}


def scored_panel(records, *, expected_seeds, native_frame_horizon, max_decisions,
                 action_repeat=4, frozen_policy_unchanged=True, learner_status="unknown", reporting_errors=()):
    declared = contract(native_frame_horizon, max_decisions, action_repeat)
    if (not isinstance(expected_seeds, list) or not expected_seeds or
            any(type(s) is not int or not 0 <= s < 2**32 for s in expected_seeds) or
            len(set(expected_seeds)) != len(expected_seeds)):
        raise ValueError("Explicit nonempty distinct uint32 panel starts required")
    rows = [scored_episode(row, native_frame_horizon=native_frame_horizon,
                           max_decisions=max_decisions, action_repeat=action_repeat) for row in records]
    reporting_errors = [*reporting_errors, *("seed " + str(row.get("seed")) + ": " + row.get("cleanup_error", "episode reporting failed")
                                           for row in rows if row.get("reporting_status") == "failed")]
    result = aggregate(rows, expected=len(expected_seeds), expected_seeds=expected_seeds,
                       frozen_policy_unchanged=frozen_policy_unchanged, learner_status=learner_status,
                       reporting_errors=reporting_errors)
    result["episodes"] = rows  # Preserve stricter accounting/return scopes after legacy normalization.
    complete = result["gameplay_status"] == "completed"
    bounded = result["bounded_returns"]
    valid_planned = 0
    for seed in expected_seeds:
        matches = [row for row in rows if type(row.get("seed")) is int and row["seed"] == seed]
        valid_planned += len(matches) == 1 and matches[0]["scoring_eligible"]
    result["scoring"] = {"contract": declared, "expected_seeds": list(expected_seeds),
                         "status": "complete" if complete else "incomplete",
                         "primary_mean": bounded["mean"] if complete else None,
                         "valid_n": valid_planned, "planned_denominator": len(expected_seeds),
                         "invalid_or_unrecorded": len(expected_seeds)-valid_planned,
                         "eligible_record_n": bounded["n"], "panel_identity_complete": result["panel_identity_complete"],
                         "available_case_mean": bounded["mean"],
                         "available_case_scope": "Descriptive valid subset; never a complete-panel primary value when incomplete.",
                         "natural_subset_scope": "Conditional diagnostic only; never the primary policy-selection score.",
                         "comparison_rule": "Compare matched predeclared panel, runtime, horizon and scoring revision; keep failures visible."}
    return result


def _profile_configuration(profile):
    """Select, rather than flatten, the two retained composition layouts."""
    if "foundation_contract" in profile:
        # Voluntary Journal selected the 9e4 telemetry composition separately
        # from its edb8 instruction-only source; preserve that nested authority.
        config = profile["foundation_contract"]
    else:
        # Pi retains these fields at the resolved profile's top level.
        config = {
            "final_episode_native_frames": profile["final_episode_native_frames"],
            "evaluation_max_decisions": profile["final_max_decisions"],
            "action_repeat": profile["action_repeat"],
            "scoring_contract": profile["scoring_contract"],
            "resource_contract": profile["resource_contract"],
            "learning_seconds": profile["learning_seconds"],
            "final_panel_size": profile["final_panel_size"],
        }
    validate_configuration(config)
    return config


def summarize(records, *, profile, expected_seeds, frozen_policy_unchanged=True,
              learner_status="unknown", reporting_errors=()):
    """Return the source final-scoring fields and available-case diagnostics.

    ``expected_seeds`` must be the entire immutable reserved panel, never the
    subset with results. ``scoring.primary_mean`` alone is the complete-panel
    primary value. Horizon-censored successful returns can be eligible; an
    operational timeout, missing/duplicate start, bad native accounting or
    changed frozen identity cannot produce that primary mean.

    Run metadata (finished_at, run_kind, continuation and general limitation)
    belongs to the caller. Neither reporting failure nor learner exit status is
    silently converted into a different gameplay/scoring result.

    The caller also enforces reserved panel size/freshness and supplies the
    actual combined runtime/policy identity check. This pure adapter validates
    the declared scoring bounds and panel record identity, without consulting
    any registry or inferring unrecorded starts from the available results.
    """
    config = _profile_configuration(profile)
    # The source supervisor sorts by the declared starts before final_scoring.
    rows = sorted(records, key=lambda row: expected_seeds.index(row.get("seed"))
                  if row.get("seed") in expected_seeds else len(expected_seeds))
    result = scored_panel(rows, expected_seeds=expected_seeds,
                          native_frame_horizon=config["final_episode_native_frames"],
                          max_decisions=config["evaluation_max_decisions"],
                          action_repeat=config["action_repeat"],
                          frozen_policy_unchanged=frozen_policy_unchanged,
                          learner_status=learner_status, reporting_errors=reporting_errors)
    rows = result["episodes"]
    values = sorted(row["return"] for row in rows if row["valid_completed_return"])
    natural = [row["return"] for row in rows
               if row["valid_completed_return"] and row["episode_end"] == "natural"]
    natural_mean = sum(natural)/len(natural) if natural else None
    reference = {"mspacman": (307.3, 6951.6), "frostbite": (65.2, 4334.7),
                 "seaquest": (68.4, 42054.7), "kangaroo": (52.0, 3035.0)}.get(profile["game"])
    result.update(
        status=result["gameplay_status"],
        runtime_and_policy_unchanged=frozen_policy_unchanged,
        full_natural_episodes=sum(row.get("outcome") == "game_over" for row in rows),
        guard_censored=sum(row.get("outcome") == "decision_guard" for row in rows),
        completed_returns_mean=sum(values)/len(values) if values else None,
        completed_returns_median=(values[(len(values)-1)//2]+values[len(values)//2])/2 if values else None,
        completed_returns_mean_scope="Available valid bounded subset; only scoring.primary_mean is the complete-panel primary score.",
        natural_returns_mean=natural_mean,
        natural_mean_scope="conditional subset if any episodes are censored or failed",
        failed_episodes=sum(row.get("status") == "failed" for row in rows),
        operational_censored=sum(row.get("outcome") == "operational_timeout" for row in rows),
        natural_hns_mean_percent=100*(natural_mean-reference[0])/(reference[1]-reference[0]) if natural and reference else None,
        hns_reference_status="available" if reference else "unavailable; raw return only",
        resource_contract=config["resource_contract"], scoring_contract=config["scoring_contract"],
        learning_safety_seconds=config["learning_seconds"],
        final_episode_native_frames=config["final_episode_native_frames"],
        final_panel_size=config["final_panel_size"],
    )
    if len(values) == 20:
        result["completed_returns_iqm"] = sum(values[5:15])/10
    return result
