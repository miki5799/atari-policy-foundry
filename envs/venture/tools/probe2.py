"""Hold each direction from the start and watch where the walls are."""
from arcade.probes import Probe
from arcade import frames

with Probe("venture", seed=0, sticky=0.0) as p:
    p.wait_for_control()
    snap = p.mark("control")
    for a in ("UP", "DOWN", "LEFT", "RIGHT"):
        p.restore(snap)
        traj = []
        newcats = set()
        rew = 0.0
        for i in range(120):
            t = p.step(a)
            rew += t.reward
            pl = p.player()
            traj.append((pl.x, pl.y) if pl else None)
            newcats |= {o.category for o in t.observation.objects}
            if t.terminated:
                break
        # compress
        comp = []
        for pt in traj:
            if not comp or comp[-1][0] != pt:
                comp.append([pt, 1])
            else:
                comp[-1][1] += 1
        print(f"{a:6s} reward={rew} cats={sorted(newcats)}")
        print("   ", " ".join(f"{c[0]}x{c[1]}" for c in comp))
