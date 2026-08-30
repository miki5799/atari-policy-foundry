from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import SearchEnvironment
def get(o,c): return [x for x in o.objects if x.category==c]
def P(o):
    p=get(o,"Player"); return p[0] if p else None

# Can the player torpedo destroy a Diver?
env=SearchEnvironment(seed=12, repeat_action_probability=0.0)
obs=env.reset()
for _ in range(60): obs=env.step("NOOP").observation
# divers at lane 69 and 93 moving right from x=1; align to shoot lane 69 (player y=62)
for _ in range(4): obs=env.step("DOWN").observation
print("player", P(obs))
# move right far, then face left and fire at divers
for _ in range(20): obs=env.step("RIGHT").observation
print("player", P(obs), [ (o.category,o.x,o.y) for o in obs.objects if o.category in ("Diver","Shark","Submarine")])
root=env.clone_state()
print("-- fire LEFT repeatedly --")
for t in range(30):
    tr=env.step("LEFTFIRE"); obs=tr.observation
    dv=get(obs,"Diver"); pm=get(obs,"PlayerMissile"); p=P(obs)
    print(t, "P",(p.x,p.y) if p else None, "rew",tr.reward, "divers",[(d.x,d.y) for d in dv], "pm",[(m.x,m.y) for m in pm])
    if p is None: break
env.close()
