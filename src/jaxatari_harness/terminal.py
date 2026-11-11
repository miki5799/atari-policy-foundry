"""Registered execution, reader publication and owned terminal compression.

Scientific results remain the controller's bytes. Reporting/archive errors have
their own receipt and exception; they never reclassify a valid result as failed.
"""
from pathlib import Path

from . import archival, run_metadata, storage
from .execution import execute


class TerminalReportingError(RuntimeError):
    """Operational reporting failed after scientific execution returned.

    ``scientific_result`` remains available and is not rewritten. The separate
    ``terminal-report.json`` names the failed reporting/compression phase.
    """
    def __init__(self, phases, scientific_result):
        self.phases = tuple(phases)
        self.scientific_result = scientific_result
        super().__init__("Scientific execution returned; terminal " + ", ".join(phases) +
                         " failed. Retained result bytes are unchanged; inspect terminal-report.json.")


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
    """Execute once; publish after owned close; compress only an eligible success.

    The adapter's close contract covers its owned backend/Broker/capture writers.
    This is not an attestation about arbitrary host processes. Failures preserve
    raw data; successful compression is a separate operational state. No archive
    attempt follows a lifecycle, close or metadata failure.
    """
    observed = _ObservedRun(run)
    primary = None
    result = None
    try:
        result = execute(recipe, observed)
    except BaseException as error:
        primary = error
    report = {"schema": "jaxatari-core-terminal-report-v1",
        "run_id": reservation["run_id"], "recipe_sha256": recipe.sha256,
        "scientific_result": {"returned": result is not None,
            "recorded_status": (result or observed.result or {}).get("status"),
            "scope": "Controller result; independent of metadata/compression status"},
        "lifecycle": {"status": "failed" if primary is not None else "completed",
                      "owned_close_succeeded": observed.close_succeeded,
                      "ownership_scope": "adapter-owned writers only"},
        "metadata": {"status": "pending"}, "compression": {"status": "skipped"},
        "cleanup": {"status": "skipped"}, "upload": {"status": "skipped"}, "errors": []}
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
    except BaseException as error:
        operational.append("metadata")
        report["metadata"] = {"status": "failed"}
        report["errors"].append(_error("metadata", error))
        if primary is not None:
            primary.add_note("Terminal metadata also failed: " + type(error).__name__ + ": " + str(error)[:300])
    if observed.close_succeeded:
        try:
            removed = archival.remove_owned_credentials(run.directory)
            report['cleanup'] = {'status': 'completed', 'removed': removed}
        except BaseException as error:
            operational.append('cleanup')
            report['cleanup'] = {'status': 'failed'}
            report['errors'].append(_error('cleanup', error))
    if primary is None and observed.close_succeeded and not operational:
        if result.get("status", result.get("gameplay_status")) in ("completed", "completed_with_limitations"):
            try:
                records = archival.compress_terminal(run.directory, writers_closed=True)
                report["compression"] = {"status": "completed", "files": records,
                    "ownership_scope": "adapter-owned writers closed; no host-wide process claim"}
            except BaseException as error:
                operational.append("compression")
                report["compression"] = {"status": "failed"}
                report["errors"].append(_error("compression", error))
        else:
            report["compression"]["reason"] = "controller-result-not-successful"
    else:
        report["compression"]["reason"] = "lifecycle-close-or-metadata-failed"
    if report['compression']['status'] == 'completed' and not operational:
        try:
            report['upload'] = archival.upload_terminal(run.directory, reservation, repository=repository)
        except BaseException as error:
            operational.append('upload')
            report['upload'] = {'status': 'failed'}
            report['errors'].append(_error('upload', error))
    report["reporting_status"] = "failed" if operational else "completed"
    try:
        storage.atomic_json(Path(run.directory) / "terminal-report.json", report)
    except BaseException as error:
        if primary is not None:
            primary.add_note("Terminal receipt also failed: " + type(error).__name__ + ": " + str(error)[:300])
        else:
            raise TerminalReportingError([*operational, "receipt"], result) from error
    else:
        try:
            run_metadata.publish_terminal_report(recipe, reservation, run.directory, report, repository=repository)
        except BaseException as error:
            operational.append("catalog")
            report["reporting_status"] = "failed"
            report["errors"].append(_error("catalog", error))
            if primary is not None:
                primary.add_note("Terminal catalog also failed: " + type(error).__name__ + ": " + str(error)[:300])
            try:
                storage.atomic_json(Path(run.directory) / "terminal-report.json", report)
            except BaseException as receipt_error:
                operational.append("receipt")
                if primary is not None:
                    primary.add_note("Terminal catalog failure receipt also failed: " + type(receipt_error).__name__)
    if primary is not None:
        raise primary
    if operational:
        raise TerminalReportingError(operational, result)
    return result
