"""Private JSONL worker for policy_process; run only behind its OS sandbox
(Seatbelt on macOS, Landlock and seccomp on x86-64 Linux).

A trusted argv value names the policy contract, python-bundle or single-file:
make_policy() or Policy() returning an object whose act() yields an action ID or
action name, with an optional reset().
The observation contains objects and episode_step only.
No simulator, episode seed, clone handle or evaluation metadata is transferred.
"""
import contextlib
import ctypes
import inspect
import json
import os
import resource
import sys


def seal_macos(profile):
    library = ctypes.CDLL("/usr/lib/libsandbox.dylib")
    library.sandbox_init.argtypes = [ctypes.c_char_p, ctypes.c_uint64,
                                    ctypes.POINTER(ctypes.c_char_p)]
    library.sandbox_init.restype = ctypes.c_int
    error = ctypes.c_char_p()
    if library.sandbox_init(profile.encode(), 0, ctypes.byref(error)) != 0:
        raise RuntimeError("Cannot seal worker process permissions")


def _readable(paths, hidden):
    """Landlock only allows: grant every sibling on the way down to a hidden path."""
    for path in paths:
        if not os.path.exists(path):
            continue
        if not any(h.startswith(path + "/") for h in hidden):
            yield path
            continue
        for name in os.listdir(path):
            child = os.path.join(path, name)
            if child not in hidden:
                yield from _readable([child], hidden)


def seal_linux(rules):
    """Landlock: read-only access to the listed paths, no execution or writes.
    seccomp: no sockets or io_uring, x86-64 system calls only."""
    rules = json.loads(rules)
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    abi = libc.syscall(444, None, 0, 1)  # landlock_create_ruleset(..., VERSION)
    if abi < 1:
        raise RuntimeError("Landlock is unavailable")
    # Every filesystem right this ABI knows: 13 bits, then REFER, TRUNCATE, IOCTL_DEV.
    handled = (1 << {1: 13, 2: 14, 3: 15, 4: 15}.get(abi, 16)) - 1
    read_file, read_dir = 1 << 2, 1 << 3
    ruleset = libc.syscall(444, ctypes.byref(ctypes.c_uint64(handled)), 8, 0)
    if ruleset < 0:
        raise RuntimeError("Cannot create Landlock ruleset")

    class PathBeneath(ctypes.Structure):
        _pack_ = 1
        _fields_ = [("allowed_access", ctypes.c_uint64), ("parent_fd", ctypes.c_int32)]

    for path in _readable(rules["read"], set(rules["hide"])):
        descriptor = os.open(path, os.O_PATH | os.O_CLOEXEC)
        access = read_file | read_dir if os.path.isdir(path) else read_file
        if libc.syscall(445, ruleset, 1, ctypes.byref(PathBeneath(access, descriptor)), 0) != 0:
            raise RuntimeError("Cannot add Landlock rule")
        os.close(descriptor)
    if libc.prctl(38, 1, 0, 0, 0) != 0 or libc.syscall(446, ruleset, 0) != 0:  # NO_NEW_PRIVS, restrict_self
        raise RuntimeError("Cannot seal worker process permissions")
    os.close(ruleset)

    class Instruction(ctypes.Structure):
        _fields_ = [("code", ctypes.c_uint16), ("jt", ctypes.c_uint8), ("jf", ctypes.c_uint8), ("k", ctypes.c_uint32)]

    class Program(ctypes.Structure):
        _fields_ = [("len", ctypes.c_uint16), ("filter", ctypes.POINTER(Instruction))]

    deny = 0x00050000 | 1  # SECCOMP_RET_ERRNO | EPERM
    program = (Instruction * 9)(
        Instruction(0x20, 0, 0, 4),            # load arch
        Instruction(0x15, 1, 0, 0xC000003E),   # x86-64?
        Instruction(0x06, 0, 0, 0x80000000),   # otherwise kill the process
        Instruction(0x20, 0, 0, 0),            # load system call number
        Instruction(0x35, 3, 0, 0x40000000),   # x32 numbers: deny
        Instruction(0x15, 2, 0, 41),           # socket: deny
        Instruction(0x15, 1, 0, 425),          # io_uring_setup: deny
        Instruction(0x06, 0, 0, 0x7FFF0000),   # allow
        Instruction(0x06, 0, 0, deny))
    if libc.prctl(22, 2, ctypes.byref(Program(9, program)), 0, 0) != 0:  # PR_SET_SECCOMP, FILTER
        raise RuntimeError("Cannot install seccomp filter")


