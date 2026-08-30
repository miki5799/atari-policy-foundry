"""Compare the artifact's internal safety prediction with cloned ground truth.

For the N decisions before each death, every movement primitive is rolled out
from a restored snapshot; the surviving set is compared with the policy's own
`_first_hit` prediction so that false 'safe' calls are visible directly.
"""
from __future__ import annotations
import argparse, importlib.util, sys
from collections import deque
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import SearchEnvironment
from seaquest_experiment.temporal import TemporalStateBuilder

MOVE_NAMES = ("NOOP","UP","DOWN","LEFT","RIGHT","UPLEFT","UPRIGHT","DOWNLEFT","DOWNRIGHT")


def load(path):
    spec = importlib.util.spec_from_file_location("pol", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def alive(obs):
    return any(o.category == "Player" for o in obs.objects)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--window", type=int, default=14)
    ap.add_argument("--rollout", type=int, default=18)
    ap.add_argument("--max-deaths", type=int, default=3)
    a = ap.parse_args()
    mod = load(a.policy)
    pol = mod.make_policy(); pol.reset()
    env = SearchEnvironment(seed=a.seed)
    obs = env.reset()
    temporal = TemporalStateBuilder(); temporal.reset()
    prev = None
    ring = deque(maxlen=a.window + 2)
    was_alive = True
    deaths = 0
    step = 0
    while deaths < a.max_deaths and step < 100000:
        step += 1
        belief = temporal.update(obs, prev, action_meanings=env.action_meanings)
        snap = env.clone_state()
        act = pol.act(belief)
        ring.append((step, snap, belief, act))
        tr = env.step(act)
        if was_alive and not alive(tr.observation):
            deaths += 1
            audit(env, pol, mod, ring, a.rollout)
            env.restore_state(ring[-1][1])
            tr = env.step(act)
        was_alive = alive(tr.observation)
        obs = tr.observation
        prev = act
        if tr.terminated:
            break
    env.close()


def audit(env, pol, mod, ring, rollout):
    print("\n===== death; auditing the preceding decisions =====")
    for step, snap, belief, act in ring:
        tracks = [t for t in belief["tracks"] if t["missed_steps"] == 0]
        p = next((t for t in tracks if t["category"] == "Player" and not t["hud"]), None)
        if p is None:
            continue
        enemies = [mod._Enemy(t) for t in tracks
                   if t["category"] in mod.HOSTILE and not t["hud"]]
        near = [e for e in enemies if abs(e.x - p["x"]) < 110 and abs(e.y - p["y"]) < 60]
        survive = []
        depths = pol._survivable_depths(p["x"], p["y"], near, mod.HORIZON)
        pred = {mod.MOVES[i][0]: depths[i] for i in range(len(mod.MOVES))}
        for name, dx, dy in mod.MOVES:
            env.restore_state(snap)
            ok = True
            for _ in range(rollout):
                tr = env.step(name)
                # the player sprite persists through the explosion freeze, so a
                # rollout must run long enough to see it vanish
                if tr.terminated or not alive(tr.observation):
                    ok = False
                    break
            if ok:
                survive.append(name)
        env.restore_state(snap)
        false_safe = [n for n in MOVE_NAMES
                      if pred[n] >= mod.HORIZON and n not in survive]
        print(f" step {step} P=({p['x']:.0f},{p['y']:.0f}) act={act} "
              f"| truly safe: {','.join(survive) if survive else 'NONE'} "
              f"| model-safe: {','.join(n for n in MOVE_NAMES if pred[n] >= mod.HORIZON)} "
              f"| FALSE-SAFE: {','.join(false_safe)}")
        if step == ring[-1][0]:
            ent = sorted(((e.cat, round(e.x - p["x"]), round(e.y - p["y"]), round(e.vx,1), round(e.vy,1))
                          for e in near), key=lambda t: abs(t[1]) + abs(t[2]))[:4]
            print("      near:", ent)


if __name__ == "__main__":
    main()
