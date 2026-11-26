"""Shared public capsule Seatbelt profile and observed tool ownership."""
from contextlib import closing
import json
import os
from pathlib import Path
import signal
import subprocess
import time


SEATBELT = "/usr/bin/sandbox-exec"


def sandbox_profile(capsule, identity, *, pty=False, executables=()):
    capsule = Path(capsule).resolve(strict=True)
    prefix = Path(identity["base_prefix"]).resolve(strict=True)
    q = lambda p: json.dumps(str(p))
    return "\n".join([
        "(version 1)", "(deny default)",
        "(allow process-exec)", "(allow process-fork)",
        "(allow signal (target same-sandbox))", "(allow sysctl-read)",
        "(allow process-info* (target same-sandbox))",
        '(allow mach-lookup (global-name "com.apple.system.opendirectoryd.libinfo"))',
        '(allow file-map-executable)',
        '(allow file-read-metadata)',
        '(allow file-read* (literal "/"))',
        '(allow file-read* (subpath "/System") (subpath "/private/var/db/dyld") (subpath "/usr/lib") (subpath "/bin") (subpath "/usr/bin"))',
        '(allow file-read* (literal "/dev/null") (literal "/dev/urandom") (literal "/dev/random"))',
        '(allow file-write* (literal "/dev/null"))',
        f'(allow file-read* (subpath {q(prefix)}))',
        f'(deny file-read* (subpath {q(prefix / "lib/python3.12/site-packages")}))',
        f'(allow file-read* file-write* (subpath {q(capsule)}))',
        '(deny network*)',
        # Pseudo-terminals for unified exec sessions with `tty: true` (radix codex-0.160 profile).
        *(['(allow file-read* file-write* file-ioctl (regex #"^/dev/ttys[0-9]+$"))'] if pty else []),
        # Pinned tool executables outside the capsule (radix codex-0.160 profile: Codex's apply_patch).
        *[f'(allow file-read* (literal {q(path)}))' for path in executables],
    ]) + "\n"


def tool_environment(capsule):
    return {"PATH": str(Path(capsule) / ".python-bin") + ":/usr/bin:/bin",
            "HOME": str(capsule), "TMPDIR": str(Path(capsule) / ".tmp"),
            # zsh writes heredocs to TMPPREFIX (default /tmp/zsh), which the Seatbelt denies.
            "TMPPREFIX": str(Path(capsule) / ".tmp" / "zsh"),
            "LANG": "C.UTF-8", "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}


def process_snapshot():
    rows=subprocess.check_output(["/bin/ps","-axo","pid=,ppid=,lstart="],text=True,
                                 env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},timeout=5)
    return {int(parts[0]):{"parent":int(parts[1]),"birth":" ".join(parts[2:])}
            for line in rows.splitlines() if len(parts:=line.split()) >= 7}


def observe_descendants(record):
    snapshot=process_snapshot()
    identities=record.get("births",{})
    live={int(pid) for pid,birth in identities.items()
          if int(pid) in snapshot and snapshot[int(pid)]["birth"]==birth}
    while True:
        more={pid for pid,item in snapshot.items() if item["parent"] in live}
        if more <= live: break
        live |= more
    record["pids"]=sorted(live)
    record["births"]={str(pid):snapshot[pid]["birth"] for pid in live}
    return record


def kill_registered(record):
    record=observe_descendants(dict(record))
    # Verify each birth again immediately before signalling. A stale PID must
    # never become authority over a newly created, unrelated host process.
    for pid in sorted(record["pids"],reverse=True):
        if pid <= 1 or pid == os.getpid(): continue
        current=process_snapshot().get(pid)
        if not current or current["birth"] != record["births"][str(pid)]: continue
        try: os.kill(pid,signal.SIGKILL)
        except ProcessLookupError: pass
    # Each group member observed above was killed by verified identity. Avoid
    # killpg on an old numeric group ID after its leader exits or is reused.


