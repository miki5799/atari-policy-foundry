"""Flood-fill the town: no wall objects are reported, so the maze is probed.

The car slides on to the next junction before it turns, so a direction is held
until the position stops changing and *every* position it passes through is
recorded -- taking only the endpoint of a fixed two-decision hold misses most
of the maze, and the gaps read as walls to anything that carries the map.
"""
import json
from collections import deque
from arcade.probes import Probe

MOVES = ("UP", "DOWN", "LEFT", "RIGHT")
SEEDS = (0, 1, 2)
HOLD = 26


def sweep(seed):
    with Probe("bankheist", seed=seed, sticky=0.0) as p:
        p.wait_for_control()
        start = p.player()
        key0 = (start.x, start.y)
        lives0 = p.env.telemetry().lives
        snaps = {key0: p.env.clone_state()}
        free = {key0}
        frontier = {key0}
        q = deque([key0])
        while q:
            cell = q.popleft()
            for action in MOVES:
                p.restore(snaps[cell])
                seen_here = []
                last = cell
                for _ in range(HOLD):
                    t = p.step(action)
                    pl = p.player()
                    if pl is None or t.terminated or p.env.telemetry().lives < lives0:
                        break
                    here = (pl.x, pl.y)
                    if here == last:
                        break
                    if abs(here[0] - last[0]) > 8:
                        break            # the x wrap
                    seen_here.append((here, p.env.clone_state()))
                    last = here
                for here, snap in seen_here:
                    free.add(here)
                    if here not in frontier:
                        frontier.add(here)
                        snaps[here] = snap
                        q.append(here)
        return free


cells = set()
for seed in SEEDS:
    s = sweep(seed)
    print(f"seed {seed}: {len(s)} cells")
    cells |= s

xs = [c[0] for c in cells]
ys = [c[1] for c in cells]
print(f"union {len(cells)} cells, x {min(xs)}..{max(xs)} y {min(ys)}..{max(ys)}")
json.dump({"cells": sorted(cells)}, open("envs/bankheist/out/town1_map.json", "w"))
grid = {(int(x) // 2 * 2, int(y) // 2 * 2): "." for x, y in cells}
lines = []
for y in range(int(min(ys)) // 2 * 2, int(max(ys)) + 1, 2):
    lines.append(f"{y:3d} " + "".join(grid.get((x, y), "#") for x in range(0, 160, 2)))
open("envs/bankheist/out/town1_map.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
