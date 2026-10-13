"""Report learner CLI token usage for a fixed set of independent JAXAtari runs.

This reads supervisor status and Codex JSON events only. It never touches policies,
seed panels, budgets, evaluators, or learner processes.
"""
import argparse
import datetime as dt
import gzip
import json
import os
from pathlib import Path
import tempfile
import time

TERMINAL = {"completed", "completed_with_limitations", "failed", "preflight_failed", "launch_failed", "stopped", "aborted"}
USAGE_KEYS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens", "reasoning_output_tokens")


def read_json(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def event_stream(private):
    archived = private / "learner-events.jsonl.gz"
    live = private / "learner-events.jsonl"
    path = archived if archived.exists() else live
    if not path.exists():
        return None, []
    events = []
    try:
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt") as stream:
            for line in stream:
                try:
                    events.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        return str(path), []
    return str(path), events


def inspect(run):
    root = Path(run["root"])
    private = root / "private"
    status = read_json(private / "status.json") or read_json(root / "status.json") or {}
    event_path, events = event_stream(private)
    completed = [event["usage"] for event in events if event.get("type") == "turn.completed" and isinstance(event.get("usage"), dict)]
    failures = [event.get("error") or event.get("message") for event in events if event.get("type") in ("turn.failed", "error")]
    state = status.get("state", "unknown")
    result = {"run_id": run["run_id"], "model": run["model"], "reasoning_effort": run["reasoning_effort"],
              "game": run["game"], "run_state": state, "charged_native_frames": (status.get("budget") or {}).get("charged_native_frames"),
              "event_path": event_path, "usage_events": len(completed)}
    if completed:
        totals = {key: sum(int(usage.get(key, 0) or 0) for usage in completed) for key in USAGE_KEYS}
        totals["uncached_input_tokens"] = totals["input_tokens"] - totals["cached_input_tokens"]
        result.update(token_status="reported", tokens=totals,
                      note="Reasoning output tokens are included in output_tokens and are not added again.")
    elif state in TERMINAL:
        result.update(token_status="not_reported", tokens=None,
                      reason="The CLI did not emit a turn.completed usage event; no numeric token total is inferred.")
    else:
        result.update(token_status="pending", tokens=None)
    if failures:
        result["cli_errors"] = failures[-2:]
    if status.get("error"):
        result["supervisor_error"] = status["error"]
    return result


def write_atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".token-usage-", dir=path.parent)
    with os.fdopen(fd, "w") as output:
        json.dump(value, output, indent=2, ensure_ascii=False)
        output.write("\n")
        output.flush()
        os.fsync(output.fileno())
    os.replace(temporary, path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--watch", action="store_true")
    parser.add_argument("--max-seconds", type=int, default=14400)
    args = parser.parse_args()
    runs = read_json(args.manifest)
    if not isinstance(runs, list) or not runs:
        parser.error("manifest must be a nonempty JSON list")
    started = time.monotonic()
    while True:
        results = [inspect(run) for run in runs]
        report = {"schema": 1, "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                  "usage_contract": "Learner Codex CLI JSON turn.completed usage, not coordinator or diagnostic tokens.",
                  "runs": results}
        write_atomic(args.output, report)
        for run, result in zip(runs, results):
            if result["run_state"] in TERMINAL:
                write_atomic(Path(run["root"]) / "token-usage.json", result)
        if not args.watch or all(result["run_state"] in TERMINAL for result in results):
            break
        if time.monotonic() - started >= args.max_seconds:
            break
        time.sleep(20)


if __name__ == "__main__":
    main()
