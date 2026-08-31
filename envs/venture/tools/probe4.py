"""Inside the Goblin chamber: control onset, map, treasure, exits."""
import sys
sys.path.insert(0, "envs/venture/tools")
from arcade.probes import Probe
from arcade import frames
from nav import load_cells, drive
from roommap import flood, render

cells = load_cells()
DOOR, ENTER = (65.0, 151.0), "LEFT"
ROOM = {"Goblin", "Yellow_Collectable"}


def in_room(obs):
    return any(o.category in ROOM for o in obs.objects) or not any(
        o.category == "Hallmonsters" for o in obs.objects)


with Probe("venture", seed=0, sticky=0.0) as p:
    p.wait_for_control()
    assert drive(p, cells, DOOR)
    for _ in range(4):
        p.step(ENTER)
    # control onset inside the chamber
    snap = p.env.clone_state()
    onset = None
    for i in range(40):
        before = p.player()
        t = p.step("UP")
        if p.player() and (p.player().x, p.player().y) != (before.x, before.y):
            onset = i
            break
    print("chamber control onset (decisions after entry):", onset)
    p.restore(snap)
    for _ in range(16):
        p.step("NOOP")
    print("state at control:", [(o.category, o.x, o.y) for o in p.observation.objects if not o.hud])
    cells2, exits, rewards = flood(p, in_room=in_room)
    print(f"chamber cells={len(cells2)} exits={len(exits)} rewarded moves={len(rewards)}")
    for k, v in list(rewards.items())[:10]:
        print("   reward", k, v)
    import collections
    g = collections.defaultdict(list)
    for (cell, a), dest in exits.items():
        g[(a, dest)].append(cell)
    for k, v in g.items():
        xs = [c[0] for c in v]; ys = [c[1] for c in v]
        print(f"   exit via {k[0]:5s} -> hall {k[1]} from x {min(xs)}..{max(xs)} y {min(ys)}..{max(ys)} (n={len(v)})")
    marks = [(c, "$") for (c, a) in rewards] + [(c, "E") for (c, a) in exits]
    print(render(cells2, marks))
