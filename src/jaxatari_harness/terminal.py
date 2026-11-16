"""Registered execution and the end-of-run record.

Scientific results remain the controller's bytes. The end of a run writes its
metadata, removes owned credentials and records the maintenance stage; none of
these can turn a finished run into a failed one. Compression and upload happen
later through maintenance.py.
"""
from pathlib import Path

from . import archival, maintenance, run_metadata, storage, usage
from .execution import execute


class _ObservedRun:
    def __init__(self, run):
        self.run = run
        self.policy = None
        self.result = None
        self.failed_phase = None
        self.close_succeeded = False
        self.close_error = None

    def __getattr__(self, name):
        return getattr(self.run, name)

    def freeze(self):
        self.policy = self.run.freeze()
        return self.policy

    def learning_result(self, policy):
        self.result = self.run.learning_result(policy)
        return self.result

    def failed(self, phase, error):
        self.failed_phase = phase
        return self.run.failed(phase, error)

    def close(self):
        try:
            self.run.close()
        except BaseException as error:
            self.close_error = error
            raise
        self.close_succeeded = True


def _error(phase, error):
    return {"phase": phase, "error_type": type(error).__name__, "message": str(error)[:1000]}


def execute_registered(recipe, run, reservation, *, repository=None):
    """Execute once, then record the run's end; only a lifecycle failure raises.

    Metadata, credential cleanup and catalog failures are logged in
    terminal-report.json with reporting_status "failed".
    """
    observed = _ObservedRun(run)
    primary = None
    result = None
    try:
        result = execute(recipe, observed)
    except BaseException as error:
        primary = error
    report = {"schema": "jaxatari-core-terminal-report-v2",
        "run_id": reservation["run_id"], "recipe_sha256": recipe.sha256,
        "scientific_result": {"returned": result is not None,
            "recorded_status": (result or observed.result or {}).get("status"),
            "scope": "Controller result; independent of metadata and maintenance"},
        "lifecycle": {"status": "failed" if primary is not None else "completed",
                      "owned_close_succeeded": observed.close_succeeded,
                      "ownership_scope": "adapter-owned writers only"},
        "metadata": {"status": "pending"}, "cleanup": {"status": "skipped"},
        "usage": {"status": "pending"},
        "compression": {"status": "not_started"}, "upload": {"status": "not_started"},
        "maintenance": maintenance.initial(lifecycle_succeeded=primary is None,
                                           closed=observed.close_succeeded, result=result),
        "errors": []}
    if primary is not None:
        report["errors"].append(_error(observed.failed_phase or "close", primary))
    if observed.close_error is not None and observed.close_error is not primary:
        report["errors"].append(_error("close", observed.close_error))
    operational = []
    try:
        outcome = getattr(run, "outcome", None)
        budget = getattr(run, "budget", None)
        if budget is None:
            budget = getattr(run, "state", {}).get("prefinal_budget")
        run_metadata.update_terminal(recipe, reservation, run.directory,
            policy=observed.policy, result=result,
            budget=budget, runtime_identity=getattr(run, "runtime_identity", None),
            completion=getattr(run, "completion_evidence", None),
            learner_exit_code=getattr(outcome, "exit_code", None),
            deadline_reached=getattr(outcome, "deadline_reached", False),
            failure=_error(observed.failed_phase or "close", primary) if primary is not None else None,
            repository=repository)
        report["metadata"] = {"status": "completed"}
    except Exception as error:
        operational.append("metadata")
        report["metadata"] = {"status": "failed"}
        report["errors"].append(_error("metadata", error))
    if observed.close_succeeded:
        try:
            report["cleanup"] = {"status": "completed", "removed": archival.remove_owned_credentials(run.directory)}
        except Exception as error:
            operational.append("cleanup")
            report["cleanup"] = {"status": "failed"}
            report["errors"].append(_error("cleanup", error))
    try:
        usage.write_usage_report(run.directory)
        report["usage"] = {"status": "completed"}
    except Exception as error:
        operational.append("usage")
        report["usage"] = {"status": "failed"}
        report["errors"].append(_error("usage", error))
    report["reporting_status"] = "failed" if operational else "completed"
    storage.atomic_json(Path(run.directory) / "terminal-report.json", report)
    try:
        run_metadata.publish_terminal_report(recipe, reservation, run.directory, report, repository=repository)
    except Exception as error:
        report["reporting_status"] = "failed"
        report["errors"].append(_error("catalog", error))
        storage.atomic_json(Path(run.directory) / "terminal-report.json", report)
    if primary is not None:
        raise primary
    return result
