"""Research completion gates composed by a named profile's declarations.

This checks research evidence only. Policy eligibility, runtime identity,
process closure, freeze and final-result validity belong to their existing
owners. Historical artifact gates require changed bytes, not prose quality.
"""
from hashlib import sha256
import json
from pathlib import Path


class CompletionError(RuntimeError):
    pass


STOP_ROOT_FIELDS = {
    "decision", "reason", "unresolved_high_value_uncertainties", "candidate_experiments",
}
STOP_EXPERIMENT_FIELDS = {
    "experiment", "estimated_native_frames", "expected_information", "reason_not_run",
}


def normalize_completion_contract(config):
    """Validate an explicit profile ``completion`` object without running gates.

    ``required_artifacts`` lists capsule basenames whose bytes must differ from
    their exported hash. ``required_folds`` maps exact wire names to minimum
    consumed counts. ``stop_certificate`` is ``none`` or ``conditional``.
    ``stop_field_errors`` preserves generic versus enumerated source diagnostics.
    """
    fields = {"required_artifacts", "required_folds", "stop_certificate", "stop_field_errors"}
    if not isinstance(config, dict) or set(config).difference(fields):
        raise ValueError("invalid completion contract fields")
    artifacts = config.get("required_artifacts", [])
    if (not isinstance(artifacts, list)
            or any(not isinstance(name, str) or not name or Path(name).name != name or name in (".", "..") for name in artifacts)
            or len(set(artifacts)) != len(artifacts)):
        raise ValueError("required_artifacts must be distinct capsule basenames")
    folds = config.get("required_folds", {})
    if (not isinstance(folds, dict)
            or any(not isinstance(name, str) or not name or type(count) is not int or count < 1 for name, count in folds.items())):
        raise ValueError("required_folds must map panel names to positive consumed counts")
    stop = config.get("stop_certificate", "none")
    errors = config.get("stop_field_errors", "enumerated")
    if stop not in ("none", "conditional") or errors not in ("generic", "enumerated"):
        raise ValueError("invalid stop certificate contract")
    return {"required_artifacts": list(artifacts), "required_folds": dict(folds),
            "stop_certificate": stop, "stop_field_errors": errors}


def stop_certificate_required(budget, learner_exit_code):
    """Source rule: exit 0, at least 10% frames and at least 600s remaining."""
    remaining_frames = budget["native_frame_budget"] - budget["charged_native_frames"]
    return (learner_exit_code == 0 and remaining_frames >= budget["native_frame_budget"] * .10
            and budget["seconds_remaining"] >= 600)


def validate_stop_certificate(path, *, field_errors="enumerated"):
    """Validate the historical supervisor STOP structure without strengthening it.

    Empty uncertainty/experiment lists and extra fields are accepted by the
    sources. Integer frame costs exclude booleans. Public validate-stop preflight
    is available only where its pinned public client exports that command.
    """
    if field_errors not in ("generic", "enumerated"):
        raise ValueError("field_errors must be generic or enumerated")
    try:
        certificate = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError):
        raise CompletionError("early voluntary stop requires a valid STOP.json") from None
    if not isinstance(certificate, dict) or not STOP_ROOT_FIELDS.issubset(certificate):
        message = ("STOP.json is missing required fields" if field_errors == "generic" else
                   "STOP.json requires fields: " + ", ".join(sorted(STOP_ROOT_FIELDS)))
        raise CompletionError(message)
    if certificate["decision"] != "stop" or not isinstance(certificate["reason"], str) or len(certificate["reason"].strip()) < 80:
        raise CompletionError("STOP.json must explicitly justify the stop")
    uncertainties = certificate["unresolved_high_value_uncertainties"]
    experiments = certificate["candidate_experiments"]
    if (not isinstance(uncertainties, list) or any(not isinstance(item, str) or not item.strip() for item in uncertainties)
            or not isinstance(experiments, list)):
        raise CompletionError("STOP.json uncertainties and experiments must be structured lists")
    for experiment in experiments:
        if not isinstance(experiment, dict) or not STOP_EXPERIMENT_FIELDS.issubset(experiment):
            message = ("each STOP.json experiment needs cost, value and reason-not-run fields" if field_errors == "generic" else
                       "each candidate experiment requires fields: " + ", ".join(sorted(STOP_EXPERIMENT_FIELDS)))
            raise CompletionError(message)
        if (not isinstance(experiment["experiment"], str) or not experiment["experiment"].strip()
                or type(experiment["estimated_native_frames"]) is not int
                or experiment["estimated_native_frames"] < 0
                or not isinstance(experiment["expected_information"], str)
                or not experiment["expected_information"].strip()
                or not isinstance(experiment["reason_not_run"], str)
                or not experiment["reason_not_run"].strip()):
            raise CompletionError("invalid STOP.json candidate experiment")
    return certificate


def validate_completion(capsule, *, initial_artifact_hashes, budget, learner_exit_code,
                        panels, contract):
    """Validate declared research gates and return evidence for the freeze record.

    ``panels`` is a DevelopmentPanels instance or its persisted snapshot. The
    exported filename/SHA-256 map is passed unchanged as initial_artifact_hashes.
    No inference is made from an identifier, version, capabilities or filenames.
    """
    contract = normalize_completion_contract(contract)
    capsule = Path(capsule)
    artifacts = {}
    for name in contract["required_artifacts"]:
        artifact = capsule / name
        if not artifact.is_file():
            raise CompletionError(f"learner did not update required research artifact {name}")
        digest = sha256(artifact.read_bytes()).hexdigest()
        if digest == initial_artifact_hashes.get(name):
            raise CompletionError(f"learner did not update required research artifact {name}")
        artifacts[name] = digest
    fold_status = panels.snapshot() if hasattr(panels, "snapshot") else panels
    for name, minimum in contract["required_folds"].items():
        row = fold_status.get(name, {}) if isinstance(fold_status, dict) else {}
        consumed = row.get("folds_consumed") if isinstance(row, dict) else None
        if type(consumed) is not int or consumed < minimum:
            raise CompletionError(f"final evaluation requires {minimum} consumed {name} fold(s)")
    required = (contract["stop_certificate"] == "conditional" and
                stop_certificate_required(budget, learner_exit_code))
    certificate = (validate_stop_certificate(capsule / "STOP.json", field_errors=contract["stop_field_errors"])
                   if required else None)
    return {"research_artifacts": artifacts, "development_fold_protocol": fold_status,
            "stop_certificate_required": required, "stop_certificate": certificate}
