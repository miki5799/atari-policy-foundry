"""Fail-closed OS isolation for public-observation policies: Seatbelt on macOS,
Landlock and seccomp on x86-64 Linux.

PolicyProcess(source).act({"objects": [...], "episode_step": n}) -> int.
The trusted caller passes the policy contract, python-bundle or single-file
(make_policy or Policy; action IDs or names), before the worker reads submitted source.
Call reset() between episodes and close() when done, or use a context manager.
The worker receives source over stdin and can read only the trusted worker,
Python runtime and system libraries. It cannot read the repo, write files,
connect to networks or start processes. Trusted Python startup precedes the
sandbox_init call; source is read only after sandbox installation succeeds.
This protects runtime information;
it does not establish an independent/isolated provenance for policy authors.
"""
import builtins
import json
import os
from pathlib import Path
import platform
import selectors
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PYTHON = Path(sys.executable)  # the worker runs isolated (-I -S): only the interpreter matters


class PolicyError(RuntimeError):
    def __init__(self, message, *, category=None, error_type=None):
        super().__init__(message)
        self.category = category
        self.error_type = error_type

    def describe(self):
        """A fixed message with the failure category and builtin exception type, where known."""
        details = ", ".join(filter(None, (self.category, self.error_type)))
        return f"{self} ({details})" if details else str(self)


def _builtin_error(name):
    """Bound a worker-reported type: policies choose the names of their own exception classes."""
    known = getattr(builtins, name, None) if isinstance(name, str) else None
    return name if isinstance(known, type) and issubclass(known, BaseException) else "custom exception"


def _site_packages(python, prefix):
    return prefix / "lib" / ("python" + ".".join(python.name.removeprefix("python").split(".")[:2])) / "site-packages"


def landlock_rules(python, prefix, worker):
    """The Seatbelt profile's readable paths for the Linux worker."""
    return json.dumps({"read": [str(prefix), str(worker), "/usr/lib", "/lib", "/lib64",
                                "/dev/null", "/dev/urandom", "/dev/random"],
                       "hide": [str(_site_packages(python, prefix))]})


def sandbox_profile(python, prefix, worker):
    def quoted(path):
        return json.dumps(str(path))

    return "\n".join([
        "(version 1)", "(deny default)",
        "(allow sysctl-read)",
        "(allow file-read* (subpath \"/System/Library\") (subpath \"/usr/lib\"))",
        "(allow file-read* (literal \"/dev/null\") (literal \"/dev/urandom\") (literal \"/dev/random\"))",
        f"(allow file-read* (subpath {quoted(prefix)}) (literal {quoted(worker)}))",
        f"(deny file-read* (subpath {quoted(_site_packages(python, prefix))}))",
    ])


