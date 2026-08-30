"""Freeze-and-validate discipline for held-out results.

The counterexample loop is seductive: in the reference run the agent made ten
improvement commits and zero held-out runs, and finished with no primary result
at all.  So held-out evaluation is a gated command rather than a convention.

    python -m arcade.promote freeze   --game G --policy P --name N
    python -m arcade.promote validate --game G --policy P
    python -m arcade.promote rotate   --game G
    python -m arcade.promote status   --game G

`validate` refuses unless the artifact byte-for-byte matches a freeze record,
and it burns the panel afterwards.  A burnt panel can never be reported as
untouched again; rotate to a fresh one instead.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from arcade.audit import audit
from arcade.games import env_dir, load_game
from arcade.measure import evaluate

ROOT = Path(__file__).resolve().parent.parent


def frozen_dir(game: str) -> Path:
    """Freeze records and burnt-panel state live with the environment.

    Burn state is therefore both per-environment and, because runs are
    branches, per-run: each run gets one honest shot at the panel.  Across
    runs the same seeds do accumulate selection pressure, which is what
    `rotate` is for.
    """
    return env_dir(game) / "frozen"


def state_path(game: str) -> Path:
    return frozen_dir(game) / "panels.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_commit() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
            text=True, check=True,
        ).stdout.strip()
    except Exception:
        return "unknown"


def load_state(game: str) -> dict:
    path = state_path(game)
    return json.loads(path.read_text()) if path.exists() else {}


def save_state(game: str, state: dict) -> None:
    frozen_dir(game).mkdir(parents=True, exist_ok=True)
    state_path(game).write_text(json.dumps(state, indent=2) + "\n")


def cmd_freeze(args) -> None:
    policy = Path(args.policy)
    violations = audit(policy)
    if violations:
        raise SystemExit("artifact audit failed:\n" + "\n".join(violations))
    frozen = frozen_dir(args.game)
    frozen.mkdir(parents=True, exist_ok=True)
    record = {
        "name": args.name,
        "game": args.game,
        "policy": str(policy),
        "sha256": digest(policy),
        "git_commit": git_commit(),
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    (frozen / f"{args.name}.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"froze {policy} as {args.name} ({record['sha256'][:12]})")


def cmd_validate(args) -> None:
    policy = Path(args.policy)
    current = digest(policy)
    matches = [
        json.loads(p.read_text())
        for p in frozen_dir(args.game).glob("*.json")
        if p.name != "panels.json"
    ]
    matched = [r for r in matches if r["sha256"] == current and r["game"] == args.game]
    if not matched:
        raise SystemExit(
            f"{policy} is not frozen for {args.game}.\n"
            "Held-out evaluation runs against a frozen artifact only. Run:\n"
            f"  python -m arcade.promote freeze --game {args.game} "
            f"--policy {policy} --name <name>"
        )
    record = matched[0]
    config = load_game(args.game)
    state = load_state(args.game)
    panel_key = f"{args.game}:held_out:{','.join(map(str, config.held_out_seeds))}"
    burnt = state.get(panel_key)
    if burnt and not args.reuse:
        raise SystemExit(
            f"this held-out panel was already used by {burnt['artifact']} on "
            f"{burnt['at']}.\nIt can no longer be reported as untouched. Run:\n"
            f"  python -m arcade.promote rotate --game {args.game}"
        )
    result = evaluate(
        args.game, policy, list(config.held_out_seeds), "held_out",
        max_steps=args.max_steps,
    )
    out = env_dir(args.game) / "out" / f"held_out_{record['name']}.summary.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result | {"artifact": record}, indent=2) + "\n")
    state[panel_key] = {
        "artifact": record["name"],
        "sha256": record["sha256"],
        "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "result": out.name,
    }
    save_state(args.game, state)
    summary = result["return"]
    print(json.dumps({
        "artifact": record["name"],
        "median": summary["median"], "iqm": summary["iqm"],
        "min": summary["min"], "max": summary["max"],
        "deaths_per_episode": result["deaths_per_episode"],
        "outcomes": result["outcomes"],
        "noise": result["noise"],
        "written": str(out),
    }, indent=2))
    if result["outcomes"].get("guard"):
        print("WARNING: guard-truncated episodes are censored and cannot carry "
              "a primary claim; raise --max-steps and rerun on a fresh panel.")


def cmd_rotate(args) -> None:
    path = env_dir(args.game) / "game.json"
    raw = json.loads(path.read_text())
    current = raw["seed_panels"]["held_out"]
    width = len(current)
    base = max(current) + 1
    raw["seed_panels"]["held_out"] = list(range(base, base + width))
    raw.setdefault("retired_held_out", []).append(current)
    path.write_text(json.dumps(raw, indent=2) + "\n")
    print(f"rotated {args.game} held_out -> {base}..{base + width - 1}")


def cmd_status(args) -> None:
    config = load_game(args.game)
    state = load_state(args.game)
    print(f"game            {config.name} ({config.environment_id})")
    print(f"sticky          {config.repeat_action_probability}  frameskip {config.frameskip}")
    print(f"probe seeds     {list(config.probe_seeds)}")
    print(f"search seeds    {list(config.search_seeds)}")
    print(f"held-out seeds  {list(config.held_out_seeds)}")
    key = f"{args.game}:held_out:{','.join(map(str, config.held_out_seeds))}"
    print(f"held-out state  {'BURNT by ' + state[key]['artifact'] if key in state else 'untouched'}")
    frozen = sorted(
        p.stem for p in frozen_dir(args.game).glob("*.json")
        if p.name != "panels.json"
    )
    print(f"frozen          {frozen or 'none'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("freeze", "validate", "rotate", "status"):
        p = sub.add_parser(name)
        p.add_argument("--game", required=True)
        if name in ("freeze", "validate"):
            p.add_argument("--policy", required=True)
        if name == "freeze":
            p.add_argument("--name", required=True)
        if name == "validate":
            p.add_argument("--max-steps", type=int, default=200_000)
            p.add_argument("--reuse", action="store_true",
                           help="acknowledge reporting an already-burnt panel")
    args = parser.parse_args()
    {"freeze": cmd_freeze, "validate": cmd_validate,
     "rotate": cmd_rotate, "status": cmd_status}[args.command](args)


if __name__ == "__main__":
    main()
