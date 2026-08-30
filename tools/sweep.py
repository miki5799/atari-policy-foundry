"""Sweep module-level constants of a policy over the search panel."""
from __future__ import annotations
import argparse, importlib.util, json, statistics, sys, time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _run(args):
    path, overrides, seed = args
    import importlib.util
    from seaquest_experiment.object_env import ArtifactEnvironment
    from seaquest_experiment.events import ManualGoalEvents
    from seaquest_experiment.temporal import TemporalStateBuilder
    spec = importlib.util.spec_from_file_location("pol", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for k, v in overrides.items():
        setattr(m, k, v)
    with ArtifactEnvironment(seed=seed) as env:
        obs = env.reset()
        tb = TemporalStateBuilder(); tb.reset()
        ge = ManualGoalEvents(); ge.reset(obs)
        pol = m.make_policy(); pol.reset()
        prev = None; total = 0.0; counts = {}
        for step in range(1, 100001):
            b = tb.update(obs, prev, action_meanings=env.action_meanings)
            a = pol.act(b)
            tr = env.step(a)
            total += tr.reward
            for ev in ge.update(tr.observation, reward=tr.reward):
                counts[ev.name] = counts.get(ev.name, 0) + int(ev.value)
            obs = tr.observation; prev = a
            if tr.terminated or tr.truncated: break
    return {"seed": seed, "return": total, "steps": step, "counts": counts}


def iqm(v):
    o = sorted(v)
    if len(o) < 4: return statistics.fmean(o)
    t = len(o)//4
    return statistics.fmean(o[t:len(o)-t])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", required=True)
    ap.add_argument("--seeds", default="10,11,12,13,14,15,16,17,18,19")
    ap.add_argument("--grid", required=True,
                    help='JSON list of override dicts, e.g. [{"HORIZON":6}]')
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--output", default=None)
    a = ap.parse_args()
    seeds = [int(s) for s in a.seeds.split(",")]
    grid = json.loads(a.grid)
    jobs = [(a.policy, ov, s) for ov in grid for s in seeds]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        results = list(ex.map(_run, jobs))
    out = []
    n = len(seeds)
    for i, ov in enumerate(grid):
        rows = results[i*n:(i+1)*n]
        rets = [r["return"] for r in rows]
        out.append({"overrides": ov, "median": statistics.median(rets), "iqm": iqm(rets),
                    "mean": statistics.fmean(rets), "min": min(rets), "max": max(rets),
                    "deliveries": sum(r["counts"].get("diver_delivery", 0) for r in rows),
                    "returns": rets})
    out.sort(key=lambda d: -d["iqm"])
    for d in out:
        print(f"IQM {d['iqm']:9.1f} med {d['median']:8.1f} mean {d['mean']:9.1f} "
              f"del {d['deliveries']:3d} min {d['min']:7.1f} {d['overrides']}")
    print("wall", round(time.time()-t0, 1))
    if a.output:
        Path(a.output).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
