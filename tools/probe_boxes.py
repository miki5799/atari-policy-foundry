"""Measure the lethal player rows for each hostile category, by clone probes."""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import SearchEnvironment

def get(o, c): return [x for x in o.objects if x.category == c]
def P(o):
    p = get(o, "Player"); return p[0] if p else None

def find_state(seed, category, lane_y, max_steps=1200):
    """Advance holding station near the surface until one target of `category`
    is on `lane_y` and approaching, with nothing else in the player's column."""
    env = SearchEnvironment(seed=seed, repeat_action_probability=0.0)
    obs = env.reset()
    for _ in range(40): obs = env.step("NOOP").observation
    for step in range(max_steps):
        obs = env.step("NOOP").observation
        p = P(obs)
        if p is None: return None, None
        targets = [o for o in get(obs, category) if abs(o.y - lane_y) <= 5 and 60 <= o.x <= 150]
        others = [o for o in obs.objects
                  if o.category in ("Shark", "Submarine", "EnemyMissile", "SurfaceSubmarine")
                  and abs(o.y - lane_y) > 12]
        if targets and not others:
            return env, targets[0]
    return None, None

for category, lane_y in (("Shark", 69.0), ("Submarine", 69.0), ("Shark", 93.0)):
    env, tgt = find_state(11, category, lane_y)
    if env is None:
        print(f"{category}@{lane_y}: no clean state"); continue
    snap = env.clone_state()
    print(f"\n{category} on lane {lane_y:.0f}: reported box y={tgt.y} h={tgt.height}")
    for target_y in range(46, 100, 4):
        env.restore_state(snap)
        o = env.step("NOOP").observation
        ok = True
        for _ in range(40):
            p = P(o)
            if p is None: ok = False; break
            t = [x for x in get(o, category) if abs(x.y - lane_y) <= 6]
            tx = (t[0].x - 45) if t else 60
            tx = min(max(tx, 21), 134)
            vy = "DOWN" if p.y < target_y - 1 else ("UP" if p.y > target_y + 1 else "")
            vx = "RIGHT" if p.x < tx - 2 else ("LEFT" if p.x > tx + 2 else "")
            o = env.step((vy + vx) or "NOOP").observation
        if not ok:
            print(f"   y={target_y}: died while positioning"); continue
        p0 = P(o)
        died = None
        for t in range(70):
            o = env.step("NOOP").observation
            if P(o) is None:
                died = t; break
        print(f"   player y={p0.y:.0f}: {'DIED at +%d' % died if died is not None else 'survived pass'}")
    env.close()
