"""Public mailbox client. Run --help for the permitted experiment commands."""
from run_conditions import STARTS, FOLDS, MAX_SELECTION_SEEDS, ROLLOUT_DECISIONS
import argparse
import json
from pathlib import Path
import time
import uuid

CAPSULE = Path(__file__).resolve().parent
STOP_ROOT_FIELDS = {
    "decision", "reason", "unresolved_high_value_uncertainties", "candidate_experiments",
}
STOP_EXPERIMENT_FIELDS = {
    "experiment", "estimated_native_frames", "expected_information", "reason_not_run",
}


def local_path(value):
    path = (CAPSULE / value).resolve()
    if not path.is_relative_to(CAPSULE):
        raise ValueError("paths must stay inside the capsule")
    return path


def validate_stop_certificate(path):
    """Preflight the exact early-stop contract before the learner exits."""
    try:
        certificate = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError):
        raise ValueError("early voluntary stop requires a valid STOP.json") from None
    if not isinstance(certificate, dict) or not STOP_ROOT_FIELDS.issubset(certificate):
        raise ValueError("STOP.json requires fields: " + ", ".join(sorted(STOP_ROOT_FIELDS)))
    if (certificate["decision"] != "stop" or not isinstance(certificate["reason"], str)
            or len(certificate["reason"].strip()) < 80):
        raise ValueError("STOP.json must explicitly justify the stop in at least 80 characters")
    uncertainties = certificate["unresolved_high_value_uncertainties"]
    experiments = certificate["candidate_experiments"]
    if (not isinstance(uncertainties, list)
            or any(not isinstance(item, str) or not item.strip() for item in uncertainties)
            or not isinstance(experiments, list)):
        raise ValueError("STOP.json uncertainties and experiments must be structured lists")
    for experiment in experiments:
        if not isinstance(experiment, dict) or not STOP_EXPERIMENT_FIELDS.issubset(experiment):
            raise ValueError("each candidate experiment requires fields: "
                             + ", ".join(sorted(STOP_EXPERIMENT_FIELDS)))
        if (not isinstance(experiment["experiment"], str) or not experiment["experiment"].strip()
                or type(experiment["estimated_native_frames"]) is not int
                or experiment["estimated_native_frames"] < 0
                or not isinstance(experiment["expected_information"], str)
                or not experiment["expected_information"].strip()
                or not isinstance(experiment["reason_not_run"], str)
                or not experiment["reason_not_run"].strip()):
            raise ValueError("invalid STOP.json candidate experiment")
    return certificate


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    evaluate = commands.add_parser("evaluate", help="Evaluate your policy on development seeds")
    evaluate.add_argument("--policy", default="policy.py")
    evaluate.add_argument("--fold", choices=FOLDS,
                          default="exploration")
    evaluate.add_argument("--seeds", nargs="+", type=int)
    evaluate.add_argument("--max-decisions", type=int, default=3000)
    probe = commands.add_parser("probe", help="Replay action branches from an opaque checkpoint")
    probe.add_argument("--checkpoint", required=True)
    probe.add_argument("--actions", required=True, help="JSON list of action sequences")
    status = commands.add_parser("status", help="Read broker status and remaining budget")
    stop = commands.add_parser("validate-stop", help="Validate STOP.json locally before exiting")
    stop.add_argument("--certificate", default="STOP.json")
    stop.add_argument("--verbose", action="store_true")
    for command in (evaluate, probe, status):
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
            "op": "evaluate", "source": source_path.read_bytes().decode("utf-8"), "fold": args.fold,
            "seeds": args.seeds,
            "max_decisions": args.max_decisions,
        }
    actions = json.loads(args.actions)
    if not isinstance(actions, list) or not actions:
        raise ValueError("actions must be a nonempty list of action sequences")
    for sequence in actions:
        if not isinstance(sequence, list) or not 1 <= len(sequence) <= 256:
            raise ValueError("each action sequence must contain 1..256 actions")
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
        time.sleep(0.005)
    result = json.loads(response.read_text())
    # Fine-grained v3 sessions can issue hundreds of thousands of RPCs. Their
    # public trajectories live in the broker history store; successful transient
    # envelopes need not create two permanent files per step. Retain failures.
    if result.get("ok"):
        destination.unlink(missing_ok=True)
        response.unlink(missing_ok=True)
    return result


def summarize(response):
    """Bounded public overview; use --output to retain a complete response."""
    if not response.get("ok"):
        return {"ok": False, "error": str(response.get("error", "request failed"))[:512]}
    result = response["result"]
    summary = {"ok": True}
    budget_keys = ("seconds_remaining", "charged_native_frames", "completed_native_frames", "native_frame_budget")
    budget = result.get("budget")
    if budget is None and any(key in result for key in budget_keys):
        budget = result
    if budget is not None:
        summary["budget"] = {key: budget[key] for key in budget_keys if key in budget}
        if "development_folds" in budget:
            summary["budget"]["development_folds"] = budget["development_folds"]
    if "episodes" in result:
        if "fold" in result:
            summary["fold"] = result["fold"]
        summary["episodes"] = []
        for episode in result["episodes"][:8]:
            record = {key: episode[key] for key in (
                "seed", "return", "decisions", "outcome", "history", "start_noops",
                "startup_native_frames") if key in episode}
            summary["episodes"].append(record)
    if "branches" in result:
        summary["branches"] = [{"decisions": len(branch), "return": sum(row["reward"] for row in branch),
                                "terminated": bool(branch and branch[-1]["terminated"]),
                                "truncated": bool(branch and branch[-1]["truncated"])}
                               for branch in result["branches"][:8]]
    for key in ("valid", "decision", "candidate_experiments"):
        if key in result:
            summary[key] = result[key]
    return summary


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "validate-stop":
            certificate = validate_stop_certificate(local_path(args.certificate))
            response = {"ok": True, "result": {
                "valid": True,
                "decision": certificate["decision"],
                "candidate_experiments": len(certificate["candidate_experiments"]),
            }}
            print(json.dumps(response if args.verbose else summarize(response),
                             indent=2 if args.verbose else None,
                             separators=None if args.verbose else (",", ":"), allow_nan=False))
            return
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
                                  "Use --output FILE to retain the response or --verbose to print it; public histories remain available through environment.py.")
            print(json.dumps(summary, separators=(",", ":"), allow_nan=False))
        if not response.get("ok"):
            raise SystemExit(1)
    except (ValueError, OSError, TimeoutError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
