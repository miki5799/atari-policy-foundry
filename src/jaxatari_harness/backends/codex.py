"""Shared Codex backend with explicitly selected context and closure contracts.

The ordinary adapter retains owned-process-group cleanup. The qualified
Foundation variant binds bounded native capture and the source-owned known-tree
termination receipt; only verified source termination authorizes its outcome.
"""
from contextlib import ExitStack
import copy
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
from . import codex_context, learner_runtime
from ..installation import learner_environment


PROMPT = "Read AGENTS.md, RUN.md, GAME.md and TOOLS.md in this capsule and carry out RUN.md."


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
    def __init__(self, executable, python, forbidden_paths, *, foundation_config=None,
                 instrumentation=None, learner_auth_home=None):
        # No moving application path is assumed. Pin the explicit selection
        # before preflight and recheck it immediately before learner execution.
        self.executable = Path(executable).absolute()
        self.executable_target = self.executable.resolve(strict=True)
        self.executable_sha256 = learner_runtime.sha(self.executable_target)
        self.python = Path(python).absolute()
        self.forbidden_paths = tuple(Path(path).absolute() for path in forbidden_paths)
        self.foundation_config = copy.deepcopy(foundation_config)
        self.instrumentation = instrumentation
        self.learner_auth_home = learner_auth_home
        self._foundation_prepared = None
        self.native_capture = None
        self._prepared = None

    def _check_executable(self):
        if (self.executable.resolve(strict=True) != self.executable_target or
                learner_runtime.sha(self.executable) != self.executable_sha256):
            raise RuntimeError("selected Codex executable changed before learner launch")

    def prepare(self, recipe, capsule, private):
        """Prove the tool sandbox and cache launch inputs before time starts."""
        resolved = recipe.as_dict()
        profile = resolved["profile"]
        if profile["controller"] != "autonomous" or profile["backend"] != "codex":
            raise ValueError("CodexBackend requires an autonomous Codex recipe")
        capsule, private = Path(capsule).resolve(), Path(private).resolve()
        self._prepared = None
        self._foundation_prepared = None
        try:
            self._check_executable()
            context = None
            forbidden_paths = self.forbidden_paths
            context_config = {"codex_executable": str(self.executable), "model": resolved["model"],
                "reasoning_effort": resolved["reasoning_effort"]}
            foundation = codex_context._foundation_variant(profile)
            if foundation:
                from .foundation_instrumentation import FoundationInstrumentation
                if not isinstance(self.foundation_config, dict):
                    raise ValueError("Foundation requires its reserved full runtime configuration")
                context_config = copy.deepcopy(self.foundation_config)
                expected = {"codex_executable": str(self.executable), "model": resolved["model"],
                            "reasoning_effort": resolved["reasoning_effort"]}
                if any(context_config.get(key) != value for key, value in expected.items()):
                    raise ValueError("Foundation backend differs from its reserved learner selection")
                if not context_config.get("learner_runtime_identity"):
                    raise ValueError("Foundation requires pre-reservation learner runtime inspection")
                if self.instrumentation is None:
                    self.instrumentation = FoundationInstrumentation(profile,
                        core_source_identity=context_config.get("core_source_identity"))
                if not isinstance(self.instrumentation, FoundationInstrumentation):
                    raise ValueError("Foundation requires the trusted common-core instrumentation adapter")
            elif self.foundation_config is not None or self.instrumentation is not None:
                raise ValueError("Foundation runtime options require the explicit Foundation profile")
            if profile.get("learner_context") is not None:
                if not foundation:
                    context_config["learner_auth_home"] = str(Path(
                        self.learner_auth_home or os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).resolve())
                if foundation:
                    context = codex_context.prepare(profile, context_config, private,
                                                    instrumentation=self.instrumentation)
                else:
                    context = codex_context.prepare(profile, context_config, private)
                write_json(private / "learner-context.json", context["metadata"])
                home = Path(context["metadata"]["codex_home"])
                forbidden_paths += (home / "model-catalog.json",)
                if context["metadata"]["auth_file_copied"]:
                    forbidden_paths += (home / "auth.json",)
            public_python = learner_runtime.prepare(
                capsule, self.python, self.executable, forbidden_paths)
            self._check_executable()
            write_json(private / "learner-python-preflight.json", public_python)
            if context is not None:
                codex_context.validate(context)
                if foundation:
                    command, environment = codex_context.launch(context_config, capsule, private,
                        public_python, context, instrumentation=self.instrumentation)
                else:
                    command, environment = codex_context.launch(
                        context_config, capsule, private, public_python, context)
            else:
                command = [str(self.executable), "exec",
                "--ignore-user-config", "--ignore-rules", "--ephemeral", "--skip-git-repo-check",
                "-C", str(capsule), "-c", 'approval_policy="never"',
                "-c", 'web_search="disabled"', "-c", 'project_doc_max_bytes=0',
                *public_python["cli_options"],
                "-c", "model=" + json.dumps(resolved["model"]),
                "-c", "model_reasoning_effort=" + json.dumps(resolved["reasoning_effort"]),
                "--json", "--output-last-message", str(private / "learner-final.txt"), "-"]
                # Do not inherit the coordinator's app-tool pipe or thread identity.
                environment = {key: value for key, value in os.environ.items()
                               if not key.startswith("CODEX_") or key == "CODEX_HOME"}
                environment.update(public_python["environment"])
            environment = learner_environment(environment)
            self._prepared = (recipe.sha256, capsule, private, public_python, command, environment, context)
            if foundation:
                self._foundation_prepared = context_config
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
        _, _, _, public_python, command, environment, context = prepared
        resolved = recipe.as_dict()
        profile = resolved["profile"]
        foundation = codex_context._foundation_variant(profile)
        foundation_config, self._foundation_prepared = self._foundation_prepared, None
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
            if foundation:
                from . import foundation_codex_context
                from ..foundation_telemetry import BoundedEventWriter, NativeCapture
                if foundation_config is None:
                    raise RuntimeError("Foundation preparation lost its reserved runtime configuration")
                if (not callable(getattr(broker, "poison_telemetry", None))
                        or not isinstance(getattr(broker, "telemetry", None), BoundedEventWriter)
                        or broker.telemetry.resource.selected != foundation_config["telemetry_contract"]):
                    raise ValueError("Foundation requires its attached bounded broker telemetry and poison gates")
                self.instrumentation.preflight(foundation_config, private, opening_stream=False)
            deadline = broker.deadline
            start = deadline - profile["learning_seconds"]
            if time.time() >= deadline:
                raise TimeoutError("learning deadline reached before learner launch")
            for name in ("RUN.md", "TOOLS.md"):
                path = capsule / name
                path.write_text(path.read_text().replace("{{LEARNING_START_UTC}}", utc(start))
                                .replace("{{LEARNING_DEADLINE_UTC}}", utc(deadline)))
            write_json(private / "capsule-inputs.json", {
                str(path.relative_to(capsule)): learner_runtime.sha(path)
                for path in capsule.rglob("*") if path.is_file() and ".git" not in path.parts})
            launch_record = {
                "command": command, "prompt": PROMPT, "model": resolved["model"],
                "reasoning_effort": resolved["reasoning_effort"], "started_at": utc(start),
                "cli_sha256": self.executable_sha256,
                "cli_selected_path": str(self.executable),
                "cli_executable_path": str(self.executable_target), "learner_python": public_python}
            if context is not None:
                launch_record["learner_context"] = context["metadata"]
            if foundation:
                launch_record["core_source_identity"] = foundation_config["core_source_identity"]
            write_json(private / "learner-launch.json", launch_record)
            with ExitStack() as streams:
                try:
                    if foundation:
                        capture = self.native_capture = NativeCapture(private, foundation_config["telemetry_contract"])
                        broker._external_telemetry_check = capture.check
                        output_options = capture.popen_options()
                    else:
                        log = streams.enter_context((private / "learner-events.jsonl").open("w"))
                        stderr = streams.enter_context((private / "learner-stderr.log").open("w"))
                        output_options = {"stdout": log, "stderr": stderr, "text": True}
                    self._check_executable()
                    if context is not None:
                        codex_context.validate(context)
                    if foundation:
                        self.instrumentation.preflight(foundation_config, private, opening_stream=False)
                    child = subprocess.Popen(command, stdin=subprocess.PIPE, **output_options,
                        cwd=capsule, env=environment, start_new_session=True)
                    if capture is not None:
                        capture.attach(child)
                    streams.callback(_close_stdin, child.stdin)
                    child.stdin.write(PROMPT.encode() if foundation else PROMPT)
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
                    if foundation:
                        primary = sys.exc_info()[1]
                        failures = []
                        if child is not None:
                            try:
                                receipt = foundation_codex_context.stop_owned(profile, child)
                                write_json(private / "learner-termination.json", receipt)
                                foundation_codex_context.require_verified_termination(profile, receipt)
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
                    elif child is not None:
                        stop_group(child)
            if learner_runtime.python_identity(self.python) != public_python["identity"]:
                raise RuntimeError("selected learner Python changed during learning")
            write_json(status_path, {"state": "finished", "learner_exit_code": child.returncode,
                "deadline_reached": deadline_reached, "finished_at": utc(time.time()),
                "budget": broker.status(), "cleanup_scope": (
                    profile["termination_contract"] if foundation else "owned-process-group"),
                **({"native_capture": capture.snapshot()} if capture is not None else {})})
            return LearnerOutcome(child.returncode, deadline_reached)
        except BaseException as exc:
            failure_record = {"state": "failed", "error_type": type(exc).__name__,
                "error": str(exc), "learner_started": child is not None,
                "learner_exit_code": None if child is None else child.returncode,
                "finished_at": utc(time.time()),
                **({"cleanup_errors": cleanup_errors} if cleanup_errors else {}),
                **({"native_capture": capture.snapshot()} if capture is not None else {})}
            if foundation:
                try:
                    write_json(status_path, failure_record)
                except BaseException as persistence_error:
                    exc.add_note("Foundation failure status persistence: " + type(persistence_error).__name__)
            else:
                write_json(status_path, failure_record)
            raise
