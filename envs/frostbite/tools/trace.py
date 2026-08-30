"""Run an artifact and print the frames around each death.

`arcade.forensics` reports where a death happened; this prints what the policy
was looking at while it got there, which is what actually names the mechanism.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from arcade.life import DeathWatch, locate_impact
from arcade.measure import load_policy
from arcade.object_env import ArtifactEnvironment


def run(policy_path: str, seed: int, *, max_steps: int = 200_000):
    module, factory = load_policy(policy_path)
    policy = factory()
    explain = getattr(policy, "explain", None)
    rows = []
    watch = DeathWatch()
    history = []
    deaths = []
    with ArtifactEnvironment("frostbite", seed=seed) as env:
        observation = env.reset(seed=seed)
        watch.reset(env.telemetry())
        policy.reset()
        for step in range(1, max_steps + 1):
            action = policy.act(observation)
            history.append((step, observation))
            rows.append(
                {
                    "step": step,
                    "action": action,
                    "explain": dict(explain()) if explain else {},
                    "observation": observation,
                    "lives": env.telemetry().lives,
                }
            )
            transition = env.step(action)
            rows[-1]["reward"] = transition.reward
            if watch.update(env.telemetry()):
                impact = locate_impact(history, len(history) - 1)
                deaths.append((impact.index, impact.trustworthy))
            observation = transition.observation
            if transition.done:
                break
    return rows, deaths


def render(row, *, show=("FloatingBlock", "Bird", "Crab", "Clam", "GreenFish", "Bear", "House", "Door")):
    observation = row["observation"]
    p = observation.first("Player")
    parts = []
    for category in show:
        items = [o for o in observation.of(category)]
        if not items:
            continue
        if category == "FloatingBlock":
            by_row = {}
            for o in items:
                by_row.setdefault(o.y, []).append(int(o.x))
            parts.append(
                " ".join(f"[{int(y)}:{','.join(str(x) for x in sorted(xs))}]"
                         for y, xs in sorted(by_row.items()))
            )
        else:
            parts.append(
                category[:4] + "(" + ",".join(f"{o.x:.0f}@{o.y:.0f}" for o in items) + ")"
            )
    return (
        f"{row['step']:5d} {str(row['action']):>10} "
        f"P={(p.x, p.y) if p else None} L={row['lives']} "
        f"r={row['reward']:+.0f} {row['explain']} " + " ".join(parts)
    )


def main() -> None:
    policy_path = sys.argv[1]
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    which = sys.argv[3] if len(sys.argv) > 3 else "all"
    before = int(sys.argv[4]) if len(sys.argv) > 4 else 40
    rows, deaths = run(policy_path, seed)
    print(f"seed {seed}: {len(rows)} steps, {len(deaths)} deaths, "
          f"return {sum(r['reward'] for r in rows):.0f}")
    targets = range(len(deaths)) if which == "all" else [int(which)]
    for index in targets:
        at, trustworthy = deaths[index]
        print(f"--- death {index} at index {at} trustworthy={trustworthy}")
        for row in rows[max(0, at - before): at + 3]:
            print(render(row))


if __name__ == "__main__":
    main()
