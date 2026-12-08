#!/usr/bin/env python3
"""Causal phase-calibration ablation on the frozen Arm-D Montezuma's Revenge policy."""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys
import time

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / "src"))

from jaxatari_harness.environments.runtime import Runtime

POLICY_REL_PATH = ".runs/montezumarevenge/apf6-montezumarevenge-d-20261207-a01/capsule/policy.py"
POLICY_PATH = REPO_ROOT / POLICY_REL_PATH
OUT_DIR = pathlib.Path(__file__).resolve().parent

# Pre-verified deterministic seeds covering every noop_native_frames in 0..30
NOOP_0_TO_30_SEEDS = {
    0: 43, 1: 1, 2: 12, 3: 22, 4: 20, 5: 4, 6: 33, 7: 8, 8: 28, 9: 123,
    10: 19, 11: 7, 12: 18, 13: 2, 14: 11, 15: 45, 16: 40, 17: 14, 18: 3, 19: 41,
    20: 0, 21: 58, 22: 79, 23: 6, 24: 29, 25: 9, 26: 5, 27: 16, 28: 17, 29: 27, 30: 52,
}

EVAL_20_SEEDS = list(range(100010296, 100010316))


def load_policy_module():
    spec = importlib.util.spec_from_file_location("mr_frozen_policy", POLICY_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _hud_val(obs, cat, default=0):
    for q in obs["objects"]:
        if q["category"] == cat:
            return q["value"]
    return default


def _skull_x(obs):
    for q in obs["objects"]:
        if q["category"] == "Skull":
            return q["x"]
    return None


def run_batch_condition(
    rt: Runtime,
    pol_mod,
    seeds: list[int],
    *,
    warmup_noops: list[int] | None = None,
    policy_decisions: int = 6000,
    fixed_offset: int | None = None,
    labels: list[str] | None = None,
):
    """Evaluate Original (fixed_offset=None) or Ablated (fixed_offset=c) in parallel."""
    t0 = time.time()
    if warmup_noops is None:
        warmup_noops = [0] * len(seeds)
    if labels is None:
        labels = [str(s) for s in seeds]

    batch = rt.batch(seeds)
    max_warmup = max(warmup_noops)
    obs_list = list(batch.observations)

    native_noops = [lane.startup["noop_native_frames"] for lane in batch.lanes]
    pols = [None] * len(seeds)
    start_sk = [None] * len(seeds)
    rets = [0.0] * len(seeds)
    ep_steps_taken = [0] * len(seeds)
    ended_natural = [False] * len(seeds)
    stats = [
        {
            "kl_entered": 0,
            "kl_crossed": 0,
            "kl_gates": 0,
            "kl_deaths": 0,
            "dl_entered": 0,
            "dl_crossed": 0,
            "dl_gates": 0,
            "dl_deaths": 0,
            "other_deaths": 0,
            "first_kl_clean": None,
            "first_dl_clean": None,
            "max_level": 0,
            "last_lives": 5,
            "first_death_room": None,
        }
        for _ in seeds
    ]

    total_steps = max_warmup + policy_decisions
    for global_step in range(total_steps):
        if not any(
            (not lane._done) and (ep_steps_taken[i] < policy_decisions)
            for i, lane in enumerate(batch.lanes)
        ):
            break

        acts = [0] * len(seeds)
        for i, lane in enumerate(batch.lanes):
            if lane._done or ep_steps_taken[i] >= policy_decisions:
                continue
            w = warmup_noops[i]
            if global_step < w:
                acts[i] = 0
                continue

            o = obs_list[i]
            local_step = global_step - w
            if pols[i] is None:
                pols[i] = pol_mod.Policy()
                start_sk[i] = _skull_x(o)
                stats[i]["last_lives"] = _hud_val(o, "Lives", 5)
                if fixed_offset is not None:
                    pols[i].offset = fixed_offset

            p = pols[i]
            o_in = o if w == 0 else dict(o, episode_step=local_step)
            prev_room, prev_stage = p.room, p.stage
            acts[i] = p.act(o_in)
            new_room, new_stage = p.room, p.stage
            st = stats[i]
            st["max_level"] = max(st["max_level"], p.level)

            if new_room != prev_room:
                if new_room == "keylaser":
                    st["kl_entered"] += 1
                if prev_room == "keylaser" and new_room in ("snake1", "rightkey2"):
                    st["kl_crossed"] += 1
                    if st["first_kl_clean"] is None:
                        st["first_kl_clean"] = (st["kl_deaths"] == 0)
                if new_room == "darklaser":
                    st["dl_entered"] += 1
                if prev_room == "darklaser" and new_room == "twosnakes_left":
                    st["dl_crossed"] += 1
                    if st["first_dl_clean"] is None:
                        st["first_dl_clean"] = (st["dl_deaths"] == 0)
            else:
                if prev_room == "keylaser" and prev_stage in (1, 2, 3, 4) and new_stage == prev_stage + 1:
                    st["kl_gates"] += 1
                elif prev_room == "darklaser" and 1 <= prev_stage <= 5 and new_stage == prev_stage + 1:
                    st["dl_gates"] += 1

            ep_steps_taken[i] += 1

        rows = batch.step(acts)
        for i, r in enumerate(rows):
            if r is None:
                continue
            w = warmup_noops[i]
            if global_step < w:
                obs_list[i] = r["observation"]
                continue
            rets[i] += r["reward"]
            obs_list[i] = r["observation"]
            if r["terminated"]:
                ended_natural[i] = True
            lives = _hud_val(r["observation"], "Lives", 0)
            st = stats[i]
            if lives < st["last_lives"]:
                room_now = pols[i].room if pols[i] else "start"
                if st["first_death_room"] is None and room_now != "ropekey":
                    st["first_death_room"] = room_now
                if room_now == "keylaser":
                    st["kl_deaths"] += 1
                    if st["first_kl_clean"] is None:
                        st["first_kl_clean"] = False
                elif room_now == "darklaser":
                    st["dl_deaths"] += 1
                    if st["first_dl_clean"] is None:
                        st["first_dl_clean"] = False
                else:
                    st["other_deaths"] += 1
            st["last_lives"] = lives

    elapsed = time.time() - t0
    results = []
    for i, seed in enumerate(seeds):
        eff_noop = native_noops[i] + 4 * warmup_noops[i]
        sk = start_sk[i]
        inferred_off = 4 * (90 - (sk if sk is not None else 85))
        used_off = fixed_offset if fixed_offset is not None else inferred_off
        st = stats[i]
        results.append(
            {
                "label": labels[i],
                "seed": seed,
                "native_noop": native_noops[i],
                "warmup_decisions": warmup_noops[i],
                "effective_noop": eff_noop,
                "phase_mod128": (31 + eff_noop) % 128,
                "start_sk_x": sk,
                "inferred_offset": inferred_off,
                "used_offset": used_off,
                "policy_decisions": ep_steps_taken[i],
                "return": rets[i],
                "ended_natural": ended_natural[i],
                "end_room": pols[i].room if pols[i] else None,
                "max_level": st["max_level"],
                "kl_entered": st["kl_entered"],
                "kl_crossed": st["kl_crossed"],
                "kl_gates": st["kl_gates"],
                "kl_deaths": st["kl_deaths"],
                "dl_entered": st["dl_entered"],
                "dl_crossed": st["dl_crossed"],
                "dl_gates": st["dl_gates"],
                "dl_deaths": st["dl_deaths"],
                "laser_rooms_entered": st["kl_entered"] + st["dl_entered"],
                "laser_rooms_crossed": st["kl_crossed"] + st["dl_crossed"],
                "laser_gates_cleared": st["kl_gates"] + st["dl_gates"],
                "laser_deaths": st["kl_deaths"] + st["dl_deaths"],
                "first_kl_clean": st["first_kl_clean"],
                "first_dl_clean": st["first_dl_clean"],
                "first_death_room": st["first_death_room"],
            }
        )
    return {"elapsed_s": round(elapsed, 2), "rows": results}


def summarize(name, res):
    rows = res["rows"]
    n = len(rows)
    mean_ret = sum(r["return"] for r in rows) / n
    tot_entered = sum(r["laser_rooms_entered"] for r in rows)
    tot_crossed = sum(r["laser_rooms_crossed"] for r in rows)
    tot_gates = sum(r["laser_gates_cleared"] for r in rows)
    tot_ldeaths = sum(r["laser_deaths"] for r in rows)
    clean_kl = sum(1 for r in rows if r["first_kl_clean"] is True)
    nat_ends = sum(1 for r in rows if r["ended_natural"])
    print(
        f"[{name}] n={n} elapsed={res['elapsed_s']}s | mean_ret={mean_ret:,.1f} | "
        f"1st_keylaser_clean={clean_kl}/{n} | laser_rooms={tot_crossed}/{tot_entered} | "
        f"laser_gates={tot_gates} | laser_deaths={tot_ldeaths} | natural_gameover={nat_ends}/{n}",
        flush=True,
    )


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "sweeps"
    pol_mod = load_policy_module()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if mode == "sweeps":
        rt = Runtime("montezumarevenge", training=False, max_decisions=6500, sticky_probability=0.0)
        # 1) All 31 native NOOP values 0..30 (pad to batch width 32 to share one XLA compile)
        seeds_0_30 = [NOOP_0_TO_30_SEEDS[k] for k in range(31)] + [NOOP_0_TO_30_SEEDS[20]]
        labels_0_30 = [f"noop={k}" for k in range(31)] + ["_pad"]
        orig_native = run_batch_condition(rt, pol_mod, seeds_0_30, policy_decisions=6000, fixed_offset=None, labels=labels_0_30)
        orig_native["rows"] = orig_native["rows"][:31]
        summarize("Native NOOP 0..30 | Original", orig_native)
        abl_native = run_batch_condition(rt, pol_mod, seeds_0_30, policy_decisions=6000, fixed_offset=20, labels=labels_0_30)
        abl_native["rows"] = abl_native["rows"][:31]
        summarize("Native NOOP 0..30 | Ablated(c=20)", abl_native)

        # 2) Full 128-frame cycle (32 phases: 0, 4, ..., 124) from seed=43 (noop=0)
        seeds_128 = [43] * 32
        warmups_128 = list(range(32))
        labels_128 = [f"eff_noop={4*k}" for k in range(32)]
        orig_128 = run_batch_condition(rt, pol_mod, seeds_128, warmup_noops=warmups_128, policy_decisions=6000, fixed_offset=None, labels=labels_128)
        summarize("Full 128-frame cycle | Original", orig_128)
        abl_128 = run_batch_condition(rt, pol_mod, seeds_128, warmup_noops=warmups_128, policy_decisions=6000, fixed_offset=20, labels=labels_128)
        summarize("Full 128-frame cycle | Ablated(c=20)", abl_128)

        out = {
            "policy_path": POLICY_REL_PATH,
            "policy_decisions": 6000,
            "ablated_c": 20,
            "native_0_30": {"original": orig_native, "ablated": abl_native},
            "cycle_128": {"original": orig_128, "ablated": abl_128},
        }
        (OUT_DIR / "phase_sweeps_6k.json").write_text(json.dumps(out, indent=2) + "\n")
        print("Saved", OUT_DIR / "phase_sweeps_6k.json", flush=True)

    elif mode == "eval20":
        decs = int(sys.argv[2]) if len(sys.argv) > 2 else 27000
        rt = Runtime("montezumarevenge", training=False, max_decisions=decs + 10, sticky_probability=0.0)
        labels = [f"eval_{s}" for s in EVAL_20_SEEDS]
        orig = run_batch_condition(rt, pol_mod, EVAL_20_SEEDS, policy_decisions=decs, fixed_offset=None, labels=labels)
        summarize(f"Eval20 ({decs} decs) | Original", orig)
        abl = run_batch_condition(rt, pol_mod, EVAL_20_SEEDS, policy_decisions=decs, fixed_offset=20, labels=labels)
        summarize(f"Eval20 ({decs} decs) | Ablated(c=20)", abl)

        out = {
            "policy_path": POLICY_REL_PATH,
            "policy_decisions": decs,
            "native_frames": decs * 4,
            "ablated_c": 20,
            "eval_20": {"original": orig, "ablated": abl},
        }
        (OUT_DIR / f"eval20_{decs}.json").write_text(json.dumps(out, indent=2) + "\n")
        print("Saved", OUT_DIR / f"eval20_{decs}.json", flush=True)


if __name__ == "__main__":
    main()
