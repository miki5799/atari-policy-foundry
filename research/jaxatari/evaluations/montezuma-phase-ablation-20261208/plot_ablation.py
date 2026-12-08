#!/usr/bin/env python3
"""Render the three-panel causal ablation figure from phase_sweeps_6k.json and eval20_27000.json."""
from __future__ import annotations

import json
import os
import pathlib

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT_DIR = pathlib.Path(__file__).resolve().parent
FIG_DIR = OUT_DIR / "figures"


def main():
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    sweeps = json.loads((OUT_DIR / "phase_sweeps_6k.json").read_text())
    eval20 = json.loads((OUT_DIR / "eval20_27000.json").read_text())

    plt.rcParams.update({
        "font.size": 9.5,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.dpi": 200,
    })

    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.3), constrained_layout=True)

    c_orig = "#1f6feb"
    c_abl = "#d1242f"

    # Panel A: Native NOOP 0..30 (6k decisions)
    ax = axes[0]
    ro = sweeps["native_0_30"]["original"]["rows"]
    ra = sweeps["native_0_30"]["ablated"]["rows"]
    x_no = np.array([r["native_noop"] for r in ro])
    y_orig = np.array([r["return"] / 1000.0 for r in ro])
    y_abl = np.array([r["return"] / 1000.0 for r in ra])

    ax.axvspan(-0.5, 13.5, color="#ffebe9", alpha=0.7, zorder=0, label="Ablated fails keylaser (0–13)")
    ax.plot(x_no, y_orig, "-o", ms=3.5, lw=1.8, color=c_orig, label=f"Original φ=(4(90−x_sk)+4t) mod 128 ({y_orig.mean():.1f}k)")
    ax.plot(x_no, y_abl, "-s", ms=3.5, lw=1.8, color=c_abl, label=f"Ablated φ=(20+4t) mod 128 ({y_abl.mean():.1f}k)")
    ax.axvline(20, color="#6e7781", ls="--", lw=1.0, alpha=0.8)
    ax.text(20.4, 38.0, "c=20 ref\n(seed 0)", fontsize=8, color="#57606a")
    ax.set_title("A. Native NOOP Sweep (0–30 frames, 6k dec)")
    ax.set_xlabel("Initial NOOP native frames")
    ax.set_ylabel("Episode return (×1,000)")
    ax.set_xlim(-0.8, 30.8)
    ax.set_ylim(-2, 66)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(loc="center right", bbox_to_anchor=(0.99, 0.36), fontsize=7.6, frameon=True, framealpha=0.95)

    # Panel B: Full 128-frame cycle (0..124 step 4, 6k decisions)
    ax = axes[1]
    ro2 = sweeps["cycle_128"]["original"]["rows"]
    ra2 = sweeps["cycle_128"]["ablated"]["rows"]
    x_eff = np.array([r["effective_noop"] for r in ro2])
    y_orig2 = np.array([r["return"] / 1000.0 for r in ro2])
    y_abl2 = np.array([r["return"] / 1000.0 for r in ra2])

    ax.axvspan(0, 30, color="#ddf4ff", alpha=0.65, zorder=0, label="Atari NOOP[0,30] band")
    ax.plot(x_eff, y_orig2, "-o", ms=3.5, lw=1.8, color=c_orig, label=f"Original: 32/32 clean ({y_orig2.mean():.1f}k)")
    ax.plot(x_eff, y_abl2, "-s", ms=3.5, lw=1.8, color=c_abl, label=f"Ablated: 4/32 clean ({y_abl2.mean():.1f}k)")
    ax.set_title("B. Full 128-Frame Laser Period (6k dec)")
    ax.set_xlabel("Effective initial NOOP offset (frames, mod 128)")
    ax.set_ylabel("Episode return (×1,000)")
    ax.set_xlim(-3, 127)
    ax.set_xticks([0, 16, 32, 48, 64, 80, 96, 112, 124])
    ax.set_ylim(-2, 66)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(loc="center right", bbox_to_anchor=(0.99, 0.44), fontsize=7.6, frameon=True, framealpha=0.95)

    # Panel C: Held-out 20 eval seeds at 108k frames (27k decisions), sorted by native_noop
    ax = axes[2]
    eo = eval20["eval_20"]["original"]["rows"]
    ea = eval20["eval_20"]["ablated"]["rows"]
    pairs = sorted(zip(eo, ea), key=lambda pr: (pr[0]["native_noop"], pr[0]["seed"]))
    idx = np.arange(len(pairs))
    w = 0.38
    ret_o = np.array([p[0]["return"] / 1000.0 for p in pairs])
    ret_a = np.array([p[1]["return"] / 1000.0 for p in pairs])
    noops_sorted = [p[0]["native_noop"] for p in pairs]

    ax.bar(idx - w / 2, ret_o, width=w, color=c_orig, label=f"Original: {ret_o.mean():.1f}k (20/20 pass)")
    ax.bar(idx + w / 2, ret_a, width=w, color=c_abl, label=f"Ablated: {ret_a.mean():.1f}k (15/20 pass)")
    ax.set_title("C. Held-Out 20 Eval Seeds (108k native frames)")
    ax.set_xlabel("Eval seeds sorted by initial NOOP count")
    ax.set_ylabel("108k-frame return (×1,000)")
    ax.set_xticks(idx)
    ax.set_xticklabels([str(n) for n in noops_sorted], fontsize=7.0, rotation=45)
    ax.set_ylim(0, 245)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(loc="upper right", fontsize=7.6, frameon=True, framealpha=0.95)

    fig.suptitle(
        "Causal Ablation of Discovered Skull-Phase Calibration in Montezuma's Revenge (Arm D)",
        fontsize=11.5,
        fontweight="bold",
    )

    for ext in ("png", "pdf"):
        p = FIG_DIR / f"montezuma_phase_ablation.{ext}"
        fig.savefig(p, bbox_inches="tight")
        print("Wrote", p)


if __name__ == "__main__":
    main()
