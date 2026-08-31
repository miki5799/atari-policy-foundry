"""FIRE at chamber entry: does an arrow appear, does it travel, does it pay?"""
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
    for _ in range(16):
        p.step("NOOP")
    snap = p.mark("entry")
    for name in ("NOOP", "FIRE", "LEFTFIRE", "UPFIRE", "DOWNFIRE", "LEFT"):
        p.restore(snap)
        rew = 0.0
        rows = []
        for i in range(22):
            t = p.step(name)
            rew += t.reward
            s = t.observation.first("Shot")
            pl = t.observation.first("Player")
            rows.append(f"{(s.x,s.y) if s else None}")
        print(f"{name:10s} r={rew} P={(p.player().x, p.player().y)}")
        print("     shot: " + " ".join(rows))
