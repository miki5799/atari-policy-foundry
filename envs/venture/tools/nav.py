"""BFS over the probed level-1 hall map, for driving probes to a door."""
import json
from collections import deque

MOVES = {"UP": (0, -2), "DOWN": (0, 2), "LEFT": (-1, 0), "RIGHT": (1, 0)}


def load_cells(path="envs/venture/out/hall_map.json"):
    return {tuple(c) for c in json.load(open(path))["cells"]}


def path(cells, start, goal, blocked=()):
    prev = {start: None}
    q = deque([start])
    while q:
        c = q.popleft()
        if c == goal:
            out = []
            while prev[c] is not None:
                c, a = prev[c]
                out.append(a)
            return list(reversed(out))
        for a, (dx, dy) in MOVES.items():
            n = (c[0] + dx, c[1] + dy)
            if n in cells and n not in prev and (c, a) not in blocked:
                prev[n] = (c, a)
                q.append(n)
    return None


def actions_for(cells, start, goal):
    """Two decisions per move: the first in a new direction moves nothing."""
    p = path(cells, start, goal)
    if p is None:
        return None
    out = []
    for a in p:
        out += [a, a]
    return out


def unsafe(obs, pad=6):
    """Cells within `pad` of a hallmonster box.  Player box is 1x2."""
    boxes = []
    for o in obs.objects:
        if o.category == "Hallmonsters":
            boxes.append((o.x - pad, o.y - pad, o.x + o.width + pad, o.y + o.height + pad))
    return boxes


def blocked_by(boxes, cell):
    x, y = cell
    return any(x0 <= x + 1 and x <= x1 and y0 <= y + 2 and y <= y1
               for (x0, y0, x1, y1) in boxes)


def drive(p, cells, goal, *, max_steps=2000, verbose=False):
    """Closed-loop: hold each planned move until the cell actually changes.

    A single decision in a new direction moves nothing, and some cells push
    back, so an open-loop path desynchronises within a few moves.
    """
    blocked = set()
    steps = 0
    while steps < max_steps:
        pl = p.player()
        if pl is None:
            return False
        cur = (pl.x, pl.y)
        if cur == goal:
            return True
        boxes = unsafe(p.observation)
        safe = {c for c in cells if not blocked_by(boxes, c)} | {cur, goal}
        route = path(safe, cur, goal, blocked=blocked)
        if not route:
            route = path(cells, cur, goal, blocked=blocked)
        if not route:
            if verbose:
                print("   no route from", cur, "blocked", len(blocked))
            return False
        action = route[0]
        for held in range(3):
            t = p.step(action)
            steps += 1
            if t.terminated:
                return False
            np_ = p.player()
            if np_ is None:
                return False
            if (np_.x, np_.y) != cur:
                break
        else:
            blocked.add((cur, action))
            if verbose:
                print("   blocked", cur, action)
    return False
