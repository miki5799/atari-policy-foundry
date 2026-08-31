"""Flood-fill one chamber, from a probe already inside it."""
from collections import deque

MOVES = {"UP": (0, -2), "DOWN": (0, 2), "LEFT": (-1, 0), "RIGHT": (1, 0)}


def flood(p, *, in_room, limit=40000):
    """`in_room(obs) -> bool`.  Returns (cells, exits, rewards)."""
    pl = p.player()
    start = (pl.x, pl.y)
    snaps = {start: p.env.clone_state()}
    seen = {start}
    exits = {}
    rewards = {}
    q = deque([start])
    steps = 0
    while q and steps < limit:
        cell = q.popleft()
        for action in MOVES:
            p.restore(snaps[cell])
            t = p.step(action)
            t = p.step(action)
            steps += 2
            pl = p.player()
            if pl is None or t.terminated:
                continue
            if t.reward:
                rewards[(cell, action)] = t.reward
            if not in_room(t.observation):
                exits[(cell, action)] = (pl.x, pl.y)
                continue
            new = (pl.x, pl.y)
            if new == cell or new not in seen and abs(new[0] - cell[0]) + abs(new[1] - cell[1]) > 6:
                continue
            if new not in seen:
                seen.add(new)
                snaps[new] = p.env.clone_state()
                q.append(new)
    return seen, exits, rewards


def render(cells, mark=()):
    xs = [c[0] for c in cells]; ys = [c[1] for c in cells]
    grid = {(x, y): "." for x, y in cells}
    for c, ch in mark:
        grid[c] = ch
    lines = [f"x {min(xs):.0f}..{max(xs):.0f}  y {min(ys):.0f}..{max(ys):.0f}"]
    for y in range(int(min(ys)), int(max(ys)) + 1, 2):
        lines.append(f"{y:3d} " + "".join(grid.get((x, y), "#") for x in range(0, 160)))
    return "\n".join(lines)
