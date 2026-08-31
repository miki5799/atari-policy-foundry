"""Run a policy across a panel, optionally under constant overrides.

Overriding module-level constants is the cheapest useful ablation in a symbolic
policy: it answers "does this rule carry weight" without editing the file.  Use
it for ablations of *structure*.  For scalar tuning, read the noise line first
-- most scalar sweeps on a 15-seed ALE panel resolve nothing.
"""

from __future__ import annotations

import argparse
import json
import tempfile

import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from arcade.games import load_game
from arcade.measure import (
    EpisodeResult, interquartile_mean, load_policy, noise_floor,
    paired_compare, run_episode,
)


def _one(job):
    game, policy_path, overrides, seed, max_steps = job
    module, factory = load_policy(policy_path)
    for name, value in (overrides or {}).items():
        if not hasattr(module, name):
            raise AttributeError(f"{policy_path} has no module constant {name!r}")
        setattr(module, name, value)
    return run_episode(game, factory(), seed, max_steps=max_steps).to_dict()


def _pinned(policy_path: str):
    """A private copy of the artifact, so editing it mid-run cannot corrupt it.

    Workers load the file when they start, not when the panel does, so a panel
    running against a file being edited silently mixes two artifacts.  A run
    lost a sweep to this.
    """
    source = Path(policy_path)
    handle = tempfile.NamedTemporaryFile(
        "w", suffix=f"_{source.name}", delete=False, encoding="utf-8"
    )
    with handle:
        handle.write(source.read_text())
    return handle.name


def run_panel(
    game: str,
    policy_path: str,
    seeds: Sequence[int],
    overrides: Mapping[str, Any] | None = None,
    *,
    workers: int = 8,
    max_steps: int = 200_000,
) -> list[EpisodeResult]:
    pinned = _pinned(policy_path)
    try:
        jobs = [(game, pinned, overrides, seed, max_steps) for seed in seeds]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            rows = list(pool.map(_one, jobs))
    finally:
        Path(pinned).unlink(missing_ok=True)
    return [
        EpisodeResult(
            seed=r["seed"], episode_return=r["return"], steps=r["steps"],
            outcome=r["outcome"], deaths=r["deaths"], counters=r["counters"],
        )
        for r in rows
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", required=True)
    parser.add_argument("--policy", required=True)
    parser.add_argument("--seeds", default="", help="default: probe + search panels")
    parser.add_argument("--grid", default="[{}]", help="JSON list of override dicts")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--max-steps", type=int, default=200_000)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    config = load_game(args.game)
    seeds = (
        [int(s) for s in args.seeds.split(",")]
        if args.seeds
        else list(config.probe_seeds) + list(config.search_seeds)
    )
    held_out = set(config.held_out_seeds)
    if held_out & set(seeds):
        raise SystemExit(
            "refusing to run held-out seeds here; use `python -m arcade.promote validate`"
        )
    grid = json.loads(args.grid)
    started = time.time()
    cells = []
    for overrides in grid:
        results = run_panel(
            args.game, args.policy, seeds, overrides,
            workers=args.workers, max_steps=args.max_steps,
        )
        returns = [r.episode_return for r in results]
        cells.append({"overrides": overrides, "results": results, "returns": returns})

    baseline = cells[0]
    for cell in cells:
        returns = cell["returns"]
        line = (
            f"IQM {interquartile_mean(returns):10.1f}  "
            f"med {statistics.median(returns):10.1f}  "
            f"min {min(returns):9.1f}  "
            f"deaths/ep {statistics.fmean([r.deaths for r in cell['results']]):5.1f}  "
            f"{cell['overrides']}"
        )
        if cell is not baseline:
            pair = paired_compare(baseline["results"], cell["results"])
            line += (
                f"\n      paired vs first cell: mean {pair['mean_diff']:+.0f} "
                f"wins {pair['wins']}/{len(pair['seeds'])} -> {pair['verdict']}"
            )
        print(line)
    print(f"noise: {noise_floor(baseline['returns'])}")
    print(f"wall {time.time() - started:.1f}s over {len(seeds)} seeds/cell")

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(
            [
                {
                    "overrides": c["overrides"],
                    "episodes": [r.to_dict() for r in c["results"]],
                }
                for c in cells
            ],
            indent=1,
        ) + "\n")


if __name__ == "__main__":
    main()