class PolicyProcess:
    def __init__(self, source: str, *, python=None, timeout=2.0,
                 policy_contract="python-bundle"):
        self.process = None
        self.selector = None
        self.buffer = bytearray()
        self.timeout = float(timeout)
        if policy_contract not in ("python-bundle", "single-file"):
            raise ValueError("Invalid policy contract")
        if not 0 < self.timeout <= 30:
            raise ValueError("Invalid policy response timeout")
        if not isinstance(source, str) or len(source.encode()) > 1024**2:
            raise ValueError("Policy source must be a string of at most 1 MiB")
        if os.environ.get("APF_UNSANDBOXED_POLICY") == "1":
            # Set only by the Colab evaluation bootstrap: its kernel lacks Landlock, and a frozen
            # policy under evaluation is not confined there. Learning never sets it.
            rules = lambda *_: "unsandboxed"
        elif sys.platform == "darwin" and Path("/usr/bin/sandbox-exec").is_file():
            rules = sandbox_profile
        elif sys.platform == "linux" and platform.machine() == "x86_64":
            rules = landlock_rules
        else:
            raise PolicyError("macOS Seatbelt or x86-64 Linux is required; no unsandboxed fallback")
        executable = Path(python or DEFAULT_PYTHON).resolve(strict=True)
        # Probe only the trusted runtime before launching untrusted policy code.
        prefix = Path(subprocess.check_output(
            [str(executable), "-I", "-S", "-c", "import sys; print(sys.base_prefix)"],
            env={"PATH": "/usr/bin:/bin", "LANG": "C"}, text=True,
            timeout=10).strip()).resolve()
        if ROOT == prefix or ROOT in prefix.parents:
            raise PolicyError("Python runtime must be outside the repository")
        worker = Path(__file__).with_name("policy_worker.py").resolve()
        profile = rules(executable, prefix, worker)
        try:
            self.process = subprocess.Popen(
                [str(executable), "-I", "-S", "-B", str(worker), profile, policy_contract],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, cwd=str(prefix),
                env={"PATH": "/usr/bin:/bin", "LANG": "C"},
                bufsize=0, close_fds=True)
            os.set_blocking(self.process.stdin.fileno(), False)
            os.set_blocking(self.process.stdout.fileno(), False)
            self.selector = selectors.DefaultSelector()
            self.selector.register(self.process.stdout, selectors.EVENT_READ)
            self._request({"op": "load", "source": source}, timeout=10)
        except BaseException:
            self.close()
            raise

    def _send(self, payload, deadline):
        remaining = memoryview(payload)
        fd = self.process.stdin.fileno()
        try:
            sent = os.write(fd, remaining)
            remaining = remaining[sent:]
        except BlockingIOError:
            pass
        if remaining:
            # Nonblocking writes ensure a policy that stops reading cannot hang
            # the broker even for a large source or observation request.
            with selectors.DefaultSelector() as writable:
                writable.register(self.process.stdin, selectors.EVENT_WRITE)
                while remaining:
                    wait = deadline - time.monotonic()
                    if wait <= 0 or not writable.select(wait):
                        raise PolicyError("Policy response timeout", category="timeout")
                    try:
                        sent = os.write(fd, remaining)
                        remaining = remaining[sent:]
                    except BlockingIOError:
                        pass

    def _request(self, request, *, timeout=None):
        if self.process is None:
            raise PolicyError("Worker is closed")
        deadline = time.monotonic() + (self.timeout if timeout is None else timeout)
        payload = _encode_request(request)
        try:
            self._send(payload, deadline)
            while b"\n" not in self.buffer:
                wait = deadline - time.monotonic()
                if wait <= 0 or not self.selector.select(wait):
                    raise PolicyError("Policy response timeout", category="timeout")
                block = os.read(self.process.stdout.fileno(), 65537)
                if not block:
                    raise PolicyError("Sandboxed worker exited or sandbox initialization failed")
                self.buffer.extend(block)
                if len(self.buffer) > 65536:
                    raise PolicyError("Oversized policy response")
            line, _, rest = self.buffer.partition(b"\n")
            self.buffer = bytearray(rest)
            return _parse_response(line, request["op"])
        except BaseException:
            self.close()
            raise

    def act(self, obs):
        _validate_observation(obs)
        return self._request({"op": "act", "observation": obs})

    def reset(self):
        self._request({"op": "reset"})

    def close(self):
        if self.selector is not None:
            self.selector.close()
            self.selector = None
        if self.process is not None:
            if self.process.poll() is None:
                self.process.kill()
            self.process.wait(timeout=5)
            self.process.stdin.close()
            self.process.stdout.close()
            self.process = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


_EXPECTED_OBJECT_FIELDS = {"category", "x", "y", "width", "height", "hud", "orientation", "value"}


def _validate_observation(obs):
    if not isinstance(obs, dict) or set(obs) != {"objects", "episode_step"}:
        raise ValueError("Only public objects and episode_step may be transmitted")
    if type(obs["episode_step"]) is not int or obs["episode_step"] < 0 or not isinstance(obs["objects"], list):
        raise ValueError("Invalid public observation")
    for item in obs["objects"]:
        if not isinstance(item, dict) or set(item) != _EXPECTED_OBJECT_FIELDS:
            raise ValueError("Unexpected object fields")


