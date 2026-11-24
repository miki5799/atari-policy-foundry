"""One public Python and command-line client for the learning mailbox."""
import argparse
import json
from pathlib import Path
import time
from uuid import uuid4

import run_conditions
from run_conditions import OPERATIONS

POLICY_FORMAT = getattr(run_conditions, "POLICY_FORMAT", "python-bundle")


CAPSULE = Path(__file__).resolve().parent


def local_path(value):
    path = (CAPSULE / value).resolve()
    if not path.is_relative_to(CAPSULE):
        raise ValueError("paths must stay inside the capsule")
    return path


def request(method=None, *, op="experiment", **fields):
    if method not in OPERATIONS.get(op, ()):
        raise ValueError("operation unavailable in this run")
    payload = dict(op=op, **fields)
    if method is not None:
        payload["method"] = method
    mailbox = CAPSULE / "mailbox"
    name = uuid4().hex + ".json"
    destination = mailbox / "requests" / name
    response = mailbox / "responses" / name
    temporary = destination.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, allow_nan=False))
    temporary.replace(destination)
    deadline = time.monotonic() + 1800
    while not response.exists():
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Request may still be running. Check {response} before submitting again.")
        time.sleep(.005)
    reply = json.loads(response.read_text())
    if not reply["ok"]:
        raise RuntimeError(reply["error"])
    destination.unlink(missing_ok=True)
    response.unlink(missing_ok=True)
    return reply["result"]


def status():
    return request(op="status")


def test(policy=None, *, train=None, validation=False, fresh=None, decisions=None, workers=None):
    """Choose fixed Train starts, a protected Validation panel, or a fresh count."""
    if sum((train is not None, validation, fresh is not None)) != 1:
        raise ValueError("choose Train IDs, Train all, Validation, or a fresh episode count")
    from policy_bundle import pack_policy
    if policy is None:
        policy = "policy.py" if POLICY_FORMAT == "single-file" else ("policy" if (CAPSULE / "policy").is_dir() else "policy.py")
    target = local_path(policy)
    if POLICY_FORMAT == "single-file" and (target.is_dir() or not target.is_file()):
        raise ValueError("single-file policy contract requires a single Python file")
    fields = {"source": pack_policy(target),
              "fold": "fresh" if fresh is not None else "validation" if validation else "train"}
    if fresh is not None:
        fields["episodes"] = fresh
    if train is not None:
        fields["seeds"] = train if train == "all" else list(train)
    if decisions is not None:
        fields["max_decisions"] = decisions
    if workers is not None:
        fields["workers"] = workers
    if "evaluation" in OPERATIONS:
        return request("submit", op="evaluation", **fields)
    return request(op="evaluate", **fields)


def job_result(job):
    return request("result", op="evaluation", job=job)


def cancel(job):
    return request("cancel", op="evaluation", job=job)


def finish():
    return request(op="finish")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status")
    commands.add_parser("finish")
    test_parser = commands.add_parser("test")
    test_parser.add_argument("--policy")
    starts = test_parser.add_mutually_exclusive_group(required=True)
    starts.add_argument("--train", nargs="+")
    starts.add_argument("--validation", action="store_true")
    starts.add_argument("--fresh", type=int)
    test_parser.add_argument("--decisions", type=int)
    test_parser.add_argument("--workers", type=int)
    if "evaluation" in OPERATIONS:
        for name in ("result", "cancel"):
            commands.add_parser(name).add_argument("job")
    commands.add_parser("rpc").add_argument("request", help="JSON public request object")
    args = parser.parse_args()
    if args.command == "test":
        train = args.train
        if train is not None:
            train = "all" if train == ["all"] else [int(value) for value in train]
        result = test(args.policy, train=train, validation=args.validation, fresh=args.fresh,
                      decisions=args.decisions, workers=args.workers)
    elif args.command == "rpc":
        result = request(**json.loads(args.request))
    elif args.command in ("result", "cancel"):
        result = (job_result if args.command == "result" else cancel)(args.job)
    else:
        result = (status if args.command == "status" else finish)()
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
