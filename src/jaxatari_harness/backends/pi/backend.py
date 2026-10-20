"""Pi SDK lifecycle adapter; gameplay and scientific completion stay Broker-owned."""
from contextlib import ExitStack
import datetime
import json
import os
from pathlib import Path
import subprocess
import time

from ...autonomous import LearnerOutcome
from ...broker import write_json
from .. import learner_runtime
from . import contracts, event_contract, process_tree, runtime


def utc(timestamp):
    return datetime.datetime.fromtimestamp(timestamp, datetime.timezone.utc).isoformat()


def _selected(path, name):
    value = Path(path)
    if not value.is_absolute():
        raise ValueError("explicit absolute Pi " + name + " required")
    return value


class PiBackend:
    def __init__(self, executable, python, forbidden_paths, *, sandbox_executable, sdk_root,
                 pi_auth_source=None, pre_reservation_identity=None):
        self.executable = _selected(executable, "Node executable")
        self.python = _selected(python, "learner Python")
        self.sandbox_executable = _selected(sandbox_executable, "sandbox executable")
        self.sdk_root = _selected(sdk_root, "SDK root").resolve(strict=True)
        self.forbidden_paths = tuple(Path(path).resolve(strict=True) for path in forbidden_paths)
        if not self.forbidden_paths:
            raise ValueError("explicit protected source paths required for Pi sandbox proof")
        self.pi_auth_source = (None if pi_auth_source is None else
                               _selected(pi_auth_source, "credential source").resolve(strict=True))
        if self.pi_auth_source is not None and not self.pi_auth_source.is_file():
            raise ValueError("explicit Pi credential source must be a file")
        self._executables = tuple((path, path.resolve(strict=True), runtime.sha(path))
                                  for path in (self.executable, self.sandbox_executable))
        self._prepared = None
        self.pre_reservation_identity = pre_reservation_identity

    def _check_executables(self):
        for path, target, digest in self._executables:
            if path.resolve(strict=True) != target or runtime.sha(path) != digest:
                raise RuntimeError("selected Pi executable changed before learner launch")

    def prepare(self, recipe, capsule, private):
        self._prepared = None
        value = recipe.as_dict(); profile = value["profile"]
        capsule, private = Path(capsule).resolve(), Path(private).resolve()
        if profile["controller"] != "autonomous" or profile["backend"] != "pi":
            raise ValueError("PiBackend requires an autonomous Pi recipe")
        try:
            if self.pre_reservation_identity is not None:
                from copy import deepcopy
                profile = deepcopy(profile)
                previous = profile['backend_options'].get('pi_pre_reservation_identity')
                if previous is not None and previous != self.pre_reservation_identity:
                    raise ValueError('conflicting Pi reserved runtime identity')
                profile['backend_options']['pi_pre_reservation_identity'] = deepcopy(self.pre_reservation_identity)
            selected = contracts.options(profile)
            if self.pi_auth_source is not None and self.pi_auth_source.is_relative_to(capsule):
                raise ValueError("Pi credential source must remain outside the public capsule")
            config = {"status": "reserved-ready", "learner_backend": "pi",
                "run_id": private.parent.name, "source_commit": profile["source_commit"],
                "capsule_dir": str(capsule), "private_dir": str(private),
                "pi_node_executable": str(self.executable), "pi_sdk_root": str(self.sdk_root),
                "codex_executable": str(self.sandbox_executable), "provider": selected["provider"],
                "model": value["model"], "reasoning_effort": value["reasoning_effort"],
                "pi_auth_source": None if self.pi_auth_source is None else str(self.pi_auth_source),
                "pi_models_path": None,
                "pi_source_closure": runtime.source_closure(),
                "pi_broker_contract": selected["broker_contract"],
                **{key: selected.get(key) for key in ("pi_adapter_revision", "pi_event_revision",
                    "pi_event_contract", "pi_event_contract_sha256", "pi_pre_reservation_identity")}}
            self._check_executables()
            identity = runtime.verify_selection(config)
            event_capacity = event_contract.preflight(config)
            config_file = private / "pi-run-config.json"
            write_json(config_file, config)
            protected = (*self.forbidden_paths, config_file)
            if self.pi_auth_source is not None:
                protected += (self.pi_auth_source,)
            public_python = learner_runtime.prepare(capsule, self.python, self.sandbox_executable,
                                                   protected)
            self._check_executables(); runtime.verify(config)
            write_json(private / "learner-python-preflight.json", public_python)
            write_json(private / "pi-runtime-preflight.json", {"identity": identity,
                "event_capacity": event_capacity, "scope": "metadata-only-no-provider-or-model-request"})
            self._prepared = (recipe.sha256, capsule, private, config, public_python)
        except BaseException as exc:
            write_json(private / "learner-status.json", {"state": "preflight_failed",
                "error_type": type(exc).__name__, "error": str(exc), "learner_started": False})
            raise

    def _stop(self, child, private):
        receipt = process_tree.stop(child, force=True)
        write_json(private / "learner-termination.json", receipt)
        process_tree.require_verified(receipt)
        return receipt

    def run(self, recipe, capsule, private, broker):
        capsule, private = Path(capsule).resolve(), Path(private).resolve()
        prepared, self._prepared = self._prepared, None
        if prepared is None or prepared[:3] != (recipe.sha256, capsule, private):
            raise RuntimeError("matching PiBackend.prepare is required before learning")
        _, _, _, config, public_python = prepared
        child = None; termination = None
        status_path = private / "learner-status.json"
        try:
            contracts.validate_broker(config["pi_broker_contract"], broker)
            self._check_executables(); runtime.verify_selection(config)
            if json.loads((private / "pi-run-config.json").read_text()) != config:
                raise ValueError("prepared Pi run config changed")
            deadline = broker.deadline
            start = deadline - recipe.as_dict()["profile"]["learning_seconds"]
            if time.time() >= deadline:
                raise TimeoutError("learning deadline reached before Pi learner launch")
            for name in ("RUN.md", "TOOLS.md"):
                path = capsule / name
                path.write_text(path.read_text().replace("{{LEARNING_START_UTC}}", utc(start))
                                .replace("{{LEARNING_DEADLINE_UTC}}", utc(deadline)))
            write_json(private / "capsule-inputs.json", {str(path.relative_to(capsule)): runtime.sha(path)
                for path in capsule.rglob("*") if path.is_file() and ".git" not in path.parts})
            command = [str(self.executable), str(runtime.DIRECTORY / "runner.mjs"),
                       "--config", str(private / "pi-run-config.json")]
            environment = {key: os.environ[key] for key in ("PATH", "TMPDIR", "LANG", "LC_ALL")
                           if key in os.environ}
            environment.update(HOME=str(private / "pi-home"), PI_CODING_AGENT_DIR=str(private / "pi-home"))
            environment.update(public_python["environment"])
            write_json(private / "learner-launch.json", {"command": command, "backend": "pi",
                "started_at": utc(start), "model": config["model"], "provider": config["provider"],
                "reasoning_effort": config["reasoning_effort"], "pi_source_closure": config["pi_source_closure"],
                "pi_runtime_identity": config["pi_pre_reservation_identity"],
                "broker_contract": config["pi_broker_contract"]})
            with ExitStack() as streams:
                log = streams.enter_context((private / "learner-events.jsonl").open("w"))
                stderr = streams.enter_context((private / "learner-stderr.log").open("w"))
                original = None
                try:
                    child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=stderr,
                        cwd=capsule, env=environment, start_new_session=True, text=True)
                    status = {"state": "learning", "learner_pid": child.pid,
                              "started_at": utc(start), "learning_deadline": deadline, "budget": broker.status()}
                    write_json(status_path, status); last_update = 0
                    while child.poll() is None and time.time() < deadline:
                        worked = broker.poll_once()
                        if time.time() - last_update > 5:
                            status.update(budget=broker.status(), updated_at=utc(time.time()))
                            write_json(status_path, status); last_update = time.time()
                        if not worked: time.sleep(.005)
                    deadline_reached = child.poll() is None
                except BaseException as exc:
                    original = exc
                    raise
                finally:
                    if child is not None:
                        try:
                            termination = self._stop(child, private)
                        except BaseException as cleanup:
                            if original is None: raise
                            original.add_note("Pi owned-tree cleanup: " + type(cleanup).__name__ + ": " + str(cleanup))
            self._check_executables(); runtime.verify_selection(config)
            if learner_runtime.python_identity(self.python) != public_python["identity"]:
                raise RuntimeError("selected Pi learner Python changed during learning")
            manifest = private / "pi-adapter-manifest.json"
            receipt = private / "pi-session-receipt.json"
            write_json(status_path, {"state": "finished", "learner_exit_code": child.returncode,
                "deadline_reached": deadline_reached, "finished_at": utc(time.time()), "budget": broker.status(),
                "pi_adapter_manifest_sha256": runtime.sha(manifest) if manifest.is_file() else None,
                "pi_session_receipt_sha256": runtime.sha(receipt) if receipt.is_file() else None,
                "session_receipt_status": "present" if receipt.is_file() else "missing-interrupted-or-failed",
                "learner_process_termination": termination, "cleanup_scope": "source-owned-live-tree-only"})
            return LearnerOutcome(child.returncode, deadline_reached)
        except BaseException as exc:
            write_json(status_path, {"state": "failed", "error_type": type(exc).__name__, "error": str(exc),
                "learner_started": child is not None, "learner_exit_code": None if child is None else child.returncode,
                "finished_at": utc(time.time()), "cleanup_errors": list(getattr(exc, "__notes__", []))})
            raise
