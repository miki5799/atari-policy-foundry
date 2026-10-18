#!/usr/bin/env python3
"""Reproduce the completed six-pair figure; no model or game execution.

Run from any directory: python /path/to/figures/plot_info_replication.py
Requires Matplotlib (rendered with 3.11.1); all other imports are standard library.
Reads the adjacent versioned RESULT.json, checks its identity and paired values,
then writes info_replication.svg and info_replication.png beside this script.
The earlier one-pair pilot is excluded. No uncertainty interval is estimated.
"""

import hashlib
import json
import math
import os
from pathlib import Path
from statistics import fmean
import tempfile

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "info-replication-mpl"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

FIGURES = Path(__file__).resolve().parent
SOURCE = FIGURES.parent / "diagnostics/info-replication-v1/RESULT.json"
SOURCE_SHA256 = "61f3840f6bc927304d5514b4057f6923501c926aa1ee0ebbe6dbda1c7e2e378f"
SCALAR, TRAJECTORY, SUMMARY = "#0072B2", "#D55E00", "#6A3D9A"


def load_pairs():
    payload = SOURCE.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SOURCE_SHA256:
        raise ValueError("Source differs from the versioned completed six-pair result")
    result = json.loads(payload)
    pairs = sorted(result["pairs"], key=lambda row: row["pair"])
    assert [row["pair"] for row in pairs] == list(range(1, 7))
    assert not result["prior_pilot"]["included_in_aggregation"]
    assert result["delivery"]["valid_current_policies"] == 12
    assert result["delivery"]["natural_final_episodes"] == 24
    for row in pairs:
        assert row["status"] == "complete" and len(row["final_seeds"]) == 2
        for arm in ("scalar", "trajectory"):
            returns = row[f"{arm}_returns"]
            assert len(returns) == 2 and all(math.isfinite(v) for v in returns)
            assert math.isclose(fmean(returns), row[f"{arm}_mean"])
        assert math.isclose(row["trajectory_mean"] - row["scalar_mean"],
                            row["trajectory_minus_scalar_mean"])
    differences = [row["trajectory_minus_scalar_mean"] for row in pairs]
    mean = fmean(differences)
    assert math.isclose(mean, result["descriptive_statistics"]
                        ["trajectory_minus_scalar_pair_mean"]["mean"])
    print(f"Verified 12 policy means / 24 nested returns; T−S = {differences}; mean = {mean:.8f}")
    return pairs, mean


def main():
    pairs, mean = load_pairs()
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "svg.fonttype": "none", "svg.hashsalt": "info-replication-six-pairs-v1"})
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.6, 4.9), sharey=True,
                                     gridspec_kw={"width_ratios": [1.12, 1]})
    fig.subplots_adjust(left=0.075, right=0.97, top=0.73, bottom=0.27, wspace=0.19)
    for row in pairs:
        y, s, t = row["pair"], row["scalar_mean"], row["trajectory_mean"]
        left.plot([s, t], [y, y], color="#BBBBBB", linewidth=1.6, zorder=1)
        for value, color, marker, offset in [(s, SCALAR, "o", -14), (t, TRAJECTORY, "^", 8)]:
            left.scatter(value, y, color=color, marker=marker, s=48, zorder=3)
            left.annotate(f"{value:g}", (value, y), xytext=(0, offset),
                          textcoords="offset points", ha="center", fontsize=8.5, color=color)
        difference = row["trajectory_minus_scalar_mean"]
        right.plot([0, difference], [y, y], color="#BBBBBB", linewidth=1.6, zorder=1)
        right.scatter(difference, y, color="#333333", marker="D", s=35, zorder=3)
        right.annotate(f"{difference:+g}", (difference, y), xytext=(0, 8),
                       textcoords="offset points", ha="center", va="bottom", fontsize=9)
    left.set_yticks(range(1, 7), [f"Pair {i}" for i in range(1, 7)])
    left.set_ylim(6.65, 0.35)
    left.set_xlim(-85, 1380)
    left.set_xticks([0, 250, 500, 750, 1000, 1250])
    left.set_xlabel("Policy mean raw return (two final starts)", labelpad=10)
    left.set_title("A  Paired policy means", loc="left", fontsize=11, weight="bold", pad=40)
    right.set_xlim(-340, 1050)
    right.set_xticks([-250, 0, 250, 500, 750, 1000])
    right.axvline(0, color="#444444", linewidth=1.1, zorder=0)
    right.axvline(mean, color=SUMMARY, linewidth=1.4, linestyle="--", zorder=2)
    right.text(mean, 1.07, f"Descriptive mean: {mean:+.2f}",
               transform=right.get_xaxis_transform(), ha="center", color=SUMMARY, fontsize=9)
    right.set_xlabel("Trajectory − Scalar (raw return points)", labelpad=10)
    right.set_title("B  Six paired differences", loc="left", fontsize=11, weight="bold", pad=40)
    for ax in (left, right):
        ax.grid(axis="x", color="#E8E8E8", linewidth=0.6)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0, pad=10)
        ax.tick_params(axis="x", labelsize=9)
    handles = [Line2D([], [], color=c, marker=m, linestyle="none", markersize=6, label=label)
               for c, m, label in [(SCALAR, "o", "Scalar"), (TRAJECTORY, "^", "Trajectory")]]
    left.legend(handles=handles, loc="lower left", bbox_to_anchor=(-0.02, 1.03),
                ncol=2, frameon=False, fontsize=9, handletextpad=0.4)
    fig.suptitle("Information access: six completed learner pairs", y=0.97, fontsize=14)
    fig.text(0.5, 0.90, "King Kong / JAXAtari · GPT-6.1-Sol / xhigh", ha="center", fontsize=10)
    fig.text(0.5, 0.065,
             "n = 6 learner pairs (12 fresh runs); F2 episodes are nested within each run.\n"
             "All 24 finals ended naturally. Earlier one-pair pilot excluded; no CI or significance test.",
             ha="center", fontsize=9, linespacing=1.6)
    fig.savefig(FIGURES / "info_replication.svg", metadata={"Date": None})
    fig.savefig(FIGURES / "info_replication.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