def main():
    # Only this trusted bootstrap executes before the sandbox is installed. Its
    # rules arrive as an argv value, before any submitted source is read.
    # Homebrew Python needs directory access during startup that no submitted
    # policy should receive, so enforce the boundary after trusted imports.
    policy_contract = sys.argv[2]
    if policy_contract not in ("python-bundle", "single-file"):
        raise ValueError("Invalid policy contract")
    # Linux's ru_maxrss keeps the spawning process's peak across exec, so a worker started
    # by a large evaluator would start over budget. There the worker's own peak is VmHWM,
    # read through a descriptor opened before the sandbox closes /proc.
    status = os.open("/proc/self/status", os.O_RDONLY | os.O_CLOEXEC) if sys.platform == "linux" else None
    if sys.argv[1] != "unsandboxed":
        (seal_linux if sys.platform == "linux" else seal_macos)(sys.argv[1])
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    # macOS rejects finite RLIMIT_DATA/RLIMIT_AS on this host. Check the RSS
    # high-water mark between requests; this is not a hard allocation ceiling.
    # No cumulative CPU limit: long episodes must remain possible. The parent
    # enforces a wall-clock deadline for every request and kills stalled workers.
    wire = sys.stdout
    policy = None
    while True:
        line = sys.stdin.buffer.readline(2 * 1024**2 + 1)
        if not line:
            return
        if len(line) > 2 * 1024**2 or not line.endswith(b"\n"):
            raise RuntimeError("Oversized protocol request")
        category = None
        try:
            if status is None:
                peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # bytes on macOS
            else:
                hwm = next(l for l in os.pread(status, 4096, 0).split(b"\n") if l.startswith(b"VmHWM:"))
                peak = int(hwm.split()[1]) * 1024
            if peak > 512 * 1024**2:
                raise MemoryError("Policy exceeded resident memory budget")
            request = json.loads(line)
            with contextlib.redirect_stdout(sys.stderr):
                if request["op"] == "load" and policy is None:
                    namespace = {"__name__": "submitted_policy"}
                    category = "syntax"
                    code = compile(request["source"], "<submitted_policy>", "exec")
                    category = "initialization"
                    exec(code, namespace)
                    category = "interface"
                    factory = namespace.get("Policy")
                    if callable(namespace.get("make_policy")):
                        factory = namespace["make_policy"]
                    if not callable(factory):
                        raise TypeError("A callable make_policy() or Policy() is required")
                    category = "initialization"
                    policy = factory()
                    category = "interface"
                    if not callable(getattr(policy, "act", None)):
                        raise TypeError("Policy must have a callable act(observation)")
                    inspect.signature(policy.act).bind(None)
                    response = {"ok": True}
                elif request["op"] == "reset" and policy is not None:
                    category = "reset"
                    if hasattr(policy, "reset"):
                        policy.reset()
                    response = {"ok": True}
                elif request["op"] == "act" and policy is not None:
                    action = policy.act(request["observation"])
                    if isinstance(action, str):
                        names = ("NOOP", "FIRE", "UP", "RIGHT", "LEFT", "DOWN", "UPRIGHT", "UPLEFT", "DOWNRIGHT", "DOWNLEFT", "UPFIRE", "RIGHTFIRE", "LEFTFIRE", "DOWNFIRE", "UPRIGHTFIRE", "UPLEFTFIRE", "DOWNRIGHTFIRE", "DOWNLEFTFIRE")
                        action = names.index(action)
                    if type(action) is not int or not 0 <= action <= 17:
                        raise ValueError("Action must be a Python integer in 0..17")
                    response = {"action": action}
                else:
                    raise ValueError("Invalid protocol operation")
        except BaseException as exc:
            response = {"error": type(exc).__name__, "category": category}
        wire.write(json.dumps(response, allow_nan=False) + "\n")
        wire.flush()


if __name__ == "__main__":
    main()
