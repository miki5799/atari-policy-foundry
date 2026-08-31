"""How long is a chamber safe?  Time from entry to the freeze, per behaviour."""
import sys
sys.path.insert(0, "envs/venture/tools")
from arcade.probes import Probe
from arcade.life import world_signature
from nav import load_cells, drive

cells = load_cells()
DOORS = {
    "goblin": ((65.0, 151.0), "LEFT"),
    "skeleton": ((110.0, 127.0), "UP"),
    "serpent": ((87.0, 45.0), "RIGHT"),
    "wall": ((19.0, 61.0), "RIGHT"),
}


def run(seed, room, script):
    cell, enter = DOORS[room]
    with Probe("venture", seed=seed, sticky=0.0) as p:
        p.wait_for_control()
        if not drive(p, cells, cell):
            return None
        for _ in range(4):
            p.step(enter)
        for _ in range(16):
            p.step("NOOP")
        lives0 = p.env.telemetry().lives
        prev, last_change = None, 0
        for i in range(400):
            t = p.step(script(i))
            sig = world_signature(t.observation)
            if sig != prev:
                prev, last_change = sig, i
            if p.env.telemetry().lives < lives0:
                return last_change, i
        return None, 400


SCRIPTS = {
    "still": lambda i: "NOOP",
    "away": lambda i: {"goblin": "LEFT", "skeleton": "DOWN", "serpent": "LEFT", "wall": "RIGHT"}[ROOM],
    "circle": lambda i: ("LEFT", "UP", "RIGHT", "DOWN")[(i // 12) % 4],
}

for ROOM in DOORS:
    for name, script in SCRIPTS.items():
        out = []
        for seed in (0, 1, 2):
            r = run(seed, ROOM, script)
            out.append("-" if r is None else f"{r[0]}/{r[1]}")
        print(f"{ROOM:9s} {name:7s} freeze/counter by seed: {out}")
