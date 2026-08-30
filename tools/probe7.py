from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import SearchEnvironment
def get(o,c): return [x for x in o.objects if x.category==c]
def P(o):
    p=get(o,"Player"); return p[0] if p else None
def V(o,c):
    a=get(o,c); return a[0].value if a else None

for depth in (1,2,4):
    env=SearchEnvironment(seed=13, repeat_action_probability=0.0)
    obs=env.reset()
    for _ in range(40): obs=env.step("NOOP").observation
    for _ in range(depth): obs=env.step("DOWN").observation
    y0=P(obs).y
    for _ in range(depth+2): obs=env.step("UP").observation
    alive=[]
    for t in range(40):
        obs=env.step("NOOP").observation
        alive.append(P(obs) is not None)
    print(f"dip to y={y0}: survived {sum(alive)}/40 after return, lives={V(obs,'Lives')}, ox={V(obs,'OxygenBar')}")
    env.close()
