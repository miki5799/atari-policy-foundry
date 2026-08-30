"""Scaffold a new environment and check that the substrate can actually run it.

    python -m arcade.newenv <name> --ocatari <OCAtariName> [--env-id ALE/X-v5]
    python -m arcade.newenv <name> --check

The scaffold is three files: `game.json`, `MANUAL.md` (written by hand) and a
`MECHANICS.md` from the template.  The check is the part worth having -- an
environment whose config has never been run is a config that does not work.
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from arcade.games import ENVS_DIR, available_games, env_dir, load_game
from arcade.life import DEATH_ANIMATION_SLACK, DeathWatch, locate_impact
from arcade.object_env import ProbeEnvironment

TEMPLATE = ENVS_DIR / "_template"
DEFAULT_PANELS = {
    "probe": list(range(5)),
    "search": list(range(10, 20)),
    "held_out": list(range(1000, 1020)),
}


def scaffold(name: str, ocatari: str, environment_id: str) -> Path:
    target = env_dir(name)
    if target.exists():
        raise SystemExit(f"{target} already exists")
    target.mkdir(parents=True)
    (target / "game.json").write_text(json.dumps({
        "name": name,
        "environment_id": environment_id,
        "ocatari_name": ocatari,
        "frameskip": 4,
        "repeat_action_probability": 0.25,
        "grounding": "ocatari-ram-objects-v1",
        "seed_panels": DEFAULT_PANELS,
        "notes": "Panels are frozen. Rotate held_out with `arcade.promote rotate`.",
    }, indent=2) + "\n")
    shutil.copy(TEMPLATE / "MECHANICS.md", target / "MECHANICS.md")
    shutil.copy(TEMPLATE / "JOURNAL.md", target / "JOURNAL.md")
    (target / "MANUAL.md").write_text(
        f"# {name}: manual\n\n<Paste the game's own text here. This is the only\n"
        "environment-specific input a session starts with.>\n"
    )
    for sub in ("policies", "tools", "out"):
        (target / sub).mkdir()
    return target


def check(name: str, steps: int = 400) -> None:
    """Everything that must hold before an environment is worth working in."""
    config = load_game(name)
    print(f"{config.name}: {config.environment_id} via OCAtari {config.ocatari_name}")
    print(f"  frameskip {config.frameskip}  sticky {config.repeat_action_probability}")

    with ProbeEnvironment(name, seed=0) as env:
        observation = env.reset(seed=0)
        actions = env.action_meanings
        print(f"  actions ({len(actions)}): {', '.join(actions)}")

        categories = {o.category for o in observation.objects}
        if not observation.objects:
            raise SystemExit("  FAIL: the object stream is empty at reset")
        if not any(not o.hud for o in observation.objects):
            raise SystemExit("  FAIL: every object at reset is HUD")

        rng = random.Random(0)
        reward = 0.0
        for step in range(1, steps + 1):
            transition = env.step(rng.choice(actions))
            reward += transition.reward
            categories |= {o.category for o in transition.observation.objects}
            if transition.done:
                break
        print(f"  ran {step} random steps, return {reward}")
        print(f"  categories: {', '.join(sorted(categories))}")

        measure_death_lag(name, config)

        env.reset(seed=0)
        for _ in range(60):
            env.step(rng.choice(actions))
        snapshot = env.clone_state()
        script = [rng.choice(actions) for _ in range(12)]

        def rollout():
            return [
                (t.reward, tuple((o.category, o.x, o.y) for o in t.observation.objects))
                for t in (env.step(a) for a in script)
            ]

        expected = rollout()
        env.restore_state(snapshot)
        if rollout() != expected:
            raise SystemExit("  FAIL: restore is not continuation-exact under sticky")
        print("  clone/restore is continuation-exact")
        print(f"  ram {len(env.ram())} bytes (probe surface only)")

    manual = env_dir(name) / "MANUAL.md"
    if not manual.exists() or "<Paste" in manual.read_text():
        print(f"  NOTE: {manual} is still a placeholder")
    print("  ok")


def measure_death_lag(name: str, config, *, episodes: int = 3) -> None:
    """How late is the life counter, and does the configured slack cover it?

    Every survival test in `arcade.life` runs on past the requested horizon by
    this margin.  Too small and a fatal contact hides behind the animation and
    the branch is reported as survivable -- the single most expensive way to be
    wrong about a game.
    """
    from arcade.object_env import ArtifactEnvironment

    lags: list[int] = []
    unanimated = 0
    for seed in range(episodes):
        history = []
        with ArtifactEnvironment(name, seed=seed) as env:
            observation = env.reset(seed=seed)
            watch = DeathWatch()
            watch.reset(env.telemetry())
            rng = random.Random(seed)
            actions = env.action_meanings
            for _ in range(4000):
                history.append((len(history), observation))
                transition = env.step(rng.choice(actions))
                if watch.update(env.telemetry()):
                    impact = locate_impact(history, len(history) - 1)
                    lags.append(impact.absent_frames + impact.frozen_frames)
                    unanimated += not impact.animated
                observation = transition.observation
                if transition.done:
                    break
    if not lags:
        print("  death lag: no deaths seen under random play")
        return
    slack = config.death_animation_slack or DEATH_ANIMATION_SLACK
    worst = max(lags)
    source = "game.json" if config.death_animation_slack else "default"
    print(f"  death lag: {len(lags)} deaths, animation up to {worst} decisions; "
          f"slack {slack} ({source})")
    if unanimated:
        print(f"  NOTE: {unanimated} death(s) had no animation to walk back over; "
              "those attributions are flagged untrustworthy")
    if worst >= slack:
        raise SystemExit(
            f"  FAIL: death_animation_slack {slack} does not clear an observed "
            f"{worst}-decision animation. Survival tests would report dead "
            f"branches as alive. Set death_animation_slack in {name}/game.json."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", nargs="?")
    parser.add_argument("--ocatari", help="OCAtari extractor name, e.g. Frostbite")
    parser.add_argument("--env-id", help="default: ALE/<OCAtari name>-v5")
    parser.add_argument("--check", action="store_true", help="check without scaffolding")
    parser.add_argument("--all", action="store_true", help="check every environment")
    parser.add_argument("--steps", type=int, default=400)
    args = parser.parse_args()

    if args.all:
        for name in available_games():
            check(name, args.steps)
        return
    if not args.name:
        raise SystemExit("give an environment name, or --all")
    if not args.check:
        if not args.ocatari:
            raise SystemExit("--ocatari is required when scaffolding")
        target = scaffold(
            args.name, args.ocatari, args.env_id or f"ALE/{args.ocatari}-v5"
        )
        print(f"scaffolded {target}; write its MANUAL.md, then re-run with --check")
    check(args.name, args.steps)


if __name__ == "__main__":
    main()
