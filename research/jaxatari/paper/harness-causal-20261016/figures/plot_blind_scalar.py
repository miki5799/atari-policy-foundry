#!/usr/bin/env python3
"""Plot the six completed Blind/Scalar policy-quality pairs.

Reproduce from any directory: python /path/to/figures/plot_blind_scalar.py
Requires Matplotlib (rendered with 3.11.1); other imports are standard library.
Checks the adjacent versioned RESULT.json and its means before writing
blind_scalar.svg and blind_scalar.png. No model/game calls or cohort pooling.
Pair 3 uses the authorized fresh Blind replacement; delivery failure is not zero.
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
SOURCE = FIGURES.parent / "diagnostics/blind-scalar-v1/RESULT.json"
SOURCE_SHA256 = "0f1db2252f9ab461232458e289de9609ef6f9bbca844a2869ea98a4553920d61"
BLIND, SCALAR, SUMMARY = "#666666", "#0072B2", "#6A3D9A"


def load_pairs():
    payload = SOURCE.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SOURCE_SHA256:
        raise ValueError("Source differs from the completed Blind/Scalar result")
    result = json.loads(payload)
    pairs = sorted(result["pairs"], key=lambda row: row["pair"])
    assert [row["pair"] for row in pairs] == list(range(1, 7))
    assert result["completion"]["quality_policies"] == 12
    assert result["completion"]["valid_final_episodes"] == 24
    assert result["completion"]["episode_end_counts"] == {"natural": 24}
    replacements = [row["pair"] for row in pairs if row["blind_attempt"]
                    == "single_user_authorized_fresh_replacement"]
    assert replacements == [3]
    for row in pairs:
        assert row["status"] == "complete" and len(row["final_seeds"]) == 2
        for arm in ("blind", "scalar"):
            returns = row[f"{arm}_returns"]
            assert len(returns) == 2 and all(math.isfinite(v) for v in returns)
            assert math.isclose(fmean(returns), row[f"{arm}_mean"])
        assert math.isclose(row["scalar_mean"] - row["blind_mean"],
                            row["scalar_minus_blind_mean"])
    differences = [row["scalar_minus_blind_mean"] for row in pairs]
    mean = fmean(differences)
    assert differences == result["primary_descriptive"]["pair_differences"]
    assert math.isclose(mean, result["primary_descriptive"]["mean"])
    print(f"Verified 12 policy means / 24 nested returns; Scalar−Blind = {differences}; mean = {mean:g}")
    return pairs, mean


def main():
    pairs, mean = load_pairs()
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "svg.fonttype": "path", "svg.hashsalt": "blind-scalar-six-pairs-v1"})
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.6, 4.9), sharey=True,
                                     gridspec_kw={"width_ratios": [1.12, 1]})
    fig.subplots_adjust(left=0.075, right=0.97, top=0.73, bottom=0.28, wspace=0.19)
    for row in pairs:
        y, b, s = row["pair"], row["blind_mean"], row["scalar_mean"]
        # Small vertical offsets keep both conditions visible when means tie.
        by, sy = y - 0.055, y + 0.055
        left.plot([b, s], [by, sy], color="#BBBBBB", linewidth=1.6, zorder=1)
        for value, level, color, marker, offset, align in [(b, by, BLIND, "^", -10, "right"),
                                                          (s, sy, SCALAR, "o", 10, "left")]:
            left.scatter(value, level, color=color, marker=marker, s=48, zorder=3)
            left.annotate(f"{value:g}", (value, level), xytext=(offset, 0),
                          textcoords="offset points", ha=align, va="center", fontsize=8.5, color=color)
        difference = row["scalar_minus_blind_mean"]
        right.plot([0, difference], [y, y], color="#BBBBBB", linewidth=1.6, zorder=1)
        right.scatter(difference, y, color="#333333", marker="D", s=35, zorder=3)
        label = f"{difference:+g}" if difference else "0"
        right.annotate(label, (difference, y), xytext=(8, 7),
                       textcoords="offset points", ha="left", va="bottom", fontsize=9)
    left.set_yticks(range(1, 7), [f"Pair {i}" + ("*" if i == 3 else "") for i in range(1, 7)])
    left.set_ylim(6.65, 0.35)
    left.set_xlim(-60, 715)
    left.set_xticks([0, 150, 300, 450, 600])
    left.set_xlabel("Policy mean raw return (two final starts)", labelpad=10)
    left.set_title("A  Paired policy means", loc="left", fontsize=11, weight="bold", pad=40)
    right.set_xlim(-50, 575)
    right.set_xticks([0, 100, 200, 300, 400, 500])
    right.axvline(0, color="#444444", linewidth=1.1, zorder=0)
    right.axvline(mean, color=SUMMARY, linewidth=1.4, linestyle="--", zorder=2)
    right.text(mean, 1.07, f"Descriptive mean: {mean:+.1f}",
               transform=right.get_xaxis_transform(), ha="center", color=SUMMARY, fontsize=9)
    right.set_xlabel("Scalar − Blind (raw return points)", labelpad=10)
    right.set_title("B  Six paired differences", loc="left", fontsize=11, weight="bold", pad=40)
    for ax in (left, right):
        ax.grid(axis="x", color="#E8E8E8", linewidth=0.6)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0, pad=10)
        ax.tick_params(axis="x", labelsize=9)
    handles = [Line2D([], [], color=c, marker=m, linestyle="none", markersize=6, label=label)
               for c, m, label in [(BLIND, "^", "Blind"), (SCALAR, "o", "Scalar")]]
    left.legend(handles=handles, loc="lower left", bbox_to_anchor=(-0.02, 1.03),
                ncol=2, frameon=False, fontsize=9, handletextpad=0.4)
    fig.suptitle("Scalar feedback versus blind revision", y=0.97, fontsize=14)
    fig.text(0.5, 0.90, "King Kong / JAXAtari · GPT-6.1-Sol / xhigh", ha="center", fontsize=10)
    fig.text(0.5, 0.09,
             "n = 6 policy-quality pairs; two nested final episodes per learner.",
             ha="center", va="center", fontsize=9)
    fig.savefig(FIGURES / "blind_scalar.svg", metadata={"Date": None})
    fig.savefig(FIGURES / "blind_scalar.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
