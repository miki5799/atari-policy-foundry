#!/usr/bin/env python3
"""Build the static figures for the canonical Atari coding-agent report.

The script intentionally reads the machine-readable registry next to the report.
It writes both vector SVG and 2x-density PNG files into ``figures/generated``.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

MATPLOTLIB_CONFIG = Path(tempfile.gettempdir()) / "atari-report-matplotlib"
MATPLOTLIB_CONFIG.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MATPLOTLIB_CONFIG))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.ticker import FuncFormatter


HERE = Path(__file__).resolve().parent
REPORT_DIR = HERE.parent
DATA_PATH = REPORT_DIR / "data" / "results.json"
OUTPUT_DIR = HERE / "generated"

NAVY = "#17324D"
BLUE = "#2774AE"
CYAN = "#49A6C8"
ORANGE = "#D97904"
GOLD = "#E9B949"
GREEN = "#2B8A6E"
RED = "#C74B50"
PURPLE = "#7656A3"
INK = "#17212B"
MUTED = "#5A6978"
GRID = "#DCE3E8"


def load_data() -> dict:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def configure() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 16,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "axes.edgecolor": GRID,
            "axes.linewidth": 0.8,
            "xtick.color": MUTED,
            "ytick.color": INK,
            "text.color": INK,
        }
    )


def save(fig: plt.Figure, stem: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    svg_path = OUTPUT_DIR / f"{stem}.svg"
    fig.savefig(svg_path, bbox_inches="tight")
    # Matplotlib's SVG path formatter emits trailing spaces on many geometry
    # lines. Normalize them so generated vector figures pass git diff checks.
    svg_text = svg_path.read_text(encoding="utf-8")
    svg_path.write_text(
        "\n".join(line.rstrip() for line in svg_text.splitlines()) + "\n",
        encoding="utf-8",
    )
    fig.savefig(OUTPUT_DIR / f"{stem}.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def box(ax, xy, width, height, title, body, face, edge, title_color=INK):
    x, y = xy
    patch = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.012,rounding_size=0.018",
        facecolor=face,
        edgecolor=edge,
        linewidth=1.5,
    )
    ax.add_patch(patch)
    ax.text(x + 0.018, y + height - 0.035, title, fontsize=11, fontweight="bold", color=title_color, va="top")
    ax.text(x + 0.018, y + height - 0.085, body, fontsize=8.4, color=MUTED, va="top", linespacing=1.35)
    return patch


def arrow(ax, start, end, color=NAVY, connectionstyle="arc3,rad=0", style="-|>", lw=1.7):
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle=style,
            mutation_scale=12,
            linewidth=lw,
            color=color,
            connectionstyle=connectionstyle,
        )
    )


def build_method_loop() -> None:
    fig = plt.figure(figsize=(14, 8))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.04, 0.94, "Counterexample-guided learning as an outer program-synthesis loop", fontsize=18, fontweight="bold", color=NAVY)
    ax.text(0.04, 0.902, "A coding agent acquires mechanics, repairs a program, and deploys a fixed clone-free artifact.", fontsize=10.5, color=MUTED)

    ax.add_patch(FancyBboxPatch((0.025, 0.49), 0.95, 0.35, boxstyle="round,pad=0.012", facecolor="#FFF8EC", edgecolor="#EACB91", linewidth=1.2))
    ax.text(0.045, 0.805, "DISCOVERY PLANE · privileged measurement, not privileged deployment", fontsize=9.5, fontweight="bold", color=ORANGE)

    box(ax, (0.055, 0.56), 0.18, 0.17, "1  Observe", "Death · stall · missed reward\ncapability regression · aliasing", "#FFFFFF", "#D9B56B")
    box(ax, (0.285, 0.56), 0.18, 0.17, "2  Hypothesize", "Mechanic or representation claim\nprediction + falsification test", "#FFFFFF", "#D9B56B")
    box(ax, (0.515, 0.56), 0.18, 0.17, "3  Intervene", "Shortest decisive probe\nclone branch · checkpoint · trace", "#FFFFFF", "#D9B56B")
    box(ax, (0.745, 0.56), 0.18, 0.17, "4  Consolidate", "MECHANICS.md: rule, evidence,\nconfidence, scope, counterevidence", "#FFFFFF", "#D9B56B")

    for x in (0.235, 0.465, 0.695):
        arrow(ax, (x + 0.005, 0.645), (x + 0.045, 0.645), color=ORANGE)

    ax.plot([0.04, 0.96], [0.45, 0.45], color=NAVY, linewidth=1.5, linestyle=(0, (5, 5)))
    ax.text(0.5, 0.462, "INFORMATION FIREWALL", fontsize=9, fontweight="bold", color=NAVY, ha="center", va="bottom")

    ax.add_patch(FancyBboxPatch((0.025, 0.10), 0.95, 0.29, boxstyle="round,pad=0.012", facecolor="#F1F7FB", edgecolor="#A8C7DA", linewidth=1.2))
    ax.text(0.045, 0.355, "ARTIFACT PLANE · declared observations + policy-owned state; sticky actions remain enabled", fontsize=9.5, fontweight="bold", color=BLUE)

    box(ax, (0.07, 0.165), 0.22, 0.13, "5  Compile repair", "Perception · temporal state · dynamics\ngoal machine · skill · numeric parameter", "#FFFFFF", "#9FC2D8")
    box(ax, (0.39, 0.165), 0.22, 0.13, "6  Execute policy", "One forward online controller\nno clone · no seed/RNG · no adaptation", "#FFFFFF", "#9FC2D8")
    box(ax, (0.71, 0.165), 0.22, 0.13, "7  Measure", "Targeted counters → search panel\nfreeze → untouched held-out panel", "#FFFFFF", "#9FC2D8")
    arrow(ax, (0.295, 0.23), (0.385, 0.23), color=BLUE)
    arrow(ax, (0.615, 0.23), (0.705, 0.23), color=BLUE)
    arrow(ax, (0.855, 0.31), (0.14, 0.545), color=RED, connectionstyle="arc3,rad=-0.28", lw=1.8)
    ax.text(0.49, 0.335, "new real counterexample", fontsize=9, color=RED, fontweight="bold", ha="center")
    arrow(ax, (0.82, 0.545), (0.18, 0.31), color=GREEN, connectionstyle="arc3,rad=0.18", style="-|>")
    ax.text(0.48, 0.435, "mechanics compiled into policy", fontsize=8.5, color=GREEN, va="center", ha="center")

    ax.text(0.04, 0.045, "The learner is the coding-agent process across revisions; the deployed policy itself is normally a fixed program.", fontsize=9, color=MUTED)
    save(fig, "method-loop")


def observation_family(text: str) -> str:
    lower = text.lower()
    if lower.startswith("rgb") or "rgb-derived" in lower:
        return "RGB / visually derived"
    if "raw ram observation" in lower:
        return "Mixed / raw RAM"
    return "RAM-extracted objects"


def primary_hns_rows(data: dict) -> list[dict]:
    baselines = data["human_normalization"]["baselines"]
    ids = [
        "gravitar_object",
        "riverraid_rgb",
        "solaris_object",
        "beamrider_rgb",
        "spaceinvaders_mixed",
        "hero_rgb_macro",
        "venture_warden_heldout",
        "bankheist_driver_heldout",
        "pong_symbolic",
        "pitfall_vision_route",
        "privateeye_case_one_heldout",
        "frostbite_ladder_heldout",
        "seaquest_lane_heldout",
        "montezuma_robust_heldout",
        "kangaroo_router_heldout",
        "asterix_rgb_planning",
    ]
    by_id = {row["id"]: row for row in data["results"]}
    rows = []
    for result_id in ids:
        row = dict(by_id[result_id])
        score = row.get("mean")
        if result_id == "pitfall_vision_route":
            score = 7536.0
        random_score = baselines[row["game"]]["random"]
        human_score = baselines[row["game"]]["human"]
        row["hns"] = 100.0 * (score - random_score) / (human_score - random_score)
        row["family"] = observation_family(row["observation"])
        row["marker"] = "o"
        if row["panel"] == "search":
            row["marker"] = "s"
        if "censored" in row.get("endpoint", "") or "censored" in row.get("evidence", ""):
            row["marker"] = "D"
        rows.append(row)
    return rows


def percent_tick(value, _position):
    if value >= 1000:
        return f"{value / 1000:g}k%"
    return f"{value:g}%"


def build_hns(data: dict) -> None:
    rows = sorted(primary_hns_rows(data), key=lambda row: row["hns"])
    colors = {
        "RGB / visually derived": BLUE,
        "RAM-extracted objects": ORANGE,
        "Mixed / raw RAM": PURPLE,
    }
    fig, ax = plt.subplots(figsize=(12.5, 9.5))
    y = list(range(len(rows)))
    ax.axvspan(100, 10000, color="#F1F8F4", zorder=0)
    ax.axvline(100, color=GREEN, linewidth=1.3, linestyle=(0, (4, 4)), zorder=1)
    ax.text(100, len(rows) - 0.2, " human baseline", color=GREEN, fontsize=9, va="top")

    for yi, row in zip(y, rows):
        ax.hlines(yi, 0.5, row["hns"], color=GRID, linewidth=1.0, zorder=1)
        ax.scatter(
            row["hns"],
            yi,
            s=80,
            marker=row["marker"],
            color=colors[row["family"]],
            edgecolor="white",
            linewidth=0.8,
            zorder=3,
        )
        ax.annotate(
            f"{row['hns']:,.1f}%  ·  n={row['n']}",
            (row["hns"], yi),
            xytext=(7, 0),
            textcoords="offset points",
            va="center",
            fontsize=8.5,
            color=INK,
        )

    ax.set_yticks(y, [row["game"] for row in rows])
    ax.set_xscale("log")
    ax.set_xlim(0.5, 17000)
    ax.xaxis.set_major_formatter(FuncFormatter(percent_tick))
    ax.grid(axis="x", color=GRID, linewidth=0.8, which="both")
    ax.set_axisbelow(True)
    ax.set_xlabel("Human-normalized score from panel mean (log scale)")
    ax.set_title("Best preserved clone-free endpoints span four orders of normalized performance", loc="left", color=NAVY, pad=36)
    ax.text(
        0,
        1.008,
        "Observation contracts and evidence strength differ; normalized score does not measure task completion or discovery reproducibility.",
        transform=ax.transAxes,
        fontsize=9.5,
        color=MUTED,
    )

    legend = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=BLUE, markeredgecolor="white", markersize=8, label="RGB / visually derived"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=ORANGE, markeredgecolor="white", markersize=8, label="RAM-extracted objects"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=PURPLE, markeredgecolor="white", markersize=8, label="Mixed / raw RAM"),
        Line2D([0], [0], marker="o", color=INK, linestyle="none", markerfacecolor="none", markersize=7, label="held-out / validation"),
        Line2D([0], [0], marker="s", color=INK, linestyle="none", markerfacecolor="none", markersize=7, label="search-only"),
        Line2D([0], [0], marker="D", color=INK, linestyle="none", markerfacecolor="none", markersize=7, label="censored endpoint"),
    ]
    ax.legend(handles=legend, loc="lower right", frameon=False, fontsize=8.5, ncol=2)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.text(0.01, 0.005, "Human/random baselines: DeepMind DQN Zoo. Pitfall uses ALE return (display score minus the initial 2,000).", fontsize=8, color=MUTED)
    fig.tight_layout(rect=[0.02, 0.03, 0.99, 0.98])
    save(fig, "human-normalized-score")


def build_retention(data: dict) -> None:
    rows = []
    for item in data["search_to_heldout"]:
        row = dict(item)
        row["retention"] = 100.0 * row["heldout_iqm"] / row["search_iqm"]
        rows.append(row)
    rows.sort(key=lambda row: row["retention"])

    fig, ax = plt.subplots(figsize=(11.5, 6.6))
    y = list(range(len(rows)))
    bar_colors = [RED if row["retention"] < 70 else ORANGE if row["retention"] < 90 else GREEN for row in rows]
    bars = ax.barh(y, [row["retention"] for row in rows], color=bar_colors, height=0.58)
    ax.axvline(100, color=NAVY, linewidth=1.3, linestyle=(0, (4, 4)))
    ax.set_yticks(y, [row["game"] for row in rows])
    ax.set_xlim(0, 118)
    ax.set_xlabel("Held-out IQM / search IQM")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_title("Most mechanics-first policies retained search performance; Montezuma did not", loc="left", color=NAVY, pad=36)
    ax.text(
        0,
        1.008,
        "Each label reports search-panel n → held-out n. A ratio above 100% is sampling variation, not evidence of improvement.",
        transform=ax.transAxes,
        fontsize=9.5,
        color=MUTED,
    )
    for bar, row in zip(bars, rows):
        ax.text(
            min(row["retention"] + 1.4, 112),
            bar.get_y() + bar.get_height() / 2,
            f"{row['retention']:.1f}%  ·  n={row['search_n']}→{row['heldout_n']}",
            va="center",
            fontsize=9,
            color=INK,
        )
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.text(0.01, 0.006, "Montezuma: 10/20 held-out episodes were guard-censored; the 27.7% ratio is therefore both alarming and not a clean terminal-return estimate.", fontsize=8, color=MUTED)
    fig.tight_layout(rect=[0.02, 0.04, 0.99, 0.98])
    save(fig, "search-heldout-retention")


def shortened_mechanism(item: dict) -> str:
    labels = {
        "Asterix": "Connected-component player localization",
        "Seaquest": "Empty-hold surfacing transaction",
    }
    if item["game"] in labels:
        return f"{item['game']} · {labels[item['game']]}"
    text = item["mechanism"]
    replacements = {
        "Enter the completed igloo with UP rather than DOWN": "Enter completed igloo with UP",
        "Support-window margin and short drift prediction": "Support margin + drift prediction",
        "Model punch wind-up/recovery and effective distance band": "Punch timing + distance band",
        "Face the monkey before throwing; preserve dodge priority": "Facing before throw + dodge priority",
        "Shoot hostiles after banking chamber treasure": "Post-treasure shooting",
        "Track facing because directional FIRE also moves": "Track facing for directional FIRE",
    }
    return f"{item['game']} · {replacements.get(text, text)}"


def build_repair_effects(data: dict) -> None:
    rows = []
    for item in data["repair_effects"]:
        row = dict(item)
        row["ratio"] = row["after"] / row["before"]
        rows.append(row)
    rows.sort(key=lambda row: row["ratio"])

    fig, ax = plt.subplots(figsize=(12, 7.3))
    y = list(range(len(rows)))
    for yi, row in zip(y, rows):
        color = PURPLE if "single-seed" in row["metric"] else BLUE
        ax.hlines(yi, 1, row["ratio"], color=color, linewidth=3, alpha=0.72)
        ax.scatter(row["ratio"], yi, s=75, color=color, edgecolor="white", linewidth=0.8, zorder=3)
        ax.text(
            row["ratio"] * 1.06,
            yi,
            f"{row['ratio']:.2f}×  ({row['before']:,.0f} → {row['after']:,.0f})",
            va="center",
            fontsize=8.7,
        )
    ax.set_yticks(y, [shortened_mechanism(row) for row in rows])
    ax.set_xscale("log")
    ax.set_xlim(0.9, 26)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:g}×"))
    ax.axvline(1, color=NAVY, linewidth=1.1)
    ax.grid(axis="x", color=GRID, linewidth=0.8, which="both")
    ax.set_axisbelow(True)
    ax.set_xlabel("Observed multiplicative change after a mechanics/representation repair")
    ax.set_title("Large local gains followed discrete discoveries, not threshold sweeps", loc="left", color=NAVY, pad=36)
    ax.text(
        0,
        1.008,
        "Blue: search-panel comparison. Purple: diagnostic single-seed comparison. These are process evidence, not randomized causal effects.",
        transform=ax.transAxes,
        fontsize=9.5,
        color=MUTED,
    )
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout(rect=[0.02, 0.03, 0.99, 0.98])
    save(fig, "mechanics-repair-effects")


def main() -> None:
    configure()
    data = load_data()
    build_method_loop()
    build_hns(data)
    build_retention(data)
    build_repair_effects(data)


if __name__ == "__main__":
    main()
