"""One fresh tool-free Codex turn per consumed current-search opportunity.

Source generation prompt/admission/capture kernels: 393103abec904160477d7af1774167aa7024caa6.
The common core supplies bounded capture, owned stop and command composition.
No registry, scheduler, policy repair, retry, or evaluator access lives here.
"""
import ast
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import time

from ..backends import codex_context
from ..backends import process_tree
from ..foundation_telemetry import NativeCapture
from .search_generation_artifacts import _json, accept_artifacts, observe_started
from .search_rules import _records, candidate_sha, new_slots
from .search_evaluator import _write

ROOT = Path(__file__).resolve().parents[3]
LIMITS = {"stdout_bytes": 32*1024**2, "stderr_bytes": 2*1024**2,
          "response_bytes": 1024**2, "source_bytes": 200_000}
EXTRA_DISABLED = ("shell_tool", "view_image", "code_mode_host", "sleep_tool",
                  "skill_search", "tool_suggest", "workspace_dependencies",
                  "shell_snapshot", "enable_request_compression")
SCHEMA = {"type":"object", "properties":{"source":{"type":"string"}},
          "required":["source"], "additionalProperties":False}

INPUT_BYTES = 2 * 1024**2


WRAPPER = ("Generate one policy source from the frozen task brief and the permitted feedback below.\n"
           "Do not use tools, read files, inspect the environment, or delegate.\n"
           "Return one final JSON object with exactly the string field source.\n"
           "Do not use Markdown fences. Finish this one turn naturally.\n")


def _sha(value):
    if type(value) is not str or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError("lowercase SHA256 required")
    return value


def _feedback(value):
    """Accept only the public export schema, then reconstruct a fresh object."""
    if type(value) is not dict or type(value.get("schema_version")) is not int or value["schema_version"] != 1:
        raise ValueError("feedback schema_version 1 required")
    arm, slot = value.get("arm"), value.get("next_slot")
    if arm not in ("S", "R") or type(slot) is not int or slot < 1:
        raise ValueError("exported arm/next_slot required")
    keys = {"schema_version", "arm", "next_slot"} | ({"prior_attempts"} if arm != "S" else set())
    if set(value) != keys:
        raise ValueError("only export_feedback fields allowed")
    result = {"schema_version": 1, "arm": arm, "next_slot": slot}
    if arm == "S":
        return result
    prior = value["prior_attempts"]
    if type(prior) is not list or len(prior) != slot - 1:
        raise ValueError("all prior exported slots, including failures, required")
    public, core_records = [], []
    for index, row in enumerate(prior, 1):
        core_keys = {"slot", "attempt_status", "policy_status", "code", "candidate_sha"}
        if type(row) is not dict or set(row) != core_keys | ({"a_feedback"} if arm == "R" else set()):
            raise ValueError("only prior public code/status fields allowed")
        if row["slot"] != index or type(row["slot"]) is not int:
            raise ValueError("prior slot order must be exact")
        item = {key: row[key] for key in core_keys}
        core_records.append(item.copy())
        if arm == "R":
            feedback = row["a_feedback"]
            if type(feedback) is not dict:
                raise ValueError("public A feedback object required")
            status = feedback.get("status")
            if status not in ("complete", "not_evaluated", "incomplete", "technical_error", "policy_unavailable"):
                raise ValueError("unknown public A feedback status")
            if set(feedback) != ({"status", "mean_return"} if status == "complete" else {"status"}):
                raise ValueError("only scalar A mean/status allowed")
            available = row["attempt_status"] == "completed" and row["policy_status"] == "valid"
            if (status == "policy_unavailable") == available:
                raise ValueError("A feedback status inconsistent with public policy status")
            item["a_feedback"] = {"status": status}
            if status == "complete":
                mean = feedback["mean_return"]
                if type(mean) not in (int, float) or not math.isfinite(mean):
                    raise ValueError("finite scalar A mean required")
                item["a_feedback"]["mean_return"] = mean
        public.append(item)
    _records(slot, core_records + [new_slots(slot)[-1]])
    result["prior_attempts"] = public
    return result


def syntax_status(source, digest):
    """Pure syntax admission without imports, execution, interface, or gameplay."""
    if source is None:
        if digest is not None:
            raise ValueError("absent source needs absent hash")
        return {"status": "no_source", "candidate_sha": None, "policy_status": "not_submitted"}
    if candidate_sha(source) != digest:
        raise ValueError("syntax input not bound to exact candidate hash")
    try:
        ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as error:
        return {"status": "syntax_error", "candidate_sha": digest,
                "policy_status": "syntax_error", "error_type": type(error).__name__}
    return {"status": "syntax_valid", "candidate_sha": digest, "policy_status": "not_checked"}


class UnexpectedToolOperation(RuntimeError):
    pass