def _encode_request(request):
    payload = json.dumps(request, allow_nan=False, separators=(",", ":")).encode() + b"\n"
    if len(payload) > 2 * 1024**2:
        raise ValueError("Oversized policy request")
    return payload


def _parse_response(line, op):
    response = json.loads(line, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite response")))
    if isinstance(response, dict) and "error" in response:
        category = response.get("category")
        if category not in ("syntax", "interface", "initialization", "reset"):
            category = None
        raise PolicyError("Policy execution failed", category=category,
                          error_type=_builtin_error(response["error"]))
    if not isinstance(response, dict):
        raise PolicyError("Policy execution failed")
    if op == "act":
        action = response.get("action")
        if set(response) != {"action"} or type(action) is not int or not 0 <= action <= 17:
            raise PolicyError("Invalid policy action response")
        return action
    if response != {"ok": True}:
        raise PolicyError("Invalid worker acknowledgement")


def act_batch(items, *, max_workers=1):
    """Run `act(obs)` across `(key, worker, obs)` items with at most `max_workers` workers
    in flight at once. Returns `(actions, errors)` dicts keyed by `key`."""
    items = list(items)
    actions, errors = {}, {}
    if max_workers <= 1 or len(items) <= 1:
        for key, worker, obs in items:
            try:
                actions[key] = worker.act(obs)
            except Exception as exc:
                errors[key] = exc
        return actions, errors
    pending = list(reversed(items))
    in_flight = {}  # key -> (worker, deadline)
    with selectors.DefaultSelector() as readable:
        def dispatch():
            while pending and len(in_flight) < max_workers:
                key, worker, obs = pending.pop()
                try:
                    _validate_observation(obs)
                    if worker.process is None:
                        raise PolicyError("Worker is closed")
                    payload = _encode_request({"op": "act", "observation": obs})
                    deadline = time.monotonic() + worker.timeout
                    worker._send(payload, deadline)
                    readable.register(worker.process.stdout, selectors.EVENT_READ, data=key)
                    in_flight[key] = (worker, deadline)
                except Exception as exc:
                    worker.close()
                    errors[key] = exc

        def fail_flight(key, exc):
            worker, _ = in_flight.pop(key)
            if worker.process is not None:
                try:
                    readable.unregister(worker.process.stdout)
                except (KeyError, ValueError):
                    pass
            worker.close()
            errors[key] = exc

        try:
            dispatch()
            while in_flight:
                now = time.monotonic()
                wait = max(0.0, min(deadline for _, deadline in in_flight.values()) - now)
                for sel_key, _ in readable.select(wait):
                    key = sel_key.data
                    worker, _ = in_flight[key]
                    try:
                        block = os.read(worker.process.stdout.fileno(), 65537)
                        if not block:
                            raise PolicyError("Sandboxed worker exited or sandbox initialization failed")
                        worker.buffer.extend(block)
                        if len(worker.buffer) > 65536:
                            raise PolicyError("Oversized policy response")
                        if b"\n" in worker.buffer:
                            line, _, rest = worker.buffer.partition(b"\n")
                            worker.buffer = bytearray(rest)
                            readable.unregister(worker.process.stdout)
                            in_flight.pop(key)
                            actions[key] = _parse_response(line, "act")
                    except Exception as exc:
                        if key in in_flight:
                            fail_flight(key, exc)
                        else:
                            worker.close()
                            errors[key] = exc
                now = time.monotonic()
                for key in [k for k, (_, deadline) in in_flight.items() if now >= deadline]:
                    fail_flight(key, PolicyError("Policy response timeout", category="timeout"))
                dispatch()
        except BaseException:
            for worker, _ in in_flight.values():
                worker.close()
            raise
    return actions, errors
