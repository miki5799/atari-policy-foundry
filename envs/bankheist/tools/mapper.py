"""Flood-fill town 1: no wall objects are reported, so the maze must be probed.

The car slides on past a junction before it turns, so a move is held until the
position stops changing rather than for a fixed number of decisions.
"""
import json
from collections import deque
from arcade.probes import Probe

MOVES = ("UP", "DOWN", "LEFT", "RIGHT")
SEEDS = (0, 1, 2)


def sweep(seed, hold=2):
    with Probe("bankheist", seed=seed, sticky=0.0) as p:
        p.wait_for_control()
        start = p.player()
        key0 = (start.x, start.y)
        lives0 = p.env.telemetry().lives
        snaps = {key0: p.env.clone_state()}
        seen = {key0}
        q = deque([key0])
        while q:
            cell = q.popleft()
            for action in MOVES:
                p.restore(snaps[cell])
                for _ in range(hold):
                    t = p.step(action)
                pl = p.player()
                if pl is None or t.terminated:
                    continue
                if p.env.telemetry().lives < lives0:
                    continue
                new = (pl.x, pl.y)
                if new == cell or new in seen:
                    continue
                if abs(new[0] - cell[0]) + abs(new[1] - cell[1]) > 8:
                    continue          # a wrap or a town change, not a step
                seen.add(new)
                snaps[new] = p.env.clone_state()
                q.append(new)
        return seen


cells = set()
for seed in SEEDS:
    s = sweep(seed)
    print(f"seed {seed}: {len(s)} cells")
    cells |= s

xs = [c[0] for c in cells]
ys = [c[1] for c in cells]
print(f"union {len(cells)} cells, x {min(xs)}..{max(xs)} y {min(ys)}..{max(ys)}")
print("x parities", sorted({int(x) % 2 for x in xs}), "y parities", sorted({int(y) % 2 for y in ys}))
json.dump({"cells": sorted(cells)}, open("envs/bankheist/out/town1_map.json", "w"))
grid = {c: "." for c in cells}
lines = []
for y in range(int(min(ys)), int(max(ys)) + 1, 2):
    lines.append(f"{y:3d} " + "".join(grid.get((float(x), float(y)), "#") for x in range(0, 160, 2)))
open("envs/bankheist/out/town1_map.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
