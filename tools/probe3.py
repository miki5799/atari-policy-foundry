from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import SearchEnvironment

def get(o,c): return [x for x in o.objects if x.category==c]
def P(o):
    p=get(o,"Player"); return p[0] if p else None

env = SearchEnvironment(seed=11, repeat_action_probability=0.0)
obs = env.reset()
for _ in range(40): obs = env.step("NOOP").observation
print("=== limits (avoid dying: move to empty column) ===")
ys=[]
for _ in range(40):
    tr = env.step("DOWN"); obs=tr.observation
    p=P(obs)
    if p is None: print("died"); break
    ys.append(p.y)
print("y seq:", ys[:30], "max", max(ys) if ys else None)
env.close()

env = SearchEnvironment(seed=11, repeat_action_probability=0.0)
obs = env.reset()
for _ in range(40): obs = env.step("NOOP").observation
xs=[]
for _ in range(40):
    tr=env.step("LEFT"); obs=tr.observation
    p=P(obs)
    if p is None: break
    xs.append(p.x)
print("min x:", min(xs))
xs=[]
for _ in range(60):
    tr=env.step("RIGHT"); obs=tr.observation
    p=P(obs)
    if p is None: break
    xs.append(p.x)
print("max x:", max(xs))
env.close()

print("\n=== enemy kinematics (seed 12, watch lanes) ===")
env = SearchEnvironment(seed=12, repeat_action_probability=0.0)
obs = env.reset()
hist=[]
for t in range(200):
    obs = env.step("NOOP").observation
    ent=[(o.category,o.x,o.y,o.orientation) for o in obs.objects if o.category in ("Shark","Submarine","Diver","EnemyMissile")]
    hist.append((t,ent))
for t,e in hist[30:70]:
    print(t, e)
env.close()
