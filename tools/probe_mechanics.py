"""Diagnosis-only mechanics probes (clone/restore + deterministic dynamics)."""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import SearchEnvironment

ACTS = ("NOOP","FIRE","UP","RIGHT","LEFT","DOWN","UPRIGHT","UPLEFT","DOWNRIGHT","DOWNLEFT",
        "UPFIRE","RIGHTFIRE","LEFTFIRE","DOWNFIRE","UPRIGHTFIRE","UPLEFTFIRE","DOWNRIGHTFIRE","DOWNLEFTFIRE")

def get(obs, cat):
    return [o for o in obs.objects if o.category == cat]

def player(obs):
    p = get(obs, "Player")
    return p[0] if p else None

def advance(env, n, act="NOOP"):
    for _ in range(n):
        tr = env.step(act)
        if tr.terminated: return None
    return tr.observation

def main():
    env = SearchEnvironment(seed=10, repeat_action_probability=0.0)
    obs = env.reset()
    # get past the refill
    for _ in range(40):
        tr = env.step("NOOP"); obs = tr.observation
    p = player(obs); print("after 40 noop:", p)
    root = env.clone_state()

    print("\n=== per-action player delta (1 step, from root) ===")
    for a in ACTS:
        env.restore_state(root)
        tr = env.step(a)
        q = player(tr.observation)
        p0 = player(obs)
        print(f"{a:>14} dx={q.x-p0.x:+.0f} dy={q.y-p0.y:+.0f} ori={q.orientation} missiles={len(get(tr.observation,'PlayerMissile'))}")

    print("\n=== sustained motion: 12 steps of each ===")
    for a in ("UP","DOWN","LEFT","RIGHT","UPLEFT","DOWNRIGHT"):
        env.restore_state(root)
        seq=[]
        for _ in range(12):
            tr=env.step(a); q=player(tr.observation); seq.append((q.x,q.y))
        print(f"{a:>10}", seq)

    print("\n=== missile geometry: fire from various y ===")
    env.restore_state(root)
    # move down to lane
    for _ in range(10): tr=env.step("DOWN")
    obs2=tr.observation; p=player(obs2); print("player", p)
    mid = env.clone_state()
    for _ in range(8):
        tr=env.step("RIGHTFIRE")
        ms=get(tr.observation,"PlayerMissile"); q=player(tr.observation)
        print("  P", q.x, q.y, "missiles", [(m.x,m.y,m.width) for m in ms])
    env.close()

main()
