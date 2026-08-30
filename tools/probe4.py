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

print("=== surface with 0 divers ===")
env=SearchEnvironment(seed=13, repeat_action_probability=0.0)
obs=env.reset()
for _ in range(40): obs=env.step("NOOP").observation
print("lives", V(obs,"Lives"), "ox", V(obs,"OxygenBar"))
# dive a bit then come back with no divers
for _ in range(10): obs=env.step("DOWN").observation
print("after dive y", P(obs).y, "ox", V(obs,"OxygenBar"))
for t in range(30):
    tr=env.step("UP"); obs=tr.observation
    p=P(obs)
    print(t, p.y if p else None, "ox", V(obs,"OxygenBar"), "lives", V(obs,"Lives"), "rew", tr.reward, "cd", len(get(obs,"CollectedDiver")))
    if p is None: break
env.close()

print("\n=== enemy missile kinematics ===")
env=SearchEnvironment(seed=14, repeat_action_probability=0.0)
obs=env.reset()
seen=0
for t in range(600):
    obs=env.step("NOOP").observation
    em=get(obs,"EnemyMissile"); sub=get(obs,"Submarine")
    if em:
        print(t,"EM",[(m.x,m.y) for m in em],"SUB",[(s.x,s.y,s.orientation) for s in sub])
        seen+=1
        if seen>25: break
env.close()
