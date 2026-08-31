"""Where can the car go, and how fast?  Hold each direction, then from a
junction hold the perpendicular one."""
from arcade.probes import Probe

with Probe("bankheist", seed=0, sticky=0.0) as p:
    p.wait_for_control()
    snap = p.mark("start")
    for a in ("RIGHT", "LEFT", "UP", "DOWN"):
        p.restore(snap)
        traj, rew = [], 0.0
        for i in range(90):
            t = p.step(a)
            rew += t.reward
            pl = p.player()
            traj.append((pl.x, pl.y) if pl else None)
        comp = []
        for pt in traj:
            if not comp or comp[-1][0] != pt:
                comp.append([pt, 1])
            else:
                comp[-1][1] += 1
        print(f"{a:6s} r={rew} " + " ".join(f"{c[0]}x{c[1]}" for c in comp[:26]))
    # drive right a while, then try vertical every few steps
    for run in (4, 8, 12, 16, 20, 24, 28, 32):
        p.restore(snap)
        for _ in range(run):
            p.step("RIGHT")
        here = (p.player().x, p.player().y)
        outs = {}
        mark = p.env.clone_state()
        for a in ("UP", "DOWN"):
            p.restore(mark)
            for _ in range(10):
                p.step(a)
            outs[a] = (p.player().x, p.player().y)
        print(f"after {run:2d} RIGHT at {here}: UP->{outs['UP']} DOWN->{outs['DOWN']}")
