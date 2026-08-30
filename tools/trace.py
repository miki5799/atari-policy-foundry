"""Record a complete belief/observation trace of a policy episode for inspection."""
from __future__ import annotations
import argparse, importlib.util, json, pickle, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import ArtifactEnvironment
from seaquest_experiment.events import ManualGoalEvents
from seaquest_experiment.temporal import TemporalStateBuilder


def load(path):
    spec = importlib.util.spec_from_file_location("pol", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.make_policy


def trace(make, seed, max_steps=100000):
    rows = []
    with ArtifactEnvironment(seed=seed) as env:
        obs = env.reset()
        temporal = TemporalStateBuilder(); temporal.reset()
        ge = ManualGoalEvents(); ge.reset(obs)
        pol = make(); pol.reset()
        prev = None
        total = 0.0
        for step in range(1, max_steps + 1):
            belief = temporal.update(obs, prev, action_meanings=env.action_meanings)
            a = pol.act(belief)
            tr = env.step(a)
            total += tr.reward
            evs = [(e.kind, e.name, float(e.value)) for e in ge.update(tr.observation, reward=tr.reward)]
            rows.append({
                "step": step, "action": a, "reward": tr.reward, "total": total,
                "events": evs,
                "objects": [(o.category, o.x, o.y, o.width, o.height, o.orientation, o.value)
                            for o in obs.objects],
            })
            obs = tr.observation
            prev = a
            if tr.terminated or tr.truncated:
                break
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = trace(load(a.policy), a.seed)
    Path(a.out).write_bytes(pickle.dumps(rows))
    print("steps", len(rows), "return", rows[-1]["total"])
