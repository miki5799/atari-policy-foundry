"""Paired A/B of two policy files over the probe+search panel.

Return on a 15-seed Frostbite panel has a noise floor of several hundred
points, so an unpaired mean says almost nothing about a local repair.  This
runs both artifacts on the same seeds and reports the per-seed difference.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from arcade.compare import run_panel
from arcade.games import load_game
from arcade.measure import interquartile_mean, paired_compare


def main() -> None:
    baseline, candidate = sys.argv[1], sys.argv[2]
    config = load_game("frostbite")
    seeds = list(config.probe_seeds) + list(config.search_seeds)
    if len(sys.argv) > 3:
        seeds = [int(s) for s in sys.argv[3].split(",")]
    a = run_panel("frostbite", baseline, seeds, workers=8)
    b = run_panel("frostbite", candidate, seeds, workers=8)
    for name, rows in (("baseline", a), ("candidate", b)):
        values = [r.episode_return for r in rows]
        print(f"{name:9s} iqm {interquartile_mean(values):8.1f} "
              f"min {min(values):8.1f} max {max(values):8.1f} "
              f"deaths {sum(r.deaths for r in rows) / len(rows):.1f}")
    report = paired_compare(a, b)
    print(json.dumps({k: v for k, v in report.items() if k != "per_seed_diff"}, indent=2))
    print("per seed:", {s: int(d) for s, d in report["per_seed_diff"].items()})


if __name__ == "__main__":
    main()
