from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import SearchEnvironment

def get(o,c): return [x for x in o.objects if x.category==c]
def P(o):
    p=get(o,"Player"); return p[0] if p else None

env = SearchEnvironment(seed=10, repeat_action_probability=0.0)
obs = env.reset()
for _ in range(40): obs = env.step("NOOP").observation

print("=== missile_y vs player_y ===")
# descend step by step, at each y fire and record missile y
for d in range(0, 25):
    root = env.clone_state()
    p = P(obs)
    # fire until a missile appears
    my = None
    for k in range(4):
        tr = env.step("RIGHTFIRE")
        ms = get(tr.observation, "PlayerMissile")
        if ms: my = ms[0].y; break
    env.restore_state(root)
    print(f"  player_y={p.y:.0f} -> missile_y={my}")
    obs = env.step("DOWN").observation

print("\n=== vertical limits ===")
for _ in range(60): obs = env.step("DOWN").observation
print("max y after 60 DOWN:", P(obs).y)
for _ in range(60): obs = env.step("UP").observation
print("min y after 60 UP:", P(obs).y)
print("\n=== horizontal limits ===")
for _ in range(60): obs = env.step("LEFT").observation
print("min x:", P(obs).x)
for _ in range(60): obs = env.step("RIGHT").observation
print("max x:", P(obs).x)
env.close()
