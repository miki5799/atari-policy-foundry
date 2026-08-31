"""Stand still in a chamber: when does something kill us, and is it reported?"""
import sys
sys.path.insert(0, "envs/venture/tools")
from arcade.probes import Probe
from arcade import frames
from nav import load_cells, drive

cells = load_cells()
with Probe("venture", seed=0, sticky=0.0) as p:
    p.wait_for_control()
    assert drive(p, cells, (65.0, 151.0))
    for _ in range(4):
        p.step("LEFT")
    for _ in range(16):
        p.step("NOOP")
    lives0 = p.env.telemetry().lives
    rows = []
    for i in range(600):
        t = p.step("NOOP")
        rows.append((i, t.observation, p.env.telemetry()))
        if p.env.telemetry().lives < lives0:
            print(f"death: life counter at decision {i}")
            break
    else:
        print("no death in 600 decisions of standing still")
    # last frame in which anything moved
    from arcade.life import world_signature
    last = 0
    prev = None
    for i, o, tel in rows:
        s = world_signature(o)
        if s != prev:
            last, prev = i, s
    print(f"world stopped changing at decision {last}")
    for (i, o, tel) in rows[max(0, last - 8):last + 4]:
        print(f"{i:5d} {frames.format_frame(i, o, telemetry=tel)}")
