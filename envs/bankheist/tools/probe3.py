"""Leave town 1 by the upper-right passage and flood-fill town 2: is it the
same maze?"""
import json
from collections import deque
from arcade.probes import Probe
from arcade.life import world_signature

MOVES = ("UP", "DOWN", "LEFT", "RIGHT")


def fill(p, hold=2, limit=40000):
    start = p.player()
    key0 = (start.x, start.y)
    lives0 = p.env.telemetry().lives
    snaps = {key0: p.env.clone_state()}
    seen = {key0}
    q = deque([key0])
    steps = 0
    while q and steps < limit:
        cell = q.popleft()
        for action in MOVES:
            p.restore(snaps[cell])
            for _ in range(hold):
                t = p.step(action)
            steps += hold
            pl = p.player()
            if pl is None or t.terminated or p.env.telemetry().lives < lives0:
                continue
            new = (pl.x, pl.y)
            if new == cell or new in seen:
                continue
            if abs(new[0] - cell[0]) + abs(new[1] - cell[1]) > 8:
                continue
            seen.add(new)
            snaps[new] = p.env.clone_state()
            q.append(new)
    return seen


with Probe("bankheist", seed=0, sticky=0.0) as p:
    p.wait_for_control()
    town1 = fill(p)
    print("town 1 cells:", len(town1))
    # get to the top row and run right until something changes
    p.restore(p.mark("x") if False else p.env.clone_state())
    p.env.reset(seed=0)
    p.observation = p.env.reset(seed=0)
    for _ in range(40):
        p.step("UP")
    for _ in range(40):
        p.step("RIGHT")
    print("after up+right:", (p.player().x, p.player().y))
    seen_scores = []
    for i in range(600):
        t = p.step("RIGHT" if i % 40 < 30 else "UP")
        s = t.observation.first("Score")
        if t.reward:
            seen_scores.append((i, t.reward))
    print("rewards while running the top row:", seen_scores[:12])
    print("now at", (p.player().x, p.player().y), "lives", p.env.telemetry().lives)
    town2 = fill(p)
    print("town 2 cells:", len(town2))
    print("same maze:", town1 == town2, "| only in 1:", len(town1 - town2),
          "| only in 2:", len(town2 - town1))
