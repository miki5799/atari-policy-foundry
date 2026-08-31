"""Flood-fill the level-1 hall.  No wall objects are reported, so the map has to
be probed: walls are static, hallmonsters kill but do not block.

A death freezes the player, and a frozen player reads as a wall in every
direction, so the free set is unioned over several seeds -- the deaths land in
different places and the union keeps only the real walls.
"""
import json
from collections import deque
from arcade.probes import Probe

MOVES = {"UP": (0, -2), "DOWN": (0, 2), "LEFT": (-1, 0), "RIGHT": (1, 0)}
SEEDS = (0, 1, 2, 3)


def sweep(seed):
    with Probe("venture", seed=seed, sticky=0.0) as p:
        p.wait_for_control()
        start = p.player()
        key0 = (start.x, start.y)
        lives0 = p.env.telemetry().lives
        snaps = {key0: p.env.clone_state()}
        seen = {key0}
        transitions = {}
        q = deque([key0])
        while q:
            cell = q.popleft()
            for action in MOVES:
                p.restore(snaps[cell])
                p.step(action)
                t = p.step(action)   # the first decision in a direction moves nothing
                pl = p.player()
                if pl is None or t.terminated:
                    continue
                cats = {o.category for o in t.observation.objects if not o.hud}
                if cats - {"Player", "Hallmonsters"}:
                    transitions.setdefault(cell, {})[action] = (sorted(cats), (pl.x, pl.y))
                    continue
                if p.env.telemetry().lives < lives0:
                    continue
                new = (pl.x, pl.y)
                if new == cell or new in seen:
                    continue
                seen.add(new)
                snaps[new] = p.env.clone_state()
                q.append(new)
        return seen, transitions


cells, doors = set(), {}
for seed in SEEDS:
    s, t = sweep(seed)
    print(f"seed {seed}: {len(s)} cells, {len(t)} door cells")
    cells |= s
    doors.update(t)

xs = [c[0] for c in cells]
ys = [c[1] for c in cells]
print(f"union: {len(cells)} cells, x {min(xs)}..{max(xs)} y {min(ys)}..{max(ys)}, {len(doors)} door cells")
json.dump({"cells": sorted(cells), "transitions": {str(k): v for k, v in doors.items()}},
          open("envs/venture/out/hall_map.json", "w"))
grid = {c: "." for c in cells}
for c in doors:
    grid[c] = "D"
lines = [f"y {min(ys):.0f}..{max(ys):.0f} step 2"]
for y in range(int(min(ys)), int(max(ys)) + 1, 2):
    lines.append(f"{y:3d} " + "".join(grid.get((float(x), float(y)), "#") for x in range(160)))
open("envs/venture/out/hall_map.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
