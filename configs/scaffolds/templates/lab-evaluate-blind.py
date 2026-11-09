"""Public mailbox client. Run --help for the permitted experiment commands."""
from run_conditions import STARTS, FOLDS, MAX_SELECTION_SEEDS, ROLLOUT_DECISIONS
import argparse
import hashlib
import json
from pathlib import Path
import time
import uuid

CAPSULE = Path(__file__).resolve().parent
HELD_FINISH_ENABLED = True
FINISH_PROTOCOL = "held-finish-ready-v1"


def local_path(value):
    path = (CAPSULE / value).resolve()
    if not path.is_relative_to(CAPSULE):
        raise ValueError("paths must stay inside the capsule")
    return path


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    evaluate = commands.add_parser("evaluate", help="Evaluate your policy on development seeds")
    evaluate.add_argument("--policy", default="policy.py")
    evaluate.add_argument("--fold", choices=FOLDS,
                          default="exploration")
    evaluate.add_argument("--seeds", nargs="+", type=int)
    evaluate.add_argument("--max-decisions", type=int, default=3000)
    status = commands.add_parser("status", help="Read broker status and remaining budget")
    if HELD_FINISH_ENABLED:
        commands.add_parser("finish", help="Hold this final tool call until the coordinator stops learning")
    for command in (evaluate, status):
        command.add_argument("--output", help="Also save the response to this capsule-relative file")
        command.add_argument("--verbose", action="store_true", help="Print the full JSON response instead of a concise summary")
    return parser


def request_from_args(args):
    if args.command == "status":
        return {"op": "status"}
    if args.command == "evaluate":
        if args.fold == "exploration":
            if not args.seeds or not 1 <= len(args.seeds) <= MAX_SELECTION_SEEDS or any(s not in STARTS for s in args.seeds):
                raise ValueError("choose reusable starts declared in CONDITIONS.md")
        elif args.seeds:
            raise ValueError("protected folds choose their predeclared seeds; omit --seeds")
        if args.max_decisions < 1:
            raise ValueError("max-decisions must be positive; the broker enforces the run budget")
        source_path = local_path(args.policy)
        if not source_path.is_file() or source_path.suffix != ".py":
            raise ValueError("policy must name a Python source file inside the capsule")
        return {
            "op": "evaluate", "source": source_path.read_text(), "fold": args.fold,
            "seeds": args.seeds,
            "max_decisions": args.max_decisions,
        }
    raise ValueError("unknown command")


def exchange(request):
    request_id = uuid.uuid4().hex
    requests = CAPSULE / "mailbox" / "requests"
    responses = CAPSULE / "mailbox" / "responses"
    requests.mkdir(parents=True, exist_ok=True)
    responses.mkdir(parents=True, exist_ok=True)
    destination = requests / (request_id + ".json")
    temporary = requests / (request_id + ".tmp")
    temporary.write_text(json.dumps(request) + "\n")
    temporary.replace(destination)
    response = responses / (request_id + ".json")
    deadline = time.monotonic() + 1800
    while not response.exists():
        if time.monotonic() >= deadline:
            raise TimeoutError(
                "No response within 1800 seconds. The request may still be running; "
                "inspect its eventual response before submitting it again: " + str(response)
            )
        time.sleep(0.005)
    result = json.loads(response.read_text())
    # Remove successful transient envelopes after reading; retain failures.
    if result.get("ok"):
        destination.unlink(missing_ok=True)
        response.unlink(missing_ok=True)
    return result


def finish():
    """Send once and hold the actual tool; never return a successful response."""
    if not HELD_FINISH_ENABLED:
        raise ValueError("This capsule did not select held-finish-ready-v1")
    policy = CAPSULE/"policy.py"
    if policy.is_symlink() or not policy.is_file() or not 0 < policy.stat().st_size <= 200_000:
        raise ValueError("Save a regular policy.py of at most200KB before finish")
    with policy.open("rb") as stream: raw = stream.read(200_001)
    if not 0 < len(raw) <= 200_000: raise ValueError("Invalid policy.py size")
    rid = uuid.uuid4().hex
    requests, responses = CAPSULE/"mailbox/requests", CAPSULE/"mailbox/responses"
    requests.mkdir(parents=True, exist_ok=True); responses.mkdir(parents=True, exist_ok=True)
    path, temporary = requests/(rid+".json"), requests/(rid+".tmp")
    temporary.write_text(json.dumps({"op":"finish", "protocol":FINISH_PROTOCOL,
        "policy_sha256":hashlib.sha256(raw).hexdigest()})+"\n")
    temporary.replace(path)
    response = responses/(rid+".json")
    while True:
        if response.exists():
            reply = json.loads(response.read_bytes())
            raise ValueError(str(reply.get("error", "Unexpected finish response; finish was not acknowledged"))[:512])
        time.sleep(0.005)


def summarize(response):
    """Bounded public overview; use --output to retain a complete response."""
    if not response.get("ok"):
        return {"ok": False, "error": str(response.get("error", "request failed"))[:512]}
    result = response["result"]
    summary = {"ok": True}
    budget = result.get("budget", result)
    summary["budget"] = {key: budget[key] for key in (
        "seconds_remaining", "charged_native_frames", "completed_native_frames", "native_frame_budget") if key in budget}
    if "development_folds" in budget:
        summary["budget"]["development_folds"] = budget["development_folds"]
    if "episodes" in result:
        if "scoring" in result:
            summary["scoring"] = result["scoring"]
        if "fold" in result:
            summary["fold"] = result["fold"]
        summary["episodes"] = []
        for episode in result["episodes"][:8]:
            record = {key: episode[key] for key in ("seed", "return", "decisions", "native_frames", "outcome",
                      "execution_status", "episode_end", "scoring_eligible", "bounded_return", "scoring_errors") if key in episode}
            summary["episodes"].append(record)
    return summary


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "finish":
            finish()
            raise RuntimeError("Accepted finish must remain blocked until coordinator stop")
        request = request_from_args(args)
        output_path = local_path(args.output) if args.output else None
        response = exchange(request)
        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(json.dumps(response, separators=(",", ":"), allow_nan=False) + "\n")
        if args.verbose:
            print(json.dumps(response, indent=2, allow_nan=False))
        else:
            summary = summarize(response)
            summary["details"] = (str(args.output)[:200] if output_path else
                                  "Use --output FILE to retain the response or --verbose to print it.")
            print(json.dumps(summary, separators=(",", ":"), allow_nan=False))
        if not response.get("ok"):
            raise SystemExit(1)
    except (ValueError, OSError, TimeoutError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
