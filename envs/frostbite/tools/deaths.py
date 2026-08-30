"""Death attribution for Frostbite, which freezes the world but not the player.

`arcade.life.locate_impact` walks back from the life counter over frames where
the player sprite is absent and then over frames where it is frozen.  A
Frostbite drowning has neither: the sprite keeps sinking, one pixel a decision,
for about twenty decisions while every other object stands still.  The
walk-back therefore stops immediately and names a step deep inside the sinking
animation, with the ice already 20px past where the player missed it.

Anchoring on the world instead -- the last decision at which anything other
than the player moved -- lands on the jump that actually failed.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from arcade.life import DeathWatch
from arcade.measure import load_policy
from arcade.object_env import ArtifactEnvironment

PLAYER = "Player"
ROW_Y = (56.0, 82.0, 108.0, 134.0, 160.0)
HAZARDS = ("Bird", "Crab", "Clam", "Bear")


def _world(observation):
    return tuple(
        (o.category, o.x, o.y)
        for o in observation.objects
        if not o.hud and o.category != PLAYER
    )


def locate(history, death_index: int, *, max_walk: int = 60) -> int:
    """Walk back to the last decision at which the world was still moving."""
    index = death_index
    frozen = _world(history[index][1])
    steps = 0
    while index > 0 and steps < max_walk and _world(history[index - 1][1]) == frozen:
        index -= 1
        steps += 1
    return index


def classify(observation, action) -> str:
    p = observation.first(PLAYER)
    if p is None:
        return "absent"
    on_row = any(abs(p.y - y) < 1.5 for y in ROW_Y)
    near = [
        (o.category, o.x - p.x, o.y - p.y)
        for o in observation.objects
        if o.category in HAZARDS and abs(o.y - p.y) < 10 and abs(o.x - p.x) < 16
    ]
    if near:
        return f"contact:{near[0][0]}:{'row' if on_row else 'air'}"
    if not on_row:
        return "drown:air"
    return "drown:row" if p.y > 60 else "shore"


def run(policy_path: str, seed: int, *, max_steps: int = 200_000):
    module, factory = load_policy(policy_path)
    policy = factory()
    explain = getattr(policy, "explain", None)
    history, actions, modes = [], [], []
    watch = DeathWatch()
    impacts = []
    igloos = 0
    episode_return = 0.0
    with ArtifactEnvironment("frostbite", seed=seed) as env:
        observation = env.reset(seed=seed)
        watch.reset(env.telemetry())
        policy.reset()
        had_door = False
        for step in range(1, max_steps + 1):
            action = policy.act(observation)
            history.append((step, observation))
            actions.append(action)
            modes.append(dict(explain()) if explain else {})
            transition = env.step(action)
            episode_return += transition.reward
            door = observation.first("Door") is not None
            if had_door and not door:
                igloos += 1
            had_door = door
            if watch.update(env.telemetry()):
                impacts.append(locate(history, len(history) - 1))
            observation = transition.observation
            if transition.done:
                break
    return {
        "seed": seed,
        "return": episode_return,
        "steps": step,
        "igloos": igloos,
        "deaths": [
            {
                "index": i,
                "step": history[i][0],
                "kind": classify(history[i][1], actions[i]),
                "mode": modes[i].get("mode"),
                "player": history[i][1].first(PLAYER),
            }
            for i in impacts
        ],
        "history": history,
        "actions": actions,
        "modes": modes,
    }


def main() -> None:
    policy_path = sys.argv[1]
    seeds = [int(s) for s in (sys.argv[2] if len(sys.argv) > 2 else "0,1,2,3,4").split(",")]
    kinds, by_mode = Counter(), Counter()
    for seed in seeds:
        report = run(policy_path, seed)
        print(
            f"seed {seed:4d} return {report['return']:8.0f} steps {report['steps']:6d} "
            f"igloos {report['igloos']:2d} deaths {len(report['deaths'])}"
        )
        for d in report["deaths"]:
            p = d["player"]
            print(f"    step {d['step']:6d} {d['kind']:22s} mode={d['mode']:8s} "
                  f"P={(p.x, p.y) if p else None}")
            kinds[d["kind"]] += 1
            by_mode[str(d["mode"])] += 1
    print("kinds:", dict(kinds))
    print("modes:", dict(by_mode))


if __name__ == "__main__":
    main()
