#!/usr/bin/env python3
"""Plot the two completed probes separately; no model or game execution.

Reproduce from any directory: python /path/to/figures/plot_feedback_probes.py
Requires Matplotlib (rendered with 3.11.1); other imports are standard library.
Reads the adjacent archived RESULT/episode JSON, validates hashes and scoring,
then writes feedback_probes.pdf, .svg and .png beside this script.
Circles/triangles are nested episode measurements, not learner replications.
"""

import hashlib
import json
import math
import os
from pathlib import Path
import tempfile

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "feedback-probes-mpl"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

FIGURES = Path(__file__).resolve().parent
DIAGNOSTICS = FIGURES.parent / "diagnostics"
SOURCES = {
    "feedback-feasibility01": "81b2c7d94a85faec585143c4413e50f7c51ece85de1e4ac55f1ecff8c2b41bbe",
    "feedback-reproducibility01": "884431e2ec165969c062752164baa4b39aac085799a38a31fe1810aea51d3837",
}
COLORS = {"parent": "#666666", "B": "#0072B2", "R": "#D55E00"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_probe(name):
    """Use raw episode returns after checking their indexed byte identities."""
    root = DIAGNOSTICS / name
    payload = (root / "RESULT.json").read_bytes()
    require(hashlib.sha256(payload).hexdigest() == SOURCES[name], f"Changed index: {name}")
    result = json.loads(payload)
    require(result["status"] == "completed", f"Incomplete probe: {name}")
    policies = {}
    frames = 0
    for entry in result["episodes"]:
        policy, panel = entry["policy"], entry["panel_index"]
        raw_path = root / "episodes" / f"{panel}-{policy}" / "episode.json"
        raw_bytes = raw_path.read_bytes()
        require(hashlib.sha256(raw_bytes).hexdigest() == entry["episode_file_sha256"], str(raw_path))
        raw = json.loads(raw_bytes)
        require(raw == entry["native_episode"], f"Index/raw mismatch: {raw_path}")
        require(entry["status"] == "valid" and raw["valid_completed_return"]
                and raw["scoring_eligible"] and not raw["scoring_errors"], str(raw_path))
        require(raw["return"] == entry["valid_return"] and math.isfinite(raw["return"]), str(raw_path))
        require(raw["scoring_contract"]["native_frame_horizon"] == 5000, str(raw_path))
        row = policies.setdefault(policy, {"returns": {}, "seeds": {}})
        require(panel not in row["returns"], f"Duplicate observation: {raw_path}")
        row["returns"][panel] = float(raw["return"])
        row["seeds"][panel] = raw["seed"]
        frames += raw["native_frames"]
    summary = result.get("panel_by_policy", result.get("policy_panels"))
    require(len(result["episodes"]) == result["valid_episodes"], name)
    require(frames == result["actual_native_frames"], name)
    for policy, row in policies.items():
        require(set(row["returns"]) == {1, 2}, f"Incomplete panel: {policy}")
        row["mean"] = sum(row["returns"].values()) / 2
        require(row["mean"] == summary[policy]["mean_return"], f"Mean mismatch: {policy}")
        require(row["seeds"] == policies["parent"]["seeds"], f"Unmatched starts: {policy}")
    pairs = [("B", "R")] if name == "feedback-feasibility01" else [
        (f"pair{i}-B", f"pair{i}-R") for i in range(1, 4)
    ]
    differences = [policies[r]["mean"] - policies[b]["mean"] for b, r in pairs]
    if "pairs" in result:
        require(differences == [p["R_minus_B"] for p in result["pairs"]], name)
    print(f"{name}: {len(result['episodes'])} raw episodes verified; R-B means = {differences}")
    return policies, pairs, differences


def draw_panel(ax, name, title, positions, orders):
    policies, pairs, differences = load_probe(name)
    for (blind, feedback), difference, order in zip(pairs, differences, orders):
        xs = [positions[blind], positions[feedback]]
        ax.plot(xs, [policies[blind]["mean"], policies[feedback]["mean"]],
                color="#777777", linewidth=1.2, zorder=2)
        pair_number = pairs.index((blind, feedback)) + 1
        ax.text(sum(xs) / 2, -0.22, f"Pair {pair_number} ({order})\nΔ mean = {difference:g}",
                transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8.5)
    for policy, x in positions.items():
        row = policies[policy]
        arm = "parent" if policy == "parent" else policy[-1]
        color = COLORS[arm]
        for panel, marker, offset in [(1, "o", -0.17), (2, "^", 0.17)]:
            y = row["returns"][panel]
            ax.scatter(x + offset, y, s=38, marker=marker, facecolors="white",
                       edgecolors=color, linewidths=1.3, zorder=4)
            ax.annotate(f"{y:g}", (x + offset, y), xytext=(0, 7),
                        textcoords="offset points", ha="center", fontsize=8, color=color)
        ax.scatter(x, row["mean"], s=32, marker="D", color=color, zorder=5)
        ax.annotate(f"m={row['mean']:g}", (x, row["mean"]), xytext=(0, -16),
                    textcoords="offset points", ha="center", fontsize=8, color=color)
    ax.axvline((positions["parent"] + positions[pairs[0][0]]) / 2,
               color="#CCCCCC", linewidth=0.8, linestyle="--")
    ax.text(positions["parent"], -0.22, "Measured\nonce/start",
            transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8)
    ax.set_xticks(list(positions.values()), ["Parent" if p == "parent" else p[-1] for p in positions])
    ax.set_xlim(-0.65, max(positions.values()) + 0.65)
    ax.set_ylim(-17, 115)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold", pad=20)
    seeds = ", ".join(str(v) for v in policies["parent"]["seeds"].values())
    ax.text(0, 1.02, f"Common starts: {seeds}", transform=ax.transAxes, fontsize=8, color="#444444")
    ax.grid(axis="y", color="#E5E5E5", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="both", labelsize=9)


def main():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                         "svg.hashsalt": "completed-feedback-probes-v1", "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 5.3), sharey=True,
                             gridspec_kw={"width_ratios": [1, 2.25]})
    fig.subplots_adjust(left=0.065, right=0.985, bottom=0.27, top=0.73, wspace=0.14)
    draw_panel(axes[0], "feedback-feasibility01", "A  Earlier one-pair probe",
               {"parent": 0, "B": 1.5, "R": 2.5}, ["B→R"])
    draw_panel(axes[1], "feedback-reproducibility01", "B  Separate three-pair repetition",
               {"parent": 0, "pair1-B": 1.5, "pair1-R": 2.5, "pair2-B": 4,
                "pair2-R": 5, "pair3-B": 6.5, "pair3-R": 7.5}, ["B→R", "B→R", "R→B"])
    axes[0].set_ylabel("Unmodified JAXAtari raw return")
    fig.suptitle("Completed feedback probes: raw returns and paired policy means", y=0.97, fontsize=13)
    fig.text(0.5, 0.91, "King Kong / JAXAtari · natural termination or 5,000 native frames",
             ha="center", fontsize=10, color="#444444")
    handles = [Line2D([], [], marker=m, linestyle="none", markerfacecolor="white",
                      markeredgecolor="#222222", label=label) for m, label in
               [("o", "Start 1 return"), ("^", "Start 2 return")]]
    handles += [Line2D([], [], marker="D", color="#777777", label="Paired policy means (m)")]
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.88),
               ncol=3, frameon=False, fontsize=9)
    fig.text(0.5, 0.065, "B: blind revision   R: feedback revision   |   One shared parent; episodes nested within policies.\n"
             "Probes remain separate. No pooling, error bars, or causal-effect claim.",
             ha="center", va="center", fontsize=9, linespacing=1.6)
    fig.savefig(FIGURES / "feedback_probes.pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(FIGURES / "feedback_probes.svg", metadata={"Date": None})
    fig.savefig(FIGURES / "feedback_probes.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
