"""Fail-closed macOS Seatbelt isolation for public-observation policies.

PolicyProcess(source).act({"objects": [...], "episode_step": n}) -> int.
Call reset() between episodes and close() when done, or use a context manager.
The worker receives source over stdin and can read only the trusted worker,
Python runtime and system libraries. It cannot read the repo, write files,
connect to networks or start processes. Trusted Python startup precedes the
sandbox_init call; source is read only after sandbox installation succeeds.
This protects runtime information;
it does not establish an independent/isolated provenance for policy authors.
"""
import json
import os
from pathlib import Path
import selectors
import subprocess
import sys
import time

ROOT = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/worktrees/jaxatari-frostbite')
DEFAULT_PYTHON = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/venv/bin/python')


class PolicyError(RuntimeError):
    def __init__(self, message, *, category=None):
        super().__init__(message)
        self.category = category


def sandbox_profile(python, prefix, worker):
    def quoted(path):
        return json.dumps(str(path))

    stdlib = prefix / "lib" / ("python" + ".".join(python.name.removeprefix("python").split(".")[:2]))
    return "\n".join([
        "(version 1)", "(deny default)",
        "(allow sysctl-read)",
        "(allow file-read* (subpath \"/System/Library\") (subpath \"/usr/lib\"))",
        "(allow file-read* (literal \"/dev/null\") (literal \"/dev/urandom\") (literal \"/dev/random\"))",
        f"(allow file-read* (subpath {quoted(prefix)}) (literal {quoted(worker)}))",
        f"(deny file-read* (subpath {quoted(stdlib / 'site-packages')}))",
    ])



# Restart-local operational adapter: preserve one outstanding request across host
# pauses. No action is resent and the policy is never reset/replaced on a pause.
PAUSE_LOG = None

def _account_host_pause(deadline, expected_wait=0.0):
    mono, wall = time.monotonic(), time.time()
    elapsed = mono - deadline['last_mono']
    wall_elapsed = wall - deadline['last_wall']
    overshoot = max(0.0, elapsed - expected_wait)
    sleep_gap = max(0.0, wall_elapsed - elapsed)
    if overshoot > 1.0 or sleep_gap > 1.0:
        # Only host scheduling/sleep gaps are forgiven; a responsive host with
        # an unresponsive policy still reaches the 30-second request deadline.
        extension = overshoot + 5.0
        deadline['expires'] += extension
        if PAUSE_LOG is not None:
            with Path(PAUSE_LOG).open('a') as stream:
                stream.write(json.dumps({'at_unix': wall, 'event': 'host_pause_grace',
                    'monotonic_elapsed': elapsed, 'wall_elapsed': wall_elapsed,
                    'deadline_extension_seconds': extension}) + '\n')
    deadline['last_mono'], deadline['last_wall'] = mono, wall

def _pause_aware_wait(selector, deadline):
    while True:
        _account_host_pause(deadline)
        remaining = deadline['expires'] - time.monotonic()
        if remaining <= 0:
            return []
        interval = min(0.25, remaining)
        events = selector.select(interval)
        _account_host_pause(deadline, interval)
        if events:
            return events

class PolicyProcess:
    def __init__(self, source: str, *, python=None, timeout=30.0):
        self.process = None
        self.selector = None
        self.buffer = bytearray()
        self.timeout = float(timeout)
        if not 0 < self.timeout <= 30:
            raise ValueError("Invalid policy response timeout")
        if not isinstance(source, str) or len(source.encode()) > 1024**2:
            raise ValueError("Policy source must be a string of at most 1 MiB")
        if sys.platform != "darwin" or not Path("/usr/bin/sandbox-exec").is_file():
            raise PolicyError("macOS Seatbelt is required; no unsandboxed fallback")
        executable = Path(python or DEFAULT_PYTHON).resolve(strict=True)
        # Probe only the trusted runtime before launching untrusted policy code.
        prefix = Path(subprocess.check_output(
            [str(executable), "-I", "-S", "-c", "import sys; print(sys.base_prefix)"],
            env={"PATH": "/usr/bin:/bin", "LANG": "C"}, text=True,
            timeout=10).strip()).resolve()
        if ROOT == prefix or ROOT in prefix.parents:
            raise PolicyError("Python runtime must be outside the repository")
        worker = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/worktrees/jaxatari-frostbite/research/jaxatari/policy_worker.py').resolve()
        profile = sandbox_profile(executable, prefix, worker)
        try:
            self.process = subprocess.Popen(
                [str(executable), "-I", "-S", "-B", str(worker), profile],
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

    def _request(self, request, *, timeout=None):
        if self.process is None:
            raise PolicyError("Worker is closed")
        now = time.monotonic()
        deadline = {'expires': now + (self.timeout if timeout is None else timeout), 'last_mono': now, 'last_wall': time.time()}
        payload = json.dumps(request, allow_nan=False, separators=(",", ":")).encode() + b"\n"
        if len(payload) > 2 * 1024**2:
            raise ValueError("Oversized policy request")
        try:
            remaining = memoryview(payload)
            # Nonblocking writes ensure a policy that stops reading cannot hang
            # the broker even for a large source or observation request.
            with selectors.DefaultSelector() as writable:
                writable.register(self.process.stdin, selectors.EVENT_WRITE)
                while remaining:
                    if not _pause_aware_wait(writable, deadline):
                        raise PolicyError("Policy response timeout", category="timeout")
                    try:
                        sent = os.write(self.process.stdin.fileno(), remaining)
                        remaining = remaining[sent:]
                    except BlockingIOError:
                        pass
            while b"\n" not in self.buffer:
                if not _pause_aware_wait(self.selector, deadline):
                    raise PolicyError("Policy response timeout", category="timeout")
                block = os.read(self.process.stdout.fileno(), 65537)
                if not block:
                    raise PolicyError("Sandboxed worker exited or sandbox initialization failed")
                self.buffer.extend(block)
                if len(self.buffer) > 65536:
                    raise PolicyError("Oversized policy response")
            line, _, rest = self.buffer.partition(b"\n")
            self.buffer = bytearray(rest)
            response = json.loads(line, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite response")))
            if isinstance(response, dict) and "error" in response:
                category = response.get("category")
                if category not in ("syntax", "interface", "initialization", "reset"):
                    category = None
                raise PolicyError("Policy execution failed", category=category)
            if not isinstance(response, dict):
                raise PolicyError("Policy execution failed")
            if request["op"] == "act":
                action = response.get("action")
                if set(response) != {"action"} or type(action) is not int or not 0 <= action <= 17:
                    raise PolicyError("Invalid policy action response")
                return action
            if response != {"ok": True}:
                raise PolicyError("Invalid worker acknowledgement")
        except BaseException:
            self.close()
            raise

    def act(self, obs):
        if not isinstance(obs, dict) or set(obs) != {"objects", "episode_step"}:
            raise ValueError("Only public objects and episode_step may be transmitted")
        expected = {"category", "x", "y", "width", "height", "hud", "orientation", "value"}
        if type(obs["episode_step"]) is not int or obs["episode_step"] < 0 or not isinstance(obs["objects"], list):
            raise ValueError("Invalid public observation")
        for item in obs["objects"]:
            if not isinstance(item, dict) or set(item) != expected:
                raise ValueError("Unexpected object fields")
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
