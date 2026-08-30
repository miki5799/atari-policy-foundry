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

def descend_to_diver(env, obs, want=1, limit=900):
    """Crude: chase nearest diver until we have `want` collected."""
    for t in range(limit):
        p=P(obs)
        if p is None: return obs, None
        cd=len(get(obs,"CollectedDiver"))
        if cd>=want: return obs, cd
        dv=get(obs,"Diver")
        if not dv:
            a="DOWN" if p.y<110 else "NOOP"
        else:
            d=min(dv,key=lambda o:abs(o.x-p.x)+2*abs(o.y-p.y))
            dy=d.y-7-p.y; dx=d.x-p.x
            v="DOWN" if dy>2 else ("UP" if dy<-2 else "")
            h="RIGHT" if dx>2 else ("LEFT" if dx<-2 else "")
            a=(v+h) or "NOOP"
            if a in ("DOWNRIGHT","DOWNLEFT","UPRIGHT","UPLEFT","UP","DOWN","LEFT","RIGHT"): pass
            else: a="NOOP"
        obs=env.step(a).observation
    return obs, len(get(obs,"CollectedDiver"))

for want in (1,3):
    print(f"\n=== surface carrying {want} diver(s) ===")
    env=SearchEnvironment(seed=15, repeat_action_probability=0.0)
    obs=env.reset()
    for _ in range(40): obs=env.step("NOOP").observation
    obs,cd=descend_to_diver(env,obs,want)
    print("collected", cd, "ox", V(obs,"OxygenBar"), "y", P(obs).y if P(obs) else None)
    if cd is None: env.close(); continue
    for t in range(60):
        tr=env.step("UP"); obs=tr.observation
        p=P(obs)
        print(t, "y",p.y if p else None,"ox",V(obs,"OxygenBar"),"lives",V(obs,"Lives"),"cd",len(get(obs,"CollectedDiver")),"rew",tr.reward)
        if p is None: break
    env.close()
