"""What exactly happens in the first 30 decisions inside a chamber?"""
import sys
sys.path.insert(0, "envs/venture/tools")
from arcade.probes import Probe
from nav import load_cells, drive

cells = load_cells()
with Probe("venture", seed=0, sticky=0.0) as p:
    p.wait_for_control()
    assert drive(p, cells, (65.0, 151.0))
    for _ in range(4):
        p.step("LEFT")
    snap = p.env.clone_state()
    for script in ("LEFT", "NOOP13+LEFT", "NOOP20+LEFT", "UP", "NOOP13+UP"):
        p.restore(snap)
        pad = 0 if "+" not in script else int(script.split("+")[0][4:])
        move = script.split("+")[-1]
        for _ in range(pad):
            p.step("NOOP")
        out = []
        for i in range(26):
            t = p.step(move)
            pl = p.player()
            cats = "".join(sorted({o.category[0] for o in t.observation.objects if not o.hud}))
            out.append(f"{(pl.x,pl.y) if pl else None}{cats}")
        print(f"{script:14s} " + " ".join(out))
