"""What the policy was doing, over time, compressed to the changes.

Aggregates hide the failure that costs the most early on: not death, but the
policy getting *stuck* -- oscillating outside a door, pressing into a wall,
re-deciding the same thing forever.  Two completed runs each hit several of
these, and each said afterwards that they were instantly legible in a timeline
and invisible in every summary.

    python -m arcade.timeline --game G --policy P --seed 0

Prints one line per change of mode (from the policy's `explain()`, if it has
one) or of movement state, and flags every stretch where the player did not
move.  Reads only what a policy could see, plus the life counter.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from arcade.life import DeathWatch
from arcade.measure import load_policy
from arcade.object_env import ArtifactEnvironment

STUCK = 25          # decisions before a span can count as stuck
CRAWL = 0.25        # pixels per decision below which it is not going anywhere


@dataclass
class Span:
    start: int
    end: int
    mode: str
    x: float | None
    y: float | None
    moved: float
    reward: float
    deaths: int

    @property
    def steps(self) -> int:
        return self.end - self.start + 1

    @property
    def rate(self) -> float:
        return self.moved / max(1, self.steps)

    @property
    def stuck(self) -> bool:
        """Long, and going nowhere.

        Not `moved == 0`: a policy oscillating one pixel outside a door, or
        sliding along the wall it is pressing into, registers movement and is
        just as stuck. Rate is what separates travelling from thrashing.
        """
        return self.steps >= STUCK and self.rate < CRAWL

    def line(self) -> str:
        where = f"({self.x:5.0f},{self.y:5.0f})" if self.x is not None else "  (gone) "
        flag = "  <-- STUCK" if self.stuck else ""
        return (
            f"{self.start:6d} +{self.steps:<5d} {where} {self.rate:5.2f}px/dec "
            f"reward {self.reward:8.0f} deaths {self.deaths}  {self.mode}{flag}"
        )


def timeline(
    game: str, policy_path: str, seed: int, *, player: str = "Player",
    max_steps: int = 200_000,
) -> list[Span]:
    _, factory = load_policy(policy_path)
    policy = factory()
    explain = getattr(policy, "explain", None)
    spans: list[Span] = []
    watch = DeathWatch()
    with ArtifactEnvironment(game, seed=seed) as env:
        observation = env.reset(seed=seed)
        watch.reset(env.telemetry())
        policy.reset()
        current: Span | None = None
        previous = None
        for step in range(1, max_steps + 1):
            action = policy.act(observation)
            transition = env.step(action)
            died = watch.update(env.telemetry())
            here = observation.first(player)
            mode = str(dict(explain()).get("mode", action)) if explain else str(action)
            step_moved = (
                0.0 if here is None or previous is None
                else abs(here.x - previous[0]) + abs(here.y - previous[1])
            )
            if current is None or mode != current.mode:
                current = Span(step, step, mode, None if here is None else here.x,
                               None if here is None else here.y, 0.0, 0.0, 0)
                spans.append(current)
            current.end = step
            current.moved += step_moved
            current.reward += transition.reward
            current.deaths += int(died)
            previous = None if here is None else (here.x, here.y)
            observation = transition.observation
            if transition.done:
                break
    return spans


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", required=True)
    parser.add_argument("--policy", required=True)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--stuck-only", action="store_true")
    parser.add_argument("--max-steps", type=int, default=200_000)
    args = parser.parse_args()
    spans = timeline(args.game, args.policy, args.seed, max_steps=args.max_steps)
    rows = [s for s in spans if s.stuck] if args.stuck_only else spans
    for span in rows:
        print(span.line())
    stuck = [s for s in spans if s.stuck]
    wasted = sum(s.steps for s in stuck)
    total = spans[-1].end if spans else 0
    print(
        f"\n{len(spans)} spans over {total} decisions; "
        f"{len(stuck)} stuck ({wasted} decisions, "
        f"{100.0 * wasted / max(1, total):.0f}% of the episode)"
    )


if __name__ == "__main__":
    main()