class DiagnosisCapture(NativeCapture):
    """Observe emitted tool items after the fact; cannot prevent tool execution."""
    def __init__(self, private, selected):
        super().__init__(private, selected)
        self.offset, self.pending, self.tool_event = 0, b"", None

    def check(self):
        super().check()
        with self.paths[0].open("rb") as stream:
            stream.seek(self.offset)
            raw = stream.read(self.selected["native_stdout_bytes"] + 1)
        self.offset += len(raw)
        lines = (self.pending + raw).split(b"\n")
        self.pending = lines.pop()
        if self.threads and all(not thread.is_alive() for thread in self.threads):
            lines.append(self.pending)  # Final event need not end with a newline.
            self.pending = b""
        for line in lines:
            try:
                event = _json(line)
            except (ValueError, UnicodeError):
                continue  # Strict full-capture admission remains the adapter's job.
            if type(event) is not dict:
                continue
            kind = event.get("type", "")
            item = event.get("item")
            if (kind in ("item.started", "item.updated", "item.completed")
                    and type(item) is dict and item.get("type") not in ("reasoning", "agent_message", "error")):
                self.tool_event = {"event_type": kind, "item_type": item.get("type")}
            elif type(kind) is str and kind.startswith(("tool.", "tool_call.")):
                self.tool_event = {"event_type": kind}
        if self.tool_event is not None:
            raise UnexpectedToolOperation("unexpected emitted operation; not a preventive boundary")


def build_prompt(brief, feedback):
    if not isinstance(brief, str) or not brief.strip():
        raise ValueError("explicit nonempty sanitized task brief required")
    exported = _feedback(feedback)
    payload = {"base_brief": brief, "prior_attempts": exported.get("prior_attempts", [])}
    prompt = WRAPPER + json.dumps(payload, ensure_ascii=False, sort_keys=True,
                                  separators=(",", ":"), allow_nan=False) + "\n"
    if len(prompt.encode("utf-8")) > INPUT_BYTES:
        raise ValueError("full generation prompt exceeds the 2 MiB source contract")
    return prompt


def _asset(contract, name):
    from ..resources import asset
    from ..backends.foundation_codex_context import CATALOG_SHA256, QUALIFICATION_SHA256
    name, digest = {"model_catalog": ("trusted/learner-model-catalog.json", CATALOG_SHA256),
                    "qualification": ("trusted/learner-context-qualification.json", QUALIFICATION_SHA256)}[name]
    path = asset(contract, name)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("selected generation asset changed: " + name)
    return path


def inspect_selection(contract, *, executable, auth_file, model, reasoning_effort):
    """Read-only source qualification; credentials are paths, never inspected."""
    executable = Path(executable).resolve(strict=True)
    auth_file = Path(auth_file).absolute()
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise ValueError("explicit executable Codex selection required")
    if model != "gpt-6.1-sol" or reasoning_effort != "xhigh":
        raise ValueError("current paper search freezes gpt-6.1-sol/xhigh")
    catalog, qualification = _asset(contract, "model_catalog"), _asset(contract, "qualification")
    accepted = _json(qualification.read_bytes())
    digest = hashlib.sha256(executable.read_bytes()).hexdigest()
    if (digest != accepted["cli_sha256"] or hashlib.sha256(catalog.read_bytes()).hexdigest()
            != accepted["model_catalog_sha256"] or model not in accepted["models"]):
        raise ValueError("current generation CLI/catalog differs from source qualification")
    selected = [row for row in _json(catalog.read_bytes())["models"] if row["slug"] == model]
    if len(selected) != 1 or selected[0].get("multi_agent_version") is not None:
        raise ValueError("qualified single-agent catalog selection required")
    return {"executable": str(executable), "auth_file": str(auth_file), "model": model,
            "reasoning_effort": reasoning_effort, "identity": {
                "cli_path": str(executable), "cli_sha256": digest,
                "cli_version_from_qualification": accepted["cli_version"],
                "catalog_path": str(catalog), "catalog_sha256": accepted["model_catalog_sha256"],
                "qualification_sha256": hashlib.sha256(qualification.read_bytes()).hexdigest(),
                "protocol": "fresh-toolfree-codex-v1"}}


