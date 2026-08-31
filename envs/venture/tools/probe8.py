"""Does FIRE do anything, and does a shot monster pay?"""
import sys
sys.path.insert(0, "envs/venture/tools")
from arcade.probes import Probe
from nav import load_cells, drive

cells = load_cells()


def room_drive(p, tx, ty, steps=260, tol=4):
    for _ in range(steps):
        pl = p.player()
        if pl is None:
            return False
        dx, dy = tx - pl.x, ty - pl.y
        if abs(dx) <= tol and abs(dy) <= tol:
            return True
        a = ("RIGHT" if dx > 0 else "LEFT") if abs(dx) >= abs(dy) else ("DOWN" if dy > 0 else "UP")
        t = p.step(a)
        if t.reward:
            print("   reward while driving:", t.reward)
        if t.terminated:
            return False
    return False


with Probe("venture", seed=0, sticky=0.0) as p:
    p.wait_for_control()
    assert drive(p, cells, (65.0, 151.0))
    for _ in range(4):
        p.step("LEFT")
    for _ in range(16):
        p.step("NOOP")
    tre = p.observation.first("Yellow_Collectable")
    print("treasure at", (tre.x, tre.y), "player", (p.player().x, p.player().y))
    got = room_drive(p, tre.x, tre.y)
    print("reached treasure:", got, "lives", p.env.telemetry().lives)
    snap = p.mark("after")
    for name, script in (
        ("noop", ["NOOP"] * 40),
        ("fire", ["FIRE"] * 40),
        ("leftfire", ["LEFTFIRE"] * 40),
        ("rightfire", ["RIGHTFIRE"] * 40),
        ("upfire", ["UPFIRE"] * 40),
    ):
        p.restore(snap)
        rew = 0.0
        shots = []
        for a in script:
            t = p.step(a)
            rew += t.reward
            s = t.observation.first("Shot")
            shots.append(None if s is None else (s.x, s.y))
        print(f"{name:10s} reward={rew}  shot={shots[:14]}")
