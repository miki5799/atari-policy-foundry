"""Command-line adapter for the public Python experiment API."""
from run_conditions import STARTS, FOLDS, MAX_SELECTION_SEEDS, ROLLOUT_DECISIONS
import argparse
import json

from environment import Environment, ExperimentError, local_path, status, submit_evaluation


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    evaluate = commands.add_parser("evaluate", help="Evaluate an immutable policy submission")
    evaluate.add_argument("--policy", default="policy.py")
    evaluate.add_argument("--seeds", nargs="+", type=int, required=True)
    evaluate.add_argument("--max-steps", type=int, default=3000)
    evaluate.add_argument("--workers", type=int, choices=(1, 2), default=2)
    probe = commands.add_parser("probe", help="Compare action sequences from a checkpoint")
    probe.add_argument("--checkpoint", required=True)
    probe.add_argument("--actions", required=True, help="JSON list of action sequences")
    state = commands.add_parser("status", help="Read budget and development seeds")
    for command in (evaluate, probe, state):
        command.add_argument("--output", help="Save the complete response inside the capsule")
        command.add_argument("--verbose", action="store_true", help="Print the complete response")
    return parser


def run(args):
    if args.command == "status":
        return status()
    if args.command == "evaluate":
        job = submit_evaluation(args.policy, seeds=args.seeds,
                                max_steps=args.max_steps, workers=args.workers)
        result = job.wait()
        return result
    from environment import action_id
    sequences = json.loads(args.actions)
    if (not isinstance(sequences, list) or not 1 <= len(sequences) <= 8
            or any(not isinstance(seq, list) or not 1 <= len(seq) <= 256 for seq in sequences)):
        raise ValueError("one to eight sequences of 1..256 actions required")
    sequences = [[action_id(action) for action in seq] for seq in sequences]
    with Environment() as env:
        branches = []
        for sequence in sequences:
            env.restore(args.checkpoint)
            branches.append(list(env.actions(sequence)))
    return {"branches": branches, "budget": status(),
            "note": "Action-only probe; policy memory is not restored."}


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
        if "development_seeds" in budget:
            summary["budget"]["development_seeds"] = budget["development_seeds"]
    if "episodes" in result:
        summary["episodes"] = []
        for episode in result["episodes"][:8]:
            record = {key: episode[key] for key in ("seed", "return", "steps", "outcome", "history") if key in episode}
            summary["episodes"].append(record)
    if "branches" in result:
        summary["branches"] = [{"steps": len(branch), "return": sum(row["reward"] for row in branch),
                                "terminated": bool(branch and branch[-1]["terminated"]),
                                "truncated": bool(branch and branch[-1]["truncated"])}
                               for branch in result["branches"][:8]]
    return summary


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        output_path = local_path(args.output) if args.output else None
        result = run(args)
        response = {"ok": result.get("status") not in ("failed", "cancelled"), "result": result}
        if not response["ok"]:
            response["error"] = "evaluation " + result["status"] + "; inspect episode results"
        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(json.dumps(response, separators=(",", ":"), allow_nan=False) + "\n")
        summary = response if args.verbose else summarize(response)
        if not args.verbose:
            summary["details"] = str(args.output)[:200] if output_path else "Use --output FILE or --verbose for complete results."
        print(json.dumps(summary, allow_nan=False, separators=(",", ":")))
        if not response["ok"]:
            raise SystemExit(1)
    except (ValueError, OSError, TimeoutError, ExperimentError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
