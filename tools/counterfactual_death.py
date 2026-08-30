"""Clone-assisted diagnosis: for each death, ask how far back it was avoidable.

Runs the artifact policy inside SearchEnvironment, keeping a ring buffer of
snapshots.  When the player dies, it restores snapshots at increasing lookback
and searches short action sequences for one that survives the next `probe`
decisions, reporting the earliest recoverable point and the escaping action.
"""
from __future__ import annotations
import argparse, importlib.util, random, sys
from collections import deque
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import SearchEnvironment
from seaquest_experiment.temporal import TemporalStateBuilder

ACTS = ("NOOP","UP","RIGHT","LEFT","DOWN","UPRIGHT","UPLEFT","DOWNRIGHT","DOWNLEFT",
        "UPFIRE","RIGHTFIRE","LEFTFIRE","DOWNFIRE","UPRIGHTFIRE","UPLEFTFIRE",
        "DOWNRIGHTFIRE","DOWNLEFTFIRE")


def load(path):
    spec = importlib.util.spec_from_file_location("pol", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.make_policy


def alive(obs):
    return any(o.category == "Player" for o in obs.objects)


def cargo(obs):
    return sum(o.category == "CollectedDiver" for o in obs.objects)


def survives(env, snap, seq, probe, rng):
    env.restore_state(snap)
    obs = None
    for i in range(probe):
        a = seq[i] if i < len(seq) else rng.choice(ACTS)
        tr = env.step(a)
        obs = tr.observation
        if tr.terminated:
            return False
    return alive(obs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--lookbacks", default="2,5,10,20,35")
    ap.add_argument("--probe", type=int, default=26)
    ap.add_argument("--trials", type=int, default=140)
    ap.add_argument("--max-steps", type=int, default=100000)
    a = ap.parse_args()
    rng = random.Random(1234)
    lookbacks = [int(v) for v in a.lookbacks.split(",")]
    make = load(a.policy)
    env = SearchEnvironment(seed=a.seed)
    obs = env.reset()
    temporal = TemporalStateBuilder(); temporal.reset()
    pol = make(); pol.reset()
    prev = None
    ring = deque(maxlen=max(lookbacks) + 4)
    step = 0
    was_alive = True
    while step < a.max_steps:
        step += 1
        belief = temporal.update(obs, prev, action_meanings=env.action_meanings)
        ring.append((step, env.clone_state(), obs, belief))
        act = pol.act(belief)
        tr = env.step(act)
        if was_alive and not alive(tr.observation):
            report(env, ring, lookbacks, a.probe, a.trials, rng, step, obs, act)
            # rebuild continuation from the death state
            env.restore_state(ring[-1][1])
            tr = env.step(act)
        was_alive = alive(tr.observation)
        obs = tr.observation
        prev = act
        if tr.terminated:
            break
    env.close()


def report(env, ring, lookbacks, probe, trials, rng, step, obs, act):
    p = [o for o in obs.objects if o.category == "Player"]
    p = p[0] if p else None
    ent = [(o.category, round(o.x - p.x), round(o.y - p.y)) for o in obs.objects
           if o.category in ("Shark","Submarine","EnemyMissile","SurfaceSubmarine")] if p else []
    ent.sort(key=lambda t: abs(t[1]) + abs(t[2]))
    print(f"\n### death at step {step} action={act} player={(p.x, p.y) if p else None} "
          f"cargo={cargo(obs)} near={ent[:3]}")
    for lb in lookbacks:
        if lb >= len(ring):
            continue
        idx = len(ring) - 1 - lb
        s_step, snap, s_obs, _ = ring[idx]
        sp = [o for o in s_obs.objects if o.category == "Player"]
        found = None
        for _ in range(trials):
            seq = [rng.choice(ACTS) for _ in range(6)]
            if survives(env, snap, seq, probe, rng):
                found = seq
                break
        print(f"  lookback {lb:3d} (step {s_step}, player={(sp[0].x, sp[0].y) if sp else None}): "
              f"{'ESCAPABLE via ' + ','.join(found[:4]) if found else 'no escape found'}")
    env.restore_state(ring[-1][1])


if __name__ == "__main__":
    main()
