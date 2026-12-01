"""The capsule sandbox on x86-64 Linux, the counterpart of `sandbox-exec -f PROFILE` on macOS.

Usage: python -I -S linux_sandbox.py RULES COMMAND [ARG ...]. RULES is the JSON file that
`sandbox_tools.sandbox_profile` writes. This trusted launcher seals itself, then executes COMMAND,
which inherits the restrictions:

- Landlock: read and execute only below `read` (except `hide`), read and write `write` (the
  capsule) and `devices`; signals and abstract Unix sockets only within the sandbox (ABI 6).
- seccomp: no sockets or io_uring, x86-64 system calls only (as the Linux policy worker).
"""
import ctypes
import json
import os
import sys

EXECUTE, WRITE_FILE, READ_FILE, READ_DIR = 1 << 0, 1 << 1, 1 << 2, 1 << 3
TRUNCATE, IOCTL_DEV = 1 << 14, 1 << 15
SCOPE_ABSTRACT_UNIX_SOCKET, SCOPE_SIGNAL = 1 << 0, 1 << 1
MINIMUM_ABI = 6  # signal scoping, as Seatbelt's `(allow signal (target same-sandbox))`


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


def seal(rules):
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    abi = libc.syscall(444, None, 0, 1)  # landlock_create_ruleset(..., VERSION)
    if abi < MINIMUM_ABI:
        raise RuntimeError(f"Landlock ABI {MINIMUM_ABI} is required (found {abi})")
    handled = (1 << 16) - 1  # every filesystem right of ABI 5 and later

    class Ruleset(ctypes.Structure):
        _fields_ = [("fs", ctypes.c_uint64), ("net", ctypes.c_uint64), ("scoped", ctypes.c_uint64)]

    class PathBeneath(ctypes.Structure):
        _pack_ = 1
        _fields_ = [("allowed_access", ctypes.c_uint64), ("parent_fd", ctypes.c_int32)]

    attributes = Ruleset(handled, 0, SCOPE_ABSTRACT_UNIX_SOCKET | SCOPE_SIGNAL)
    ruleset = libc.syscall(444, ctypes.byref(attributes), ctypes.sizeof(attributes), 0)
    if ruleset < 0:
        raise RuntimeError("Cannot create Landlock ruleset")

    def allow(path, directory_rights, file_rights):
        descriptor = os.open(path, os.O_PATH | os.O_CLOEXEC)
        rights = directory_rights if os.path.isdir(path) else file_rights
        try:
            if libc.syscall(445, ruleset, 1, ctypes.byref(PathBeneath(rights, descriptor)), 0) != 0:
                raise RuntimeError("Cannot add Landlock rule: " + path)
        finally:
            os.close(descriptor)

    hidden = {path for path in rules["hide"] if os.path.exists(path)}
    for path in _readable(rules["read"], hidden):
        allow(path, EXECUTE | READ_FILE | READ_DIR, EXECUTE | READ_FILE)
    # Python's import system lists the directories on the way down to a hidden path (the
    # standard library above site-packages); listing them shows names, not contents.
    for path in hidden:
        parent = os.path.dirname(path)
        while any(parent == root or parent.startswith(root + "/") for root in rules["read"]):
            allow(parent, READ_DIR, READ_FILE)
            parent = os.path.dirname(parent)
    for path in rules["devices"]:
        if os.path.exists(path):
            allow(path, READ_FILE | WRITE_FILE | TRUNCATE | IOCTL_DEV | READ_DIR,
                  READ_FILE | WRITE_FILE | TRUNCATE | IOCTL_DEV)
    for path in rules["write"]:
        allow(path, handled, EXECUTE | READ_FILE | WRITE_FILE | TRUNCATE | IOCTL_DEV)
    if libc.prctl(38, 1, 0, 0, 0) != 0 or libc.syscall(446, ruleset, 0) != 0:  # NO_NEW_PRIVS, restrict_self
        raise RuntimeError("Cannot seal the capsule sandbox")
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
    with open(sys.argv[1], encoding="utf-8") as handle:
        rules = json.load(handle)
    seal(rules)
    os.execv(sys.argv[2], sys.argv[2:])


if __name__ == "__main__":
    main()
