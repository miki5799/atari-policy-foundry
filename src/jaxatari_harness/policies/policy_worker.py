"""Private JSONL worker for policy_process; run only behind its OS sandbox.

A trusted argv contract selects Policy()/integer actions or the richer
make_policy()/Policy()/action-name interface. Both optionally define reset().
The observation contains objects and episode_step only.
No simulator, episode seed, clone handle or evaluation metadata is transferred.
"""
import contextlib
import ctypes
import inspect
import json
import resource
import sys


def main():
    # Only this trusted bootstrap executes before Seatbelt is installed. The
    # profile arrives as an argv value, before any submitted source is read.
    # Homebrew Python needs directory access during startup that no submitted
    # policy should receive, so enforce the boundary after trusted imports.
    library = ctypes.CDLL("/usr/lib/libsandbox.dylib")
    library.sandbox_init.argtypes = [ctypes.c_char_p, ctypes.c_uint64,
                                    ctypes.POINTER(ctypes.c_char_p)]
    library.sandbox_init.restype = ctypes.c_int
    error = ctypes.c_char_p()
    profile = sys.argv[1].encode()
    policy_contract = sys.argv[2]
    if policy_contract not in ("single-file", "python-bundle"):
        raise ValueError("Invalid policy contract")
    if library.sandbox_init(profile, 0, ctypes.byref(error)) != 0:
        raise RuntimeError("Cannot seal worker process permissions")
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
            if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss > 512 * 1024**2:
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
                    if policy_contract == "python-bundle" and callable(namespace.get("make_policy")):
                        factory = namespace["make_policy"]
                    if not callable(factory):
                        message = ("A callable Policy() is required" if policy_contract == "single-file"
                                   else "A callable make_policy() or Policy() is required")
                        raise TypeError(message)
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
                    if policy_contract == "python-bundle" and isinstance(action, str):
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
