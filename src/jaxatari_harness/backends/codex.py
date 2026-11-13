"""The qualified Foundation Codex context and owned-process closure."""
from contextlib import ExitStack
import datetime
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from ..autonomous import LearnerOutcome
from ..broker import write_json
from . import foundation_codex_context as context, learner_runtime
from .foundation_codex_context import PROMPT
from ..installation import learner_environment


def utc(timestamp):
    return datetime.datetime.fromtimestamp(timestamp, datetime.timezone.utc).isoformat()


def _signal_group(pid, sig):
    try:
        os.killpg(pid, sig)
        return True
    except ProcessLookupError:
        return False


def stop_group(child):
    """Reap the leader and terminate its group, including after leader exit."""
    _signal_group(child.pid, signal.SIGTERM)
    try:
        child.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass
    if _signal_group(child.pid, 0):
        _signal_group(child.pid, signal.SIGKILL)
    child.wait(timeout=10)
    until = time.monotonic() + 10
    while _signal_group(child.pid, 0):
        if time.monotonic() >= until:
            raise RuntimeError("learner process group did not disappear after termination")
        time.sleep(0.01)


def _close_stdin(stream):
    try:
        stream.close()
    except BrokenPipeError:
        pass


class CodexBackend:
    def __init__(self, executable, python, forbidden_paths, *, foundation_config):
        self.executable = Path(executable).absolute()
        self.executable_target = self.executable.resolve(strict=True)
        self.executable_sha256 = learner_runtime.sha(self.executable_target)
        self.python = Path(python).absolute()
        self.forbidden_paths = tuple(Path(path).absolute() for path in forbidden_paths)
        self.foundation_config = foundation_config
        self.native_capture = None
        self._prepared = None

    def _check_executable(self):
        if (self.executable.resolve(strict=True) != self.executable_target or
                learner_runtime.sha(self.executable) != self.executable_sha256):
            raise RuntimeError("selected Codex executable changed before learner launch")

    def prepare(self, recipe, capsule, private):
        """Prove the tool sandbox and cache launch inputs before time starts."""
        contract = recipe.contract
        capsule, private = Path(capsule).resolve(), Path(private).resolve()
        self._prepared = None
        try:
            self._check_executable()
            prepared = context.prepare(contract, self.foundation_config, private)
            write_json(private / "learner-context.json", prepared["metadata"])
            home = Path(prepared["metadata"]["codex_home"])
            forbidden_paths = self.forbidden_paths + (home / "model-catalog.json",)
            if prepared["metadata"]["auth_file_copied"]:
                forbidden_paths += (home / "auth.json",)
            public_python = learner_runtime.prepare(capsule, self.python, self.executable, forbidden_paths)
            write_json(private / "learner-python-preflight.json", public_python)
            command, environment = context.launch(self.foundation_config, capsule, private, public_python, prepared)
            self._prepared = (recipe.sha256, capsule, private, public_python, command,
                              learner_environment(environment), prepared)
        except BaseException as exc:
            write_json(private / "learner-status.json", {"state": "preflight_failed",
                "error_type": type(exc).__name__, "error": str(exc), "learner_started": False})
            raise

    def run(self, recipe, capsule, private, broker):
        """Consume one preparation and enforce its selected owned closure."""
        capsule, private = Path(capsule).resolve(), Path(private).resolve()
        prepared, self._prepared = self._prepared, None
        if prepared is None or prepared[:3] != (recipe.sha256, capsule, private):
            raise RuntimeError("matching CodexBackend.prepare is required before learning")
        _, _, _, public_python, command, environment, learner_context = prepared
        contract = recipe.contract
        status_path = private / "learner-status.json"
        child = None
        capture = None
        cleanup_errors = []
        self.native_capture = None

        def check_capture():
            if capture is not None:
                try:
                    capture.check()
                except BaseException as error:
                    from ..foundation_telemetry import TelemetryFailure
                    broker.poison_telemetry(error)
                    raise TelemetryFailure(error) from error

        try:
            from ..foundation_telemetry import NativeCapture
            deadline = broker.deadline
            start = deadline - contract["learning_seconds"]
            if time.time() >= deadline:
                raise TimeoutError("learning deadline reached before learner launch")
            write_json(private / "capsule-inputs.json", {
                str(path.relative_to(capsule)): learner_runtime.sha(path)
                for path in capsule.rglob("*") if path.is_file() and ".git" not in path.parts})
            launch_record = {
                "command": command, "prompt": PROMPT, "model": contract["model"],
                "reasoning_effort": contract["reasoning_effort"], "started_at": utc(start),
                "cli_sha256": self.executable_sha256,
                "cli_selected_path": str(self.executable),
                "cli_executable_path": str(self.executable_target), "learner_python": public_python}
            launch_record["learner_context"] = learner_context["metadata"]
            write_json(private / "learner-launch.json", launch_record)
            with ExitStack() as streams:
                try:
                    capture = self.native_capture = NativeCapture(private, broker.telemetry_contract)
                    broker._external_telemetry_check = capture.check
                    output_options = capture.popen_options()
                    self._check_executable()
                    context.validate(learner_context)
                    child = subprocess.Popen(command, stdin=subprocess.PIPE, **output_options,
                        cwd=capsule, env=environment, start_new_session=True)
                    if capture is not None:
                        capture.attach(child)
                    streams.callback(_close_stdin, child.stdin)
                    child.stdin.write(PROMPT.encode())
                    child.stdin.close()
                    status = {"state": "learning", "learner_pid": child.pid,
                              "started_at": utc(start), "learning_deadline": utc(deadline)}
                    write_json(status_path, status)
                    last_update = 0
                    while child.poll() is None and time.time() < deadline:
                        check_capture()
                        worked = broker.poll_once()
                        check_capture()
                        if getattr(broker, 'finish_request', None) is not None:
                            break
                        if time.time() - last_update > 5:
                            status.update(budget=broker.status(), updated_at=utc(time.time()))
                            write_json(status_path, status)
                            last_update = time.time()
                        if not worked:
                            time.sleep(0.005)
                    deadline_reached = child.poll() is None and time.time() >= deadline
                finally:
                    primary = sys.exc_info()[1]
                    failures = []
                    if child is not None:
                        try:
                            receipt = context.stop_owned(child)
                            write_json(private / "learner-termination.json", receipt)
                            context.require_verified_termination(receipt)
                        except BaseException as error:
                            failures.append(error)
                            # A source exception may precede any receipt. Keep
                            # this explicit failure separate from a source
                            # receipt; never invent successful tree evidence.
                            if not (private / "learner-termination.json").exists():
                                try:
                                    write_json(private / "learner-termination.json", {
                                        "status": "termination-failed-before-receipt",
                                        "live_owned_tree_verified": False,
                                        "error_type": type(error).__name__, "error": str(error)})
                                except BaseException as persistence_error:
                                    failures.append(persistence_error)
                    if capture is not None:
                        try:
                            capture.close()
                            check_capture()
                        except BaseException as error:
                            from ..foundation_telemetry import TelemetryFailure
                            if isinstance(error, TelemetryFailure) or isinstance(primary, TelemetryFailure):
                                failures.append(error)
                            else:
                                try:
                                    broker.poison_telemetry(error)
                                except BaseException as poison:
                                    failures.append(poison)
                                else:
                                    failures.append(TelemetryFailure(error))
                        try:
                            write_json(private / "native-capture.json", capture.snapshot())
                        except BaseException as error:
                            failures.append(error)
                    if failures:
                        cleanup_errors.extend(type(error).__name__ + ": " + str(
                            getattr(error, "original_error", error)) for error in failures)
                        original = primary or failures[0]
                        for error in failures if primary else failures[1:]:
                            original.add_note("Foundation cleanup: " + type(error).__name__ + ": " + str(error))
                        if primary is None:
                            raise original
            if learner_runtime.python_identity(self.python) != public_python["identity"]:
                raise RuntimeError("selected learner Python changed during learning")
            write_json(status_path, {"state": "finished", "learner_exit_code": child.returncode,
                "deadline_reached": deadline_reached, "finished_at": utc(time.time()),
                "budget": broker.status(), "cleanup_scope": context.TERMINATION_CONTRACT,
                **({"native_capture": capture.snapshot()} if capture is not None else {})})
            return LearnerOutcome(child.returncode, deadline_reached)
        except BaseException as exc:
            failure_record = {"state": "failed", "error_type": type(exc).__name__,
                "error": str(exc), "learner_started": child is not None,
                "learner_exit_code": None if child is None else child.returncode,
                "finished_at": utc(time.time()),
                **({"cleanup_errors": cleanup_errors} if cleanup_errors else {}),
                **({"native_capture": capture.snapshot()} if capture is not None else {})}
            try:
                write_json(status_path, failure_record)
            except BaseException as persistence_error:
                exc.add_note("Foundation failure status persistence: " + type(persistence_error).__name__)
            raise
