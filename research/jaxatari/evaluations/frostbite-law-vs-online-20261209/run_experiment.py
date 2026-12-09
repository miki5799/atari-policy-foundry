"""Frostbite 2x2 causal intervention: Analytical law vs. online estimation on frozen D rep3.

Evaluates frozen `apf6-frostbite-d-20261209-rep3-a01` (sha256[:12] = 3f02ad9f63dd) under:
  Policy axis:
    - analytical: exact frozen rep3 period-7 sawtooth law (L77-80)
    - online:     observation-based floe velocity (rep3's own L66-76, widened window)
                  + mid-air player steering speed estimator (zero tuning on eval seeds)
  Environment axis (jaxtari-v1):
    - original:             mods=[]
    - static_misaligned_ice: official JAXtari mod (_StaticIceMod + _MisalignedIceMod; floe v = 0)

Runs one Runtime per subprocess (per AGENTS.md) over identical held-out seeds.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
os.environ.setdefault("JAXATARI_INSTALL_ROOT", str(ROOT / ".local/jaxatari"))
FROZEN_POLICY = ROOT / ".runs/frostbite/apf6-frostbite-d-20261209-rep3-a01/private/frozen/policy.py"
OUT_DIR = Path(__file__).resolve().parent
SEEDS = list(range(200007001, 200007021))
CAP_FRAMES = 108_000
MAX_DECISIONS = CAP_FRAMES // 4  # 27,000 decisions


def build_online_policy_source(orig_source: str) -> str:
    """Surgical replacement of L66-81 in frozen rep3: use online floe & mid-air speed estimation."""
    target = """        if self.prev is not None:
            for r in range(4):
                dif=[]
                for a,b,w in ice[r]:
                    if b-a<12:continue
                    ds=[a-c for c,d,z in self.prev[r] if abs((d-c)-(b-a))<2 and abs(a-c)<5]
                    if ds:dif.append(min(ds,key=abs))
                if dif:
                    self.vhist[r].append(sorted(dif)[len(dif)//2])
                    self.vhist[r]=self.vhist[r][-8:]
                    self.v[r]=sum(self.vhist[r])/len(self.vhist[r])
        difficulty=self.level-3*max(0,(self.level-5)//7)
        speed=(3+difficulty)*.5
        self.speed=speed
        for r in range(4):self.v[r]=(-1 if r%2==0 else 1)*speed/4"""

    replacement = """        if not hasattr(self, '_shist'):
            self._shist = []
            self._px = None
            self._lh = 0
            self.speed = 2.0
        if self.prev is not None:
            for r in range(4):
                dif=[]
                for a,b,w in ice[r]:
                    if b-a<12:continue
                    ds=[a-c for c,d,z in self.prev[r] if abs((d-c)-(b-a))<2 and abs(a-c)<12]
                    if ds:dif.append(min(ds,key=abs))
                if dif:
                    self.vhist[r].append(sorted(dif)[len(dif)//2])
                    self.vhist[r]=self.vhist[r][-8:]
                    self.v[r]=sum(self.vhist[r])/len(self.vhist[r])
            if self.jump is not None and self._px is not None and self._lh != 0 and 16 < x < 144 and 16 < self._px < 144:
                j = self.jump
                age = j['age']
                sv = self.v[j['src']-1] if j['src'] else 0.0
                dv = self.v[j['dst']-1] if j['dst'] else 0.0
                carry = (sv if age < 6 else dv if age == 7 else 0.0) if j['dst'] > j['src'] else (sv if age == 0 else dv if age >= 2 else 0.0)
                obs_sp = (x - self._px - carry) * self._lh
                if 1.0 <= obs_sp <= 35.0:
                    self._shist.append(obs_sp)
                    self._shist = self._shist[-8:]
                    self.speed = sorted(self._shist)[len(self._shist)//2]
        self._px = x"""

    assert target in orig_source, "Target block L66-80 not found in frozen rep3 policy"
    src = orig_source.replace(target, replacement, 1)

    # Clear history buffers on level advance (prog == 0 after prog > 0) so old-level speeds do not lag.
    lvl_target = """        if prog<self.last_prog:
            if prog==0: self.level+=1"""
    lvl_repl = """        if prog<self.last_prog:
            if prog==0:
                self.level+=1
                self.vhist=[[],[],[],[]]
                self._shist=[]"""
    assert lvl_target in src, "Level increment target not found"
    src = src.replace(lvl_target, lvl_repl, 1)

    # Record horizontal steering sign `_lh` whenever returning a mid-air or launch action.
    air_target = """                return 3 if h>0 else 4 if h<0 else 0"""
    air_repl = """                self._lh = h
                return 3 if h>0 else 4 if h<0 else 0"""
    assert air_target in src, "Mid-air steering return not found"
    src = src.replace(air_target, air_repl, 1)

    launch_target = """            return self.action(1 if dst>self.row else -1,1 if dx>self.speed*.5 else -1 if dx< -self.speed*.5 else 0)"""
    launch_repl = """            h0 = 1 if dx>self.speed*.5 else -1 if dx< -self.speed*.5 else 0
            self._lh = h0
            return self.action(1 if dst>self.row else -1, h0)"""
    assert launch_target in src, "Launch steering return not found"
    src = src.replace(launch_target, launch_repl, 1)

    return src


def run_cell(variant: str, env_name: str, seeds: list[int]) -> dict:
    sys.path.insert(0, str(ROOT / "src"))
    from jaxatari_harness.configuration import startup_protocol
    from jaxatari_harness.environments.runtime import Runtime

    orig_source = FROZEN_POLICY.read_text()
    source = orig_source if variant == "analytical" else build_online_policy_source(orig_source)
    ns: dict = {}
    exec(compile(source, f"<frostbite-{variant}>", "exec"), ns)
    make_policy = ns["make_policy"]

    mods = [] if env_name == "original" else [env_name]
    startup = startup_protocol("frostbite", "noops")
    rt = Runtime(
        "frostbite",
        training=False,
        max_decisions=MAX_DECISIONS,
        sticky_probability=0.0,
        startup=startup,
        simulator="jaxtari-v1",
        **({"mods": mods} if mods else {}),
    )

    episodes = []
    for seed in seeds:
        pol = make_policy()
        pol.reset()
        obs = rt.reset(seed)

        ret = 0.0
        decisions = 0
        max_level = 1
        igloos = 0
        deaths = 0
        jumps_started = 0
        jumps_landed = 0
        in_jump = False
        prev_lives = None
        prev_prog = 0
        prev_ice = None
        prev_px = None
        prev_h = 0
        prev_jump_info = None

        floe_err_sum = 0.0
        floe_err_n = 0
        speed_err_sum = 0.0
        speed_err_n = 0

        for step in range(1, MAX_DECISIONS + 1):
            # Extract current objects before stepping to measure prediction errors cleanly.
            objs = obs["objects"]
            p = next((o for o in objs if o["category"] == "Player"), None)
            hud = {o["category"]: o["value"] for o in objs if o["hud"]}
            lives = hud.get("Lives", 0)
            prog = hud.get("IglooProgress", 0)

            ice = [[] for _ in range(4)]
            for o in objs:
                if o["category"] in ("IceWhite", "IceBlue"):
                    r = min(range(4), key=lambda r: abs(o["y"] - [98, 122, 147, 172][r]))
                    ice[r].append((o["x"], o["x"] + o["width"]))

            # Measure floe velocity MAE against previous policy's self.v (before this step's act updates it).
            if prev_ice is not None and prev_lives == lives and prog >= prev_prog:
                for r in range(4):
                    dif = []
                    for a, b in ice[r]:
                        if b - a < 12:
                            continue
                        ds = [a - c for c, d in prev_ice[r] if abs((d - c) - (b - a)) < 2 and abs(a - c) < 12]
                        if ds:
                            dif.append(min(ds, key=abs))
                    if dif:
                        v_true = sorted(dif)[len(dif) // 2]
                        v_pred = float(pol.v[r])
                        floe_err_sum += abs(v_pred - v_true)
                        floe_err_n += 1

            # Measure player air-steering speed MAE on steered mid-air frames.
            px = (p["x"] + 4) if p is not None else None
            if (
                prev_jump_info is not None
                and px is not None
                and prev_px is not None
                and prev_h != 0
                and prev_lives == lives
                and prog >= prev_prog
                and 16 < px < 144
                and 16 < prev_px < 144
                and hasattr(pol, "speed")
            ):
                src_r, dst_r, age = prev_jump_info
                # True floe carry on this step: 0 on static_misaligned_ice, else analytical true ice v
                if env_name == "original":
                    lvl = max_level
                    diff_true = lvl - 3 * max(0, (lvl - 5) // 7)
                    sp_true = (3 + diff_true) * 0.5
                    v_true_src = ((-1 if (src_r - 1) % 2 == 0 else 1) * sp_true / 4) if src_r else 0.0
                    v_true_dst = ((-1 if (dst_r - 1) % 2 == 0 else 1) * sp_true / 4) if dst_r else 0.0
                else:
                    lvl = max_level
                    diff_true = lvl - 3 * max(0, (lvl - 5) // 7)
                    sp_true = (3 + diff_true) * 0.5
                    v_true_src = 0.0
                    v_true_dst = 0.0
                carry = (
                    (v_true_src if age < 6 else v_true_dst if age == 7 else 0.0)
                    if dst_r > src_r
                    else (v_true_src if age == 0 else v_true_dst if age >= 2 else 0.0)
                )
                obs_sp = (px - prev_px - carry) * prev_h
                if 1.0 <= obs_sp <= 35.0:
                    speed_err_sum += abs(float(pol.speed) - sp_true)
                    speed_err_n += 1

            if prev_lives is not None and lives < prev_lives:
                deaths += 1
                in_jump = False
            if prog < prev_prog and prog == 0:
                igloos += 1
                max_level += 1
                in_jump = False

            was_jumping = pol.jump is not None
            action = int(pol.act(obs))
            now_jumping = pol.jump is not None

            if not was_jumping and now_jumping:
                jumps_started += 1
                in_jump = True
            elif was_jumping and not now_jumping and in_jump:
                jumps_landed += 1
                in_jump = False

            prev_jump_info = (pol.jump["src"], pol.jump["dst"], pol.jump["age"]) if pol.jump is not None else None
            prev_h = 1 if action in (3, 6, 8) else (-1 if action in (4, 7, 9) else 0)
            prev_px = px
            prev_ice = ice
            prev_lives = lives
            prev_prog = prog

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
            "max_level": max_level,
            "igloos": igloos,
            "deaths": deaths,
            "jumps_started": jumps_started,
            "jumps_landed": jumps_landed,
            "landing_rate": (jumps_landed / jumps_started) if jumps_started else None,
            "floe_vel_mae": (floe_err_sum / floe_err_n) if floe_err_n else None,
            "speed_mae": (speed_err_sum / speed_err_n) if speed_err_n else None,
        })

    rets = [e["return"] for e in episodes]
    lvls = [e["max_level"] for e in episodes]
    lrs = [e["landing_rate"] for e in episodes if e["landing_rate"] is not None]
    f_maes = [e["floe_vel_mae"] for e in episodes if e["floe_vel_mae"] is not None]
    s_maes = [e["speed_mae"] for e in episodes if e["speed_mae"] is not None]
    summary = {
        "variant": variant,
        "env": env_name,
        "policy_sha256_12": hashlib.sha256(source.encode()).hexdigest()[:12],
        "n": len(episodes),
        "return_mean": statistics.mean(rets),
        "return_sd": statistics.stdev(rets) if len(rets) > 1 else 0.0,
        "return_median": statistics.median(rets),
        "return_min": min(rets),
        "return_max": max(rets),
        "max_level_mean": statistics.mean(lvls),
        "max_level_median": statistics.median(lvls),
        "landing_rate_mean": statistics.mean(lrs) if lrs else None,
        "floe_vel_mae_mean": statistics.mean(f_maes) if f_maes else None,
        "speed_mae_mean": statistics.mean(s_maes) if s_maes else None,
        "cap_count": sum(1 for e in episodes if e["outcome"] == "cap_reached"),
        "episodes": episodes,
    }
    out_file = OUT_DIR / f"cell_{variant}_{env_name}.json"
    out_file.write_text(json.dumps(summary, indent=2))
    print(
        f"[{variant:10s} x {env_name:21s}] mean={summary['return_mean']:10.1f} +- {summary['return_sd']:8.1f} "
        f"lvl={summary['max_level_mean']:5.1f} land={summary['landing_rate_mean']*100:5.2f}% "
        f"floe_mae={summary['floe_vel_mae_mean']:.4f} sp_mae={summary['speed_mae_mean'] or 0:.4f}",
        flush=True,
    )
    return summary


def exact_sign_flip_p(diffs: list[float], n_perm: int = 100_000) -> float:
    import random
    obs = abs(statistics.mean(diffs))
    if len(diffs) <= 16:
        exceed = 0
        total = 1 << len(diffs)
        for mask in range(total):
            s = sum(d if (mask >> i) & 1 else -d for i, d in enumerate(diffs))
            if abs(s / len(diffs)) >= obs - 1e-12:
                exceed += 1
        return exceed / total
    rng = random.Random(42)
    exceed = 0
    for _ in range(n_perm):
        s = sum(d if rng.random() < 0.5 else -d for d in diffs)
        if abs(s / len(diffs)) >= obs - 1e-12:
            exceed += 1
    return (exceed + 1) / (n_perm + 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cell", nargs=2, metavar=("VARIANT", "ENV"))
    args = parser.parse_args()
    if args.cell:
        run_cell(args.cell[0], args.cell[1], SEEDS)
        return

    cells = [
        ("analytical", "original"),
        ("online", "original"),
        ("analytical", "static_misaligned_ice"),
        ("online", "static_misaligned_ice"),
    ]
    results = {}
    for variant, env_name in cells:
        subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--cell", variant, env_name],
            check=True,
        )
        results[f"{variant}__{env_name}"] = json.loads(
            (OUT_DIR / f"cell_{variant}_{env_name}.json").read_text()
        )

    # Paired contrasts & 2x2 DiD
    a_orig = [e["return"] for e in results["analytical__original"]["episodes"]]
    o_orig = [e["return"] for e in results["online__original"]["episodes"]]
    a_mod = [e["return"] for e in results["analytical__static_misaligned_ice"]["episodes"]]
    o_mod = [e["return"] for e in results["online__static_misaligned_ice"]["episodes"]]

    d_orig = [o - a for o, a in zip(o_orig, a_orig)]
    d_mod = [o - a for o, a in zip(o_mod, a_mod)]
    did = [dm - do for dm, do in zip(d_mod, d_orig)]

    summary = {
        "parent_run": "apf6-frostbite-d-20261209-rep3-a01",
        "parent_policy_sha256_12": hashlib.sha256(FROZEN_POLICY.read_bytes()).hexdigest()[:12],
        "seeds": SEEDS,
        "cap_frames": CAP_FRAMES,
        "cells": {k: {kk: vv for kk, vv in v.items() if kk != "episodes"} for k, v in results.items()},
        "paired_contrasts": {
            "online_minus_analytical_original": {
                "mean": statistics.mean(d_orig),
                "sd": statistics.stdev(d_orig),
                "wins_online": sum(1 for x in d_orig if x > 0),
                "wins_analytical": sum(1 for x in d_orig if x < 0),
                "p_two_sided": exact_sign_flip_p(d_orig),
            },
            "online_minus_analytical_static_misaligned_ice": {
                "mean": statistics.mean(d_mod),
                "sd": statistics.stdev(d_mod),
                "wins_online": sum(1 for x in d_mod if x > 0),
                "wins_analytical": sum(1 for x in d_mod if x < 0),
                "p_two_sided": exact_sign_flip_p(d_mod),
            },
            "did_online_advantage_under_shift": {
                "mean": statistics.mean(did),
                "sd": statistics.stdev(did),
                "positive_n": sum(1 for x in did if x > 0),
                "p_two_sided": exact_sign_flip_p(did),
            },
        },
    }
    (OUT_DIR / "RESULTS.json").write_text(json.dumps(summary, indent=2))
    print("\n=== PAIRED CONTRASTS ===")
    print(json.dumps(summary["paired_contrasts"], indent=2))


if __name__ == "__main__":
    main()
