"""Inside a chamber: which reported object is Winky, and what does FIRE do?"""
import sys
sys.path.insert(0, "envs/venture/tools")
from arcade.probes import Probe
from arcade import frames
from nav import load_cells, drive

cells = load_cells()
DOOR, ENTER = (65.0, 151.0), "LEFT"

with Probe("venture", seed=0, sticky=0.0) as p:
    p.wait_for_control()
    start = (p.player().x, p.player().y)
    ok = drive(p, cells, DOOR, verbose=True)
    print("reached door:", ok, p.player(), "lives", p.env.telemetry().lives)
    for _ in range(4):
        p.step(ENTER)
    obs = p.observation
    print("in chamber:")
    for o in obs.objects:
        print(f"   {o.category:20s} x={o.x:6.1f} y={o.y:6.1f} w={o.width} h={o.height} hud={o.hud} val={o.value}")
    snap = p.mark("chamber")
    for a in ("NOOP", "UP", "DOWN", "LEFT", "RIGHT", "FIRE", "UPFIRE", "RIGHTFIRE"):
        p.restore(snap)
        rows = []
        rew = 0.0
        for i in range(14):
            t = p.step(a)
            rew += t.reward
            o = t.observation
            pl, sh = o.first("Player"), o.first("Shot")
            rows.append(f"P={(pl.x,pl.y) if pl else None} S={(sh.x,sh.y) if sh else None}")
        print(f"{a:10s} r={rew}")
        print("    " + " | ".join(rows[:14]))
