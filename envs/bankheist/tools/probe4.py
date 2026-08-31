"""Does the Gas_Tank object report the level, and what does running out look
like?  And where is the exit to the next town?"""
from arcade.probes import Probe

with Probe("bankheist", seed=0, sticky=0.0) as p:
    p.wait_for_control()
    lives0 = p.env.telemetry().lives
    shown = []
    for i in range(2600):
        t = p.step("RIGHT" if (i // 60) % 2 else "LEFT")
        g = t.observation.first("Gas_Tank")
        row = (i, None if g is None else (g.x, g.y, g.width, g.height))
        if not shown or shown[-1][1] != row[1]:
            shown.append(row)
        if p.env.telemetry().lives < lives0:
            print("life lost at decision", i, "player", p.player(),
                  "gas", None if g is None else (g.width, g.height))
            break
    for r in shown[:24]:
        print("   ", r)