class CapsuleCommand:
    """One process group, plus descendants observed by birth identity."""
    def __init__(self, capsule, profile, command, *, seconds, output_bytes):
        self.output_bytes = output_bytes
        self.start = time.monotonic()
        self.deadline = self.start + seconds
        self.process = subprocess.Popen(
            [SEATBELT, "-f", str(profile), "/bin/sh", "-c", command],
            cwd=capsule, env=tool_environment(capsule), start_new_session=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, close_fds=True)
        self.owned = {}
        self.next_observation = self.start
        self.output = bytearray()
        self.result = None
        try:
            os.set_blocking(self.process.stdout.fileno(), False)
            self._observe()
        except BaseException:
            self.close("launch_failure")
            raise

    def _observe(self):
        from .process_tree import darwin_identity, same_process

        snapshot = _process_rows()
        parents = {self.process.pid}  # Own, unreaped root.
        for pid, recorded in self.owned.items():
            if pid in snapshot and same_process(recorded, darwin_identity(pid)):
                parents.add(pid)
        while True:
            new = set()
            for pid, (parent, uid, _, _) in snapshot.items():
                if uid != os.getuid() or parent not in parents or pid in parents:
                    continue
                identity = darwin_identity(pid)
                if identity is not None and identity["parent_pid"] == parent and identity["uid"] == uid:
                    self.owned[pid] = identity
                    new.add(pid)
            if not new:
                break
            parents.update(new)
        self.next_observation = time.monotonic() + 0.05

    def poll(self):
        if self.result is not None:
            return self.result
        now = time.monotonic()
        if now >= self.deadline:
            return self.close("tool_timeout")
        if now >= self.next_observation:
            self._observe()
        try:
            block = os.read(self.process.stdout.fileno(), min(65536, self.output_bytes + 1 - len(self.output)))
        except BlockingIOError:
            return None
        if not block:
            return self.close("exited", grace=True)
        self.output.extend(block)
        if len(self.output) > self.output_bytes:
            return self.close("tool_output_limit")
        return None

    def close(self, reason, *, grace=False):
        if self.result is not None:
            return self.result
        # Do not poll or reap before signalling the dedicated process group.
        # The unreaped leader pins its PID even when its stdout pipe closed.
        # A short grace preserves ordinary shell exits but does not wait for a
        # background command that deliberately closed its output descriptors.
        process = self.process
        if grace:
            # Darwin kqueue reports leader exit without reaping the leader.
            import select
            try:
                with closing(select.kqueue()) as queue:
                    events = queue.control([select.kevent(process.pid, filter=select.KQ_FILTER_PROC,
                                            flags=select.KQ_EV_ADD, fflags=select.KQ_NOTE_EXIT)], 1, 0.02)
                    if not events:
                        reason = "output_closed_before_exit"
            except ProcessLookupError:
                pass
        from .process_tree import darwin_identity, same_process
        try:
            self._observe()
        finally:
            try:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                except PermissionError:
                    # Darwin can report EPERM for a group containing only an
                    # exited, unreaped process. Never hide a live group member.
                    if any(group == process.pid and not state.startswith("Z")
                           for _, _, group, state in _process_rows().values()):
                        raise
                for pid, recorded in self.owned.items():
                    if same_process(recorded, darwin_identity(pid)):
                        try:
                            os.kill(pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
            finally:
                try:
                    process.wait(timeout=5)
                finally:
                    process.stdout.close()
        until = time.monotonic() + 1
        while self.owned:
            rows = _process_rows()
            live = any(pid in rows and not rows[pid][3].startswith("Z")
                       and same_process(recorded, darwin_identity(pid))
                       for pid, recorded in self.owned.items())
            if not live:
                break
            if time.monotonic() >= until:
                raise RuntimeError("Observed capsule descendant did not stop")
            time.sleep(.01)
        self.result = {
            "exit_code": process.returncode, "reason": reason, "observed_bytes": len(self.output),
            "captured": bytes(self.output[:self.output_bytes]),
            "elapsed_seconds": time.monotonic() - self.start,
            "observed_descendants": len(self.owned),
        }
        return self.result


PS_SECONDS, PS_TRIES = 10, 3


def _process_rows():
    # A loaded host can take over a second to list processes; a slow listing is retried, never fatal
    # on its first timeout (a 1 s limit failed a live radix harness, issue #26 F2).
    for attempt in range(PS_TRIES):
        try:
            rows = subprocess.check_output(["/bin/ps", "-axo", "pid=,ppid=,uid=,pgid=,stat="], text=True,
                                          env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, timeout=PS_SECONDS)
            break
        except subprocess.TimeoutExpired:
            if attempt == PS_TRIES - 1:
                raise
    return {int(pid): (int(parent), int(uid), int(group), state) for pid, parent, uid, group, state
            in (line.split() for line in rows.splitlines())}
