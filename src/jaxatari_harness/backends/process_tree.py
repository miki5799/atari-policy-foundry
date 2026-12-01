"""Stop a live owned child and descendants, including separate tool sessions.

Only PID/PPID/UID/start time/state are inspected, never commands/environments.
Each signal rechecks ownership and start time. An already exited/reparented tree
cannot be reconstructed safely; report that boundary instead of guessing PIDs.
"""
import ctypes
import errno
import os
import signal
import subprocess
import sys
import time


class _DarwinBSDInfo(ctypes.Structure):
    # macOS sys/proc_info.h PROC_PIDTBSDINFO. Name fields are padding here;
    # their contents are never decoded, retained or emitted.
    _fields_ = [(name, ctypes.c_uint32) for name in (
        "flags", "status", "xstatus", "pid", "parent_pid", "uid", "gid",
        "ruid", "rgid", "svuid", "svgid", "reserved")]
    _fields_ += [("unused_names", ctypes.c_char * 48)]
    _fields_ += [(name, ctypes.c_uint32) for name in (
        "nfiles", "pgid", "pjobc", "tdev", "tpgid", "nice")]
    _fields_ += [("start_seconds", ctypes.c_uint64), ("start_microseconds", ctypes.c_uint64)]


def process_identity(pid):
    """Kernel lifetime pin (Darwin: start time in microseconds; Linux: start time in clock ticks);
    unavailable/denied is never a fallback."""
    if sys.platform == "linux":
        try:
            with open(f"/proc/{pid}/stat", "rb") as handle:
                stat = handle.read()
            uid = os.stat(f"/proc/{pid}").st_uid
        except (FileNotFoundError, ProcessLookupError):
            return None
        # The command name may hold spaces and parentheses; the fields after it do not.
        fields = stat[stat.rindex(b")") + 2:].split()
        return {"pid": int(pid), "parent_pid": int(fields[1]), "uid": uid, "started_at": [int(fields[19])]}
    if sys.platform != "darwin":
        raise RuntimeError("Process closure requires qualified Darwin or Linux lifetime identity")
    library = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    library.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]
    library.proc_pidinfo.restype = ctypes.c_int
    info = _DarwinBSDInfo()
    size = ctypes.sizeof(info)
    count = library.proc_pidinfo(pid, 3, 0, ctypes.byref(info), size)
    if count != size:
        if count == 0 and ctypes.get_errno() == errno.ESRCH:
            return None
        raise RuntimeError("Cannot qualify kernel process lifetime identity")
    return {"pid": int(info.pid), "parent_pid": int(info.parent_pid), "uid": int(info.uid),
            "started_at": [int(info.start_seconds), int(info.start_microseconds)]}


def process_snapshot():
    output = subprocess.check_output(["/bin/ps", "-Ao", "pid=,ppid=,uid=,lstart=,stat="], text=True)
    rows = {}
    for line in output.splitlines():
        parts = line.split()
        if len(parts) == 9:
            pid, parent, uid = map(int, parts[:3])
            if uid != os.getuid():
                # Keep foreign parentage visible, but never qualify/signals it.
                rows[pid] = {"pid": pid, "parent_pid": parent, "uid": uid,
                             "started_at": None, "state": parts[8]}
                continue
            identity = process_identity(pid)
            if identity is not None:
                rows[pid] = {**identity, "state": parts[8]}
    return rows


def same_process(saved, current):
    return current is not None and all(saved[key] == current[key] for key in ("pid", "uid", "started_at"))


def signal_owned(saved, value):
    current = process_snapshot().get(saved["pid"])
    if not same_process(saved, current) or saved["uid"] != os.getuid():
        return False
    try:
        os.kill(saved["pid"], value)
    except ProcessLookupError:
        return False
    return True


def require_verified(receipt):
    if receipt.get("status") != "stopped" or not receipt.get("live_owned_tree_verified"):
        raise RuntimeError("Learner process closure is unqualified; policy freeze/final refused")


def stop(proc, *, force=True):
    """Freeze the live tree, stop all observed owners, verify no live survivors.

    Root ownership comes from the unreaped Popen child. Start-time checked
    descendants must still connect to that root while collecting. This handles
    separate process groups/sessions; it does not discover unknown old orphans.
    """
    if not force:
        raise ValueError("Cooperative stop is not qualified for process closure")
    receipt = {"root_pid": proc.pid, "signal": "SIGKILL-of-stopped-owned-tree",
               "identity": "PID+UID+Darwin-kernel-start-seconds-and-microseconds; no names/commands/environments retained", "owned": []}
    if proc.poll() is not None:
        return {**receipt, "status": "root-already-exited", "live_owned_tree_verified": False}
    graph = process_snapshot()
    root = graph.get(proc.pid)
    if root is None or root["uid"] != os.getuid():
        raise RuntimeError("Cannot establish ownership of the live child process")
    owned = {proc.pid: root}
    stopped = set()
    missing = []
    try:
        for _ in range(16):
            for pid, row in list(owned.items()):
                if pid not in stopped:
                    if signal_owned(row, signal.SIGSTOP):
                        stopped.add(pid)
                    else:
                        missing.append(pid)
                        raise RuntimeError("Process ownership lost before stop; no stale descendant lookup")
            graph = process_snapshot()
            additions = [row for pid, row in graph.items() if pid not in owned and row["parent_pid"] in owned]
            if not additions:
                break
            for row in additions:
                if row["uid"] != os.getuid():
                    raise RuntimeError("Descendant has another owner; refusing to signal it")
                owned[row["pid"]] = row
        else:
            raise RuntimeError("Owned process tree did not stabilize before stopping")
        receipt["owned"] = [{key: row[key] for key in ("pid", "parent_pid", "uid", "started_at")} for row in owned.values()]
        receipt["ownership_lost_before_stop"] = missing
        for row in reversed(list(owned.values())):
            signal_owned(row, signal.SIGKILL)
        deadline = time.monotonic() + 1
        live = []
        while True:
            graph = process_snapshot()
            live = [row for pid, row in owned.items() if same_process(row, graph.get(pid)) and not graph[pid]["state"].startswith("Z")]
            if not live or time.monotonic() >= deadline:
                break
            time.sleep(.02)
        for row in live:
            signal_owned(row, signal.SIGKILL)
        proc.wait(timeout=5)
        graph = process_snapshot()
        remaining = [pid for pid,row in owned.items() if same_process(row,graph.get(pid)) and not graph[pid]["state"].startswith("Z")]
        if remaining or missing:
            raise RuntimeError("Owned process termination has missing owners or live survivors")
        return {**receipt, "status": "stopped", "live_owned_tree_verified": True}
    finally:
        # Never leave a captured descendant suspended after a failed check.
        for pid in stopped:
            row = owned[pid]
            if proc.poll() is None or pid != proc.pid:
                signal_owned(row, signal.SIGCONT)
