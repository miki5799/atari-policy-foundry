"""Public mailbox client. Run --help for the permitted experiment commands."""
import argparse
import json
from pathlib import Path
import time
import uuid

CAPSULE = Path(__file__).resolve().parent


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
    evaluate.add_argument("--seeds", nargs="+", type=int, required=True)
    evaluate.add_argument("--max-decisions", type=int, default=3000)
    evaluate.add_argument("--trace-stride", type=int, default=25)
    evaluate.add_argument("--checkpoint-stride", type=int, default=50,
                          help="Checkpoint spacing in decisions, 1..50 (default: 50)")
    evaluate.add_argument("--event-retention", choices=("first", "latest"), default="first",
                          help="Retain first or latest eight reward/terminal windows (default: first)")
    probe = commands.add_parser("probe", help="Replay action branches from an opaque checkpoint")
    probe.add_argument("--checkpoint", required=True)
    probe.add_argument("--actions", required=True, help="JSON list of action sequences")
    status = commands.add_parser("status", help="Read broker status and remaining budget")
    for command in (evaluate, probe, status):
        command.add_argument("--output", help="Also save the response to this capsule-relative file")
        command.add_argument("--verbose", action="store_true", help="Print the full JSON response instead of a concise summary")
    return parser


def request_from_args(args):
    if args.command == "status":
        return {"op": "status"}
    if args.command == "evaluate":
        if not 1 <= len(args.seeds) <= 2 or any(s not in range(8) for s in args.seeds):
            raise ValueError("choose one or two development seeds from 0..7")
        if not 1 <= args.max_decisions <= 27000:
            raise ValueError("max-decisions must be 1..27000")
        if args.trace_stride < 1:
            raise ValueError("trace-stride must be positive")
        if not 1 <= args.checkpoint_stride <= 50:
            raise ValueError("checkpoint-stride must be 1..50")
        source_path = local_path(args.policy)
        if not source_path.is_file() or source_path.suffix != ".py":
            raise ValueError("policy must name a Python source file inside the capsule")
        return {
            "op": "evaluate", "source": source_path.read_text(), "seeds": args.seeds,
            "max_decisions": args.max_decisions, "trace_stride": args.trace_stride,
            "checkpoint_stride": args.checkpoint_stride, "event_retention": args.event_retention,
        }
    actions = json.loads(args.actions)
    if not isinstance(actions, list) or not actions:
        raise ValueError("actions must be a nonempty list of action sequences")
    for sequence in actions:
        if not isinstance(sequence, list) or not 1 <= len(sequence) <= 128:
            raise ValueError("each action sequence must contain 1..128 actions")
        if any(type(action) is not int or not 0 <= action < 18 for action in sequence):
            raise ValueError("each action must be an integer 0..17")
    if not args.checkpoint:
        raise ValueError("checkpoint must be a nonempty opaque ID")
    return {"op": "probe", "checkpoint": args.checkpoint, "actions": actions}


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
        time.sleep(0.2)
    return json.loads(response.read_text())


def summarize(response):
    """Bounded public overview; full traces stay in the mailbox/output artifact."""
    if not response.get("ok"):
        return {"ok": False, "error": str(response.get("error", "request failed"))[:512]}
    result = response["result"]
    summary = {"ok": True}
    budget = result.get("budget", result)
    summary["budget"] = {key: budget[key] for key in (
        "seconds_remaining", "charged_native_frames", "completed_native_frames", "native_frame_budget") if key in budget}
    if "episodes" in result:
        summary["episodes"] = []
        for episode in result["episodes"][:2]:
            record = {key: episode[key] for key in ("seed", "return", "decisions", "outcome")}
            record.update(trace_rows=len(episode["trace"]),
                          death_decisions=[item["decision"] for item in episode["death_counterexamples"][:8]],
                          event_decisions=[item["decision"] for item in episode["event_counterexamples"][:8]],
                          recent_checkpoints=episode["recent_checkpoints"][-4:])
            summary["episodes"].append(record)
    if "branches" in result:
        summary["branches"] = [{"decisions": len(branch), "return": sum(row["reward"] for row in branch),
                                "terminated": bool(branch and branch[-1]["terminated"]),
                                "truncated": bool(branch and branch[-1]["truncated"])}
                               for branch in result["branches"][:8]]
    return summary


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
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
                                  "Full JSON in mailbox/responses; use --output FILE to save a named copy or --verbose to print it.")
            print(json.dumps(summary, separators=(",", ":"), allow_nan=False))
        if not response.get("ok"):
            raise SystemExit(1)
    except (ValueError, OSError, TimeoutError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
