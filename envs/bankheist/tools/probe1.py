"""First look: control onset, the action grid, and the town at reset."""
from arcade.probes import Probe
from arcade import frames

with Probe("bankheist", seed=0, sticky=0.0) as p:
    print("wait_for_control ->", p.wait_for_control())
    for o in sorted(p.observation.objects, key=lambda o: (o.category, o.x)):
        print(f"   {o.category:16s} x={o.x:6.1f} y={o.y:6.1f} w={o.width:5.1f} h={o.height:5.1f}"
              f" hud={o.hud} val={o.value}")
    snap = p.mark("control")
    for r in (1, 8):
        print(f"--- action_effects repeat={r} ---")
        for e in p.action_effects(snap, repeat=r):
            if e.controls or e.new_categories or e.reward:
                print("  ", e)
    p.restore(snap)
    rows = [(i, p.step("NOOP").observation) for i in range(24)]
    print("--- 24 NOOP frames ---")
    print(frames.dump(rows))