class FreshCodexGenerator:
    """Explicit source-qualified learner dependency, fresh HOME and one start."""
    def __init__(self, contract, config):
        self.contract, self.config = copy.deepcopy(contract), copy.deepcopy(config)
        self.active = self.capture = None
        self.active_directory = None
        self.closed = False

    def validate(self):
        selected = inspect_selection(self.contract, **{key: self.config[key] for key in
            ("executable", "auth_file", "model", "reasoning_effort")})
        if selected != self.config:
            raise ValueError("generation runtime changed after reservation")

    def generate(self, *, prompt, consumed_slot, directory, deadline_monotonic):
        self.validate()
        if self.closed or self.active is not None:
            raise RuntimeError("fresh exclusive generation owner required")
        directory = Path(directory)
        if (not directory.is_absolute() or directory.resolve() != directory or directory.exists()
                or not isinstance(prompt, str) or len(prompt.encode()) > INPUT_BYTES
                or time.monotonic() >= deadline_monotonic):
            raise ValueError("fresh bounded generation directory/prompt/deadline required")
        directory.mkdir(mode=0o700)
        self.active_directory = directory
        capsule, private, home, temporary = (directory / name for name in ("capsule", "private", "codex-home", "tmp"))
        for path in (capsule, private, home, temporary): path.mkdir(mode=0o700)
        response, schema = private / "learner-final.txt", directory / "schema.json"
        schema.write_text(json.dumps(SCHEMA))
        (directory / "prompt.txt").write_bytes(prompt.encode())
        (home / "model-catalog.json").write_bytes(Path(self.config["identity"]["catalog_path"]).read_bytes())
        disabled = (*codex_context.DISABLED_FEATURES, *EXTRA_DISABLED)
        options = [word for feature in disabled for word in ("--disable", feature)]
        options += ["--enable", "skip_host_skill_discovery", "-s", "read-only", "--output-schema", str(schema)]
        for key, value in {"skills.include_instructions": False,
                "tools.experimental_request_user_input.enabled": False,
                "cli_auth_credentials_store": "file", "allow_login_shell": False,
                "check_for_update_on_startup": False, "model_provider": "openai",
                "model_catalog_json": str(home / "model-catalog.json")}.items():
            options += ["-c", key + "=" + json.dumps(value)]
        environment = {"PATH":"/usr/bin:/bin:/usr/sbin:/sbin", "HOME":str(home),
                       "CODEX_HOME":str(home), "TMPDIR":str(temporary), "TERM":"dumb"}
        command, environment = codex_context.launch({"codex_executable":self.config["executable"],
            "model":self.config["model"], "reasoning_effort":self.config["reasoning_effort"]},
            capsule, private, {"cli_options":[], "environment":{}},
            {"cli_options":options, "environment":environment, "metadata":{}})
        command.insert(1, "--no-daemon")
        receipt = {"consumed_slot": copy.deepcopy(consumed_slot), "native_start_attempted":False,
                   "stop_receipts":[], "suspended":False, "slot_record": {
                       "slot":consumed_slot["slot"], "attempt_status":"aborted",
                       "policy_status":"not_submitted", "code":None, "candidate_sha":None}}
        capture, process = None, None
        def stop_owned(child):
            stopped = process_tree.stop(child)
            receipt["stop_receipts"].append(stopped)
            _write(directory / "receipt.json", receipt)
            process_tree.require_verified(stopped)
        try:
            descriptor = os.open(self.config["auth_file"], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(descriptor, "rb") as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    raise ValueError("explicit regular credential file required")
                auth = stream.read(1024**2+1)
            if not auth or len(auth) > 1024**2:
                raise ValueError("explicit generation credential unavailable or oversized")
            descriptor = os.open(home / "auth.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "wb") as stream: stream.write(auth)
            del auth
            capsule.chmod(0o500)
            capture = self.capture = DiagnosisCapture(private, {"native_stdout_bytes": LIMITS["stdout_bytes"],
                                                               "native_stderr_bytes": LIMITS["stderr_bytes"]})
            receipt.update(native_start_attempted=True, command=command,
                           runtime_identity=copy.deepcopy(self.config["identity"]))
            _write(directory / "receipt.json", receipt)
            with (directory / "prompt.txt").open("rb") as stdin:
                process = self.active = subprocess.Popen(command, stdin=stdin, **capture.popen_options(),
                    cwd=capsule, env=environment, start_new_session=True)
                observed = observe_started(process, capture, deadline_monotonic=deadline_monotonic,
                    cleanup_seconds=5, stop_owned=stop_owned)
            accepted = accept_artifacts(private, response, observed, limits=LIMITS, provenance="native_cli_artifact")
            syntax = syntax_status(accepted["code"], accepted["candidate_sha"])
            receipt.update(observation=observed, generation=accepted,
                slot_record={"slot":consumed_slot["slot"], "attempt_status":accepted["attempt_status"],
                             "policy_status":syntax["policy_status"], "code":accepted["code"],
                             "candidate_sha":accepted["candidate_sha"]},
                observed_tool_operation=capture.tool_event,
                suspended=capture.tool_event is not None or observed["stop_error_type"] is not None
                          or observed["drain_error_type"] is not None)
        except BaseException as error:
            receipt["error_type"] = type(error).__name__
            if process is not None and process.poll() is None:
                try: stop_owned(process)
                except BaseException as stop_error:
                    receipt.update(suspended=True, stop_error_type=type(stop_error).__name__)
            if capture is not None:
                try: capture.close()
                except BaseException as drain_error:
                    receipt.update(suspended=True, drain_error_type=type(drain_error).__name__)
                receipt["capture"] = capture.snapshot()
                if capture.tool_event is not None:
                    receipt.update(suspended=True, observed_tool_operation=capture.tool_event)
            if not isinstance(error, Exception):
                receipt["suspended"] = True
                raise
        finally:
            self.active = None if process is None or process.poll() is not None else process
            _write(directory / "receipt.json", receipt)
        return receipt

    def close(self):
        self.closed = True
        if self.active is not None:
            receipt = process_tree.stop(self.active)
            _write(self.active_directory / "closure-stop-receipt.json", receipt)
            process_tree.require_verified(receipt)
            self.active = None
        if self.capture is not None:
            self.capture.close()
            if not self.capture.snapshot()["drain_threads_stopped"]:
                raise RuntimeError("generation capture threads remain open")
