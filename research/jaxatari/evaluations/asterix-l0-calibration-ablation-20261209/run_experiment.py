"""Asterix L0 causal calibration ablation on frozen `apf6-asterix-l0-20261205-a01` (e79b7c6909a8).

Tests whether online calibration in zero-shot Asterix L0 causally drives competence:
  1. original:            unmodified frozen policy (full online player + object/lane calibration)
  2. no_player_calib:     `_learn_motion` disabled (keeps initial priors: x_speed=4, y_speed=8, vertical_mode=0)
  3. no_object_vel_calib: `_track` velocity learning disabled (fixed speed=4.0, no EMA/lane_velocity updates)
  4. no_calib:            both player-kinematics and object-velocity calibration disabled

Runs one Runtime per subprocess (per AGENTS.md) over 20 identical held-out seeds at 108,000 frames.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
os.environ.setdefault("JAXATARI_INSTALL_ROOT", str(ROOT / ".local/jaxatari"))
FROZEN_POLICY = ROOT / ".runs/asterix/apf6-asterix-l0-20261205-a01/private/frozen/policy.py"
OUT_DIR = Path(__file__).resolve().parent
SEEDS = list(range(200008001, 200008021))
CAP_FRAMES = 108_000
MAX_DECISIONS = CAP_FRAMES // 4  # 27,000 decisions


def build_variant_source(orig_source: str, variant: str) -> str:
    src = orig_source
    if variant in ("no_player_calib", "no_calib"):
        target = "    def _learn_motion(self, player, active, ymin, ymax):\n"
        repl = "    def _learn_motion(self, player, active, ymin, ymax):\n        return\n"
        assert target in src, "_learn_motion target not found"
        src = src.replace(target, repl, 1)

    if variant in ("no_object_vel_calib", "no_calib"):
        t1 = "        speed = median(self.speeds[-24:]) if self.speeds else 4.0\n"
        r1 = "        speed = 4.0\n"
        assert t1 in src, "speed median target not found"
        src = src.replace(t1, r1, 1)

        t2 = """                if candidate["age"] == 1:
                    velocity = dx
                else:
                    velocity = 0.65 * dx + 0.35 * candidate["v"]
                error = abs(dx - candidate["v"])
                ident = candidate["id"]
                if abs(dx) > 0.1:
                    moving = True
                if 0.25 <= abs(dx) <= 24 and 5 < x < 155:
                    self.speeds.append(abs(dx))
                    self.lane_velocity[round(y / 16.0)] = velocity"""
        r2 = """                direction = (1 if dx > 0 else -1) if abs(dx) > 0.1 else (1 if candidate["v"] >= 0 else -1)
                velocity = direction * 4.0
                error = abs(dx - candidate["v"])
                ident = candidate["id"]
                if abs(dx) > 0.1:
                    moving = True"""
        assert t2 in src, "_track velocity update target not found"
        src = src.replace(t2, r2, 1)
    return src


def run_cell(variant: str, seeds: list[int]) -> dict:
    sys.path.insert(0, str(ROOT / "src"))
    from jaxatari_harness.configuration import startup_protocol
    from jaxatari_harness.environments.runtime import Runtime

    orig_source = FROZEN_POLICY.read_text()
    source = build_variant_source(orig_source, variant)
    ns: dict = {}
    exec(compile(source, f"<asterix-l0-{variant}>", "exec"), ns)
    make_policy = ns["make_policy"]

    startup = startup_protocol("asterix", "noops")
    rt = Runtime(
        "asterix",
        training=False,
        max_decisions=MAX_DECISIONS,
        sticky_probability=0.0,
        startup=startup,
        simulator="jaxtari-v1",
    )

    episodes = []
    for seed in seeds:
        pol = make_policy()
        pol.reset()
        obs = rt.reset(seed)

        ret = 0.0
        decisions = 0
        deaths = 0
        prev_lives = None
        obj_err_sum = 0.0
        obj_err_n = 0

        for step in range(1, MAX_DECISIONS + 1):
            hud = {o["category"]: o["value"] for o in obs["objects"] if o["hud"]}
            lives = hud.get("Lives", 0)
            if prev_lives is not None and lives < prev_lives:
                deaths += 1
            prev_lives = lives

            action = int(pol.act(obs))

            # Collect 1-step object velocity prediction errors from pol.tracks (aged >= 2).
            for trk in pol.tracks:
                if trk["age"] >= 2:
                    obj_err_sum += float(trk["err"])
                    obj_err_n += 1

            tr = rt.step(action)
            ret += float(tr["reward"])
            decisions = step
            obs = tr["observation"]
            if tr["terminated"] or tr["truncated"]:
                outcome = "game_over" if tr["terminated"] else "cap_reached"
                break
        else:
            outcome = "cap_reached"

        episodes.append({
            "seed": seed,
            "return": ret,
            "decisions": decisions,
            "outcome": outcome,
            "deaths": deaths,
            "obj_vel_mae": (obj_err_sum / obj_err_n) if obj_err_n else None,
            "learned_x_speed": float(pol.x_speed),
            "learned_vertical_mode": int(pol.vertical_mode),
            "learned_v_period": int(pol.v_period),
            "final_median_obj_speed": float(statistics.median(pol.speeds[-24:])) if pol.speeds else 4.0,
        })

    rets = [e["return"] for e in episodes]
    decs = [e["decisions"] for e in episodes]
    dths = [e["deaths"] for e in episodes]
    maes = [e["obj_vel_mae"] for e in episodes if e["obj_vel_mae"] is not None]
    summary = {
        "variant": variant,
        "policy_sha256_12": hashlib.sha256(source.encode()).hexdigest()[:12],
        "n": len(episodes),
        "return_mean": statistics.mean(rets),
        "return_sd": statistics.stdev(rets) if len(rets) > 1 else 0.0,
        "return_median": statistics.median(rets),
        "return_min": min(rets),
        "return_max": max(rets),
        "decisions_mean": statistics.mean(decs),
        "deaths_mean": statistics.mean(dths),
        "cap_count": sum(1 for e in episodes if e["outcome"] == "cap_reached"),
        "obj_vel_mae_mean": statistics.mean(maes) if maes else None,
        "episodes": episodes,
    }
    (OUT_DIR / f"cell_{variant}.json").write_text(json.dumps(summary, indent=2))
    print(
        f"[{variant:20s}] mean={summary['return_mean']:10.1f} +- {summary['return_sd']:8.1f} "
        f"cap={summary['cap_count']:2d}/20 dec={summary['decisions_mean']:7.1f} "
        f"deaths={summary['deaths_mean']:4.2f} obj_mae={summary['obj_vel_mae_mean'] or 0:.4f}",
        flush=True,
    )
    return summary


def exact_sign_flip_p(diffs: list[float], n_perm: int = 100_000) -> float:
    import random
    obs = abs(statistics.mean(diffs))
    rng = random.Random(42)
    exceed = 0
    for _ in range(n_perm):
        s = sum(d if rng.random() < 0.5 else -d for d in diffs)
        if abs(s / len(diffs)) >= obs - 1e-12:
            exceed += 1
    return (exceed + 1) / (n_perm + 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant")
    args = parser.parse_args()
    if args.variant:
        run_cell(args.variant, SEEDS)
        return

    variants = ["original", "no_player_calib", "no_object_vel_calib", "no_calib"]
    results = {}
    for v in variants:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--variant", v], check=True)
        results[v] = json.loads((OUT_DIR / f"cell_{v}.json").read_text())

    orig_rets = [e["return"] for e in results["original"]["episodes"]]
    contrasts = {}
    for v in variants[1:]:
        v_rets = [e["return"] for e in results[v]["episodes"]]
        diffs = [vr - o for vr, o in zip(v_rets, orig_rets)]
        contrasts[f"{v}_minus_original"] = {
            "mean": statistics.mean(diffs),
            "sd": statistics.stdev(diffs),
            "retention_pct": 100.0 * statistics.mean(v_rets) / statistics.mean(orig_rets),
            "orig_wins": sum(1 for d in diffs if d < 0),
            "ablated_wins": sum(1 for d in diffs if d > 0),
            "p_two_sided": exact_sign_flip_p(diffs),
        }

    summary = {
        "parent_run": "apf6-asterix-l0-20261205-a01",
        "parent_policy_sha256_12": hashlib.sha256(FROZEN_POLICY.read_bytes()).hexdigest()[:12],
        "seeds": SEEDS,
        "cap_frames": CAP_FRAMES,
        "cells": {k: {kk: vv for kk, vv in v.items() if kk != "episodes"} for k, v in results.items()},
        "paired_contrasts": contrasts,
    }
    (OUT_DIR / "RESULTS.json").write_text(json.dumps(summary, indent=2))
    print("\n=== PAIRED CONTRASTS ===")
    print(json.dumps(contrasts, indent=2))


if __name__ == "__main__":
    main()
