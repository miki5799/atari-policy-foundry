"""Fast clone-free multi-seed evaluation driver for learning (not the artifact path)."""
from __future__ import annotations
import argparse, importlib.util, json, statistics, sys, time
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


def run(make, seed, max_steps=100000):
    with ArtifactEnvironment(seed=seed) as env:
        obs = env.reset()
        temporal = TemporalStateBuilder(); temporal.reset()
        ge = ManualGoalEvents(); ge.reset(obs)
        pol = make(); pol.reset()
        prev = None
        total = 0.0
        counts = {}
        lives_lost = 0
        outcome = "guard"
        for step in range(1, max_steps + 1):
            belief = temporal.update(obs, prev, action_meanings=env.action_meanings)
            a = pol.act(belief)
            tr = env.step(a)
            total += tr.reward
            for ev in ge.update(tr.observation, reward=tr.reward):
                counts[ev.name] = counts.get(ev.name, 0) + int(ev.value)
                if ev.name == "life_loss":
                    lives_lost += int(ev.value)
            obs = tr.observation
            prev = a
            if tr.terminated:
                outcome = "terminated"; break
            if tr.truncated:
                outcome = "truncated"; break
        return {"seed": seed, "return": total, "steps": step, "outcome": outcome,
                "counts": counts, "lives_lost": lives_lost}


def iqm(v):
    o = sorted(v)
    if len(o) < 4: return statistics.fmean(o)
    t = len(o)//4
    return statistics.fmean(o[t:len(o)-t])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", required=True)
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--max-steps", type=int, default=100000)
    ap.add_argument("--output", default=None)
    a = ap.parse_args()
    seeds = [int(s) for s in a.seeds.split(",")]
    make = load(a.policy)
    t0 = time.time()
    rows = [run(make, s, a.max_steps) for s in seeds]
    rets = [r["return"] for r in rows]
    dels = sum(r["counts"].get("diver_delivery", 0) for r in rows)
    picks = sum(r["counts"].get("diver_pickup", 0) for r in rows)
    cat = statistics.fmean(float(r["counts"].get("diver_delivery", 0) == 0) for r in rows)
    summary = {"policy": a.policy, "seeds": seeds, "n": len(seeds),
               "median": statistics.median(rets), "iqm": iqm(rets),
               "mean": statistics.fmean(rets), "min": min(rets), "max": max(rets),
               "deliveries": dels, "pickups": picks, "catastrophe_rate": cat,
               "outcomes": {o: sum(r["outcome"] == o for r in rows) for o in set(r["outcome"] for r in rows)},
               "wall_s": round(time.time()-t0, 1), "rows": rows}
    print(json.dumps(summary, indent=1))
    if a.output:
        Path(a.output).write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
