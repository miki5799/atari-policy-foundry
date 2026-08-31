"""First look: control onset, action grid, and twelve frames of the hall."""
from arcade.probes import Probe
from arcade import frames

with Probe("venture", seed=0, sticky=0.0) as p:
    n = p.wait_for_control()
    print("wait_for_control ->", n)
    obs = p.observation
    print("objects at control:")
    for o in sorted(obs.objects, key=lambda o: (o.category, o.x)):
        print(f"   {o.category:20s} x={o.x:6.1f} y={o.y:6.1f} w={o.width:4.1f} h={o.height:4.1f} hud={o.hud} val={o.value} ori={o.orientation}")
    snap = p.mark("control")
    for r in (1, 8):
        print(f"--- action_effects repeat={r} ---")
        for e in p.action_effects(snap, repeat=r):
            print("  ", e)
    p.restore(snap)
    rows = []
    for i in range(40):
        t = p.step("NOOP")
        rows.append((i, t.observation))
    print("--- 40 NOOP frames ---")
    print(frames.dump(rows))
