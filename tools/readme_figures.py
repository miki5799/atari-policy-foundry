#!/usr/bin/env python3
"""Draw the README result figures from the local run store.

Every plotted number is the mean return of one frozen policy on its 20 fresh
evaluation starts, read from `<runs>/<game>/<run>-<suffix>/private/result.json`.
The run lists below are the whole selection: all exploratory gpt-6.1-sol learners
of November 2026 with a complete fresh-start evaluation, 1M native frames and two
hours each. Run on the research machine:

    .venv/bin/python tools/readme_figures.py [--runs .runs] [--out docs/assets]
"""
import argparse
import json
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter  # noqa: E402

GAMES = {"seaquest": "Seaquest", "frostbite": "Frostbite", "mspacman": "Ms. Pac-Man",
         "kingkong": "King Kong", "donkeykong": "Donkey Kong"}
COLOR = dict(zip(GAMES, ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac")))
MARKER = dict(zip(GAMES, ("o", "s", "D", "^", "v")))
INK, MUTED, RULE, BAND = "#0b0b0b", "#52514e", "#d9d8d2", "#ecebe6"

# Learners on the pinned JAXAtari c805a3d (16-19 Nov) and on jaxtari-v1 (27 Nov).
C805 = """s1-b1-seaquest-free-20261116-a02 s1-b1-seaquest-tests-20261116-a02
s2-b1-seaquest-tests-20261116-a01 s2-b1-seaquest-scalar-20261116-a01
custom-s1-b1-seaquest-free-20261118-a01 custom-s1-b1-seaquest-tests-20261118-a01
custom-s2-b1-seaquest-tests-20261118-a03 custom-s2-b1-seaquest-scalar-20261118-a01
classic-seaquest-20261119-a01 custom-classic-seaquest-20261119-a01
s1-b1-frostbite-free-20261119-a02 custom-s1-b1-frostbite-free-20261118-a01
classic-frostbite-20261119-a02 custom-classic-frostbite-20261119-a02
s1-b1-mspacman-free-20261116-a01 s1-b1-mspacman-tests-20261116-a01
s2-b1-mspacman-tests-20261116-a01 s2-b1-mspacman-scalar-20261116-a01
custom-s1-b1-mspacman-free-20261118-a01 custom-s1-b1-mspacman-tests-20261118-a01
custom-s2-b1-mspacman-tests-20261118-a01 custom-s2-b1-mspacman-scalar-20261118-a01
s1-b1-kingkong-free-20261119-a03 custom-s1-b1-kingkong-free-20261119-a02
custom-classic-kingkong-20261119-a02
s1-b1-donkeykong-free-20261119-a02 custom-s1-b1-donkeykong-free-20261119-a02
classic-donkeykong-20261119-a01 custom-classic-donkeykong-20261119-a01""".split()
V1 = """apf-ab-seaquest-a-20261127-a01 apf-ab-seaquest-b-20261127-a01
apf-ab-seaquest-a-r2-20261127-a01 apf-ab-seaquest-b-r2-20261127-a01
apf-ab-frostbite-a-20261127-a01 apf-ab-frostbite-b-20261127-a01
apf-ab-mspacman-a-20261127-a01 apf-ab-mspacman-b-20261127-a01
apf-ab-kingkong-a-20261127-a01 apf-ab-kingkong-b-20261127-a01""".split()

# One change between two contracts that are otherwise equal: (treatment, control).
CHANGES = [
    ("Scalar instead of\ntrajectory feedback", [
        ("s2-b1-seaquest-scalar-20261116-a01", "s2-b1-seaquest-tests-20261116-a01"),
        ("custom-s2-b1-seaquest-scalar-20261118-a01", "custom-s2-b1-seaquest-tests-20261118-a03"),
        ("s2-b1-mspacman-scalar-20261116-a01", "s2-b1-mspacman-tests-20261116-a01"),
        ("custom-s2-b1-mspacman-scalar-20261118-a01", "custom-s2-b1-mspacman-tests-20261118-a01")]),
    ("Interactive sessions\nadded to policy tests", [
        ("s1-b1-seaquest-free-20261116-a02", "s1-b1-seaquest-tests-20261116-a02"),
        ("custom-s1-b1-seaquest-free-20261118-a01", "custom-s1-b1-seaquest-tests-20261118-a01"),
        ("s1-b1-mspacman-free-20261116-a01", "s1-b1-mspacman-tests-20261116-a01"),
        ("custom-s1-b1-mspacman-free-20261118-a01", "custom-s1-b1-mspacman-tests-20261118-a01")]),
    ("Checkpoints added\nto interactive sessions", [
        ("classic-seaquest-20261119-a01", "s1-b1-seaquest-free-20261116-a02"),
        ("custom-classic-seaquest-20261119-a01", "custom-s1-b1-seaquest-free-20261118-a01"),
        ("classic-frostbite-20261119-a02", "s1-b1-frostbite-free-20261119-a02"),
        ("custom-classic-frostbite-20261119-a02", "custom-s1-b1-frostbite-free-20261118-a01"),
        ("custom-classic-kingkong-20261119-a02", "custom-s1-b1-kingkong-free-20261119-a02"),
        ("classic-donkeykong-20261119-a01", "s1-b1-donkeykong-free-20261119-a02"),
        ("custom-classic-donkeykong-20261119-a01", "custom-s1-b1-donkeykong-free-20261119-a02")]),
    ("Shell added\nto native tools", [
        ("apf-ab-seaquest-b-20261127-a01", "apf-ab-seaquest-a-20261127-a01"),
        ("apf-ab-seaquest-b-r2-20261127-a01", "apf-ab-seaquest-a-r2-20261127-a01"),
        ("apf-ab-frostbite-b-20261127-a01", "apf-ab-frostbite-a-20261127-a01"),
        ("apf-ab-mspacman-b-20261127-a01", "apf-ab-mspacman-a-20261127-a01"),
        ("apf-ab-kingkong-b-20261127-a01", "apf-ab-kingkong-a-20261127-a01")]),
    ("gpt-6.2-sol\ninstead of gpt-6.1-sol", [
        ("apf-ab-seaquest-a-g62sol-20261127-a02", "apf-ab-seaquest-a-20261127-a01"),
        ("apf-ab-seaquest-b-g62sol-20261127-a01", "apf-ab-seaquest-b-20261127-a01")]),
    ("Cheaper gpt-6-luna\ninstead of gpt-6.1-sol", [
        ("apf-ab-seaquest-a-g6luna-20261127-a01", "apf-ab-seaquest-a-20261127-a01"),
        ("apf-ab-seaquest-b-g6luna-20261127-a01", "apf-ab-seaquest-b-20261127-a01"),
        ("apf-ab-frostbite-a-g6luna-20261127-a01", "apf-ab-frostbite-a-20261127-a01")]),
    ("A second learner,\nsame contract", [
        ("apf-ab-seaquest-a-r2-20261127-a01", "apf-ab-seaquest-a-20261127-a01"),
        ("apf-ab-seaquest-b-r2-20261127-a01", "apf-ab-seaquest-b-20261127-a01"),
        ("apf-ab-seaquest-a-g6luna-r2-20261127-a01", "apf-ab-seaquest-a-g6luna-20261127-a01")]),
]

# Evaluations on modified games the learner never saw, same simulator and cap as -eval.
MODS = {
    "mspacman": (["s1-b1-mspacman-free-20261116-a01", "s1-b1-mspacman-tests-20261116-a01",
                  "s2-b1-mspacman-tests-20261116-a01", "s2-b1-mspacman-scalar-20261116-a01",
                  "custom-s1-b1-mspacman-free-20261118-a01", "custom-s1-b1-mspacman-tests-20261118-a01",
                  "custom-s2-b1-mspacman-tests-20261118-a01", "custom-s2-b1-mspacman-scalar-20261118-a01"],
                 [("maze2", "Start in\nsecond maze"), ("maze3", "Start in\nthird maze"), ("rgn", "Ghosts move\nat random")]),
    "frostbite": (["s1-b1-frostbite-free-20261119-a02", "custom-s1-b1-frostbite-free-20261118-a01",
                   "classic-frostbite-20261119-a02", "custom-classic-frostbite-20261119-a02"],
                  [("early-bear", "Bear from\nlevel 1"), ("static-misaligned-ice", "Ice rows lined\nup off-centre")]),
}

# ALE references (DQN Zoo human/random; DQN as reported by Wang et al. 2016, 200M frames).
REFERENCES = {"seaquest": (68.4, 42054.7, 5860.6), "frostbite": (65.2, 4334.7, 797.4),
              "mspacman": (307.3, 6951.6, 3085.6)}


def game_of(run):
    return next(g for g in GAMES if g in run)


def score(runs, run, suffix="eval"):
    path = runs / game_of(run) / f"{run}-{suffix}" / "private" / "result.json"
    episodes = json.loads(path.read_text())["episodes"]
    returns = [e["return"] for e in episodes if e["status"] == "completed"]
    assert len(returns) >= 19, (run, suffix, len(returns))
    return statistics.mean(returns)


def style():
    plt.rcParams.update({"font.family": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
                         "font.size": 10.5, "svg.fonttype": "path", "axes.edgecolor": RULE,
                         "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                         "text.color": INK, "axes.spines.top": False, "axes.spines.right": False})


def compact(v, _=None):
    if v >= 1e6:
        return f"{v / 1e6:g}M"
    return f"{v / 1e3:g}k" if v >= 1e3 else f"{v:g}"


def ratio_label(v, _=None):
    return f"×{v:g}" if v >= 1 else f"×1/{1 / v:g}"


def save(fig, path):
    fig.savefig(path, facecolor="white", bbox_inches="tight", pad_inches=0.25, metadata={"Date": None})
    plt.close(fig)


def landing(runs, out):
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    for row, game in enumerate(GAMES):
        y = len(GAMES) - 1 - row
        for group, filled in ((C805, True), (V1, False)):
            xs = [score(runs, r) for r in group if game_of(r) == game]
            ax.scatter(xs, [y + (0.07 if filled else -0.07)] * len(xs), s=46, marker=MARKER[game], zorder=3, linewidths=1.6,
                       facecolors=COLOR[game] if filled else "white", edgecolors=COLOR[game])
        if game in REFERENCES:
            for value, name in zip(REFERENCES[game], ("random", "human", "DQN")):
                ax.plot([value, value], [y - 0.28, y + 0.28], color=MUTED, lw=1.2, zorder=2)
                ax.text(value, y + 0.32, name, ha="center", va="bottom", fontsize=8, color=MUTED)
        else:
            ax.text(40, y, "no ALE reference", va="center", fontsize=8, color=MUTED, style="italic")
    ax.set_xscale("log")
    ax.set_xlim(30, 6e5)
    ax.xaxis.set_major_formatter(FuncFormatter(compact))
    ax.set_yticks(range(len(GAMES)), list(GAMES.values())[::-1])
    ax.set_ylim(-0.6, len(GAMES) - 0.3)
    ax.tick_params(axis="y", length=0, labelsize=10.5, labelcolor=INK)
    ax.grid(axis="x", color=BAND, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Mean return of one frozen policy on 20 fresh starts (log scale)")
    ax.scatter([], [], s=40, c=MUTED, label="JAXAtari c805a3d, 16–19 Nov")
    ax.scatter([], [], s=40, facecolors="white", edgecolors=MUTED, linewidths=1.6, label="jaxtari-v1, 27 Nov")
    ax.plot([], [], color=MUTED, lw=1.2, label="ALE references, another simulator")
    ax.legend(loc="lower right", frameon=False, fontsize=8.5, bbox_to_anchor=(1, 1.0), ncol=3)
    save(fig, out / "landing.svg")


def changes(runs, out):
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    spread = max(max(score(runs, a) / score(runs, b), score(runs, b) / score(runs, a))
                 for a, b in CHANGES[-1][1])
    ax.axvspan(1 / spread, spread, color=BAND, zorder=0)
    ax.axvline(1, color=MUTED, lw=1, zorder=1)
    ax.text(1.3e-3, 0, f"Shaded: the largest gap between two learners\nunder one contract (×{spread:.1f} either way)",
            ha="left", va="center", fontsize=8, color=MUTED)
    seen = set()
    for row, (label, pairs) in enumerate(CHANGES):
        y = len(CHANGES) - 1 - row
        for k, (treatment, control) in enumerate(pairs):
            game = game_of(treatment)
            offset = (k - (len(pairs) - 1) / 2) * 0.09
            ax.scatter(score(runs, treatment) / score(runs, control), y + offset, s=46, marker=MARKER[game],
                       color=COLOR[game], edgecolors="white", linewidths=1, zorder=3,
                       label=GAMES[game] if game not in seen else None)
            seen.add(game)
    ax.set_xscale("log")
    ax.set_xlim(1e-3, 20)
    ax.xaxis.set_major_locator(LogLocator(base=10))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.xaxis.set_major_formatter(FuncFormatter(ratio_label))
    ax.set_yticks(range(len(CHANGES)), [c[0] for c in CHANGES][::-1])
    ax.set_ylim(-0.6, len(CHANGES) - 0.4)
    ax.tick_params(axis="y", length=0, labelsize=9.5, labelcolor=INK)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Fresh-start mean with the change ÷ without it (log scale)\none mark per matched pair of learners")
    handles, names = ax.get_legend_handles_labels()
    order = [names.index(GAMES[g]) for g in GAMES if GAMES[g] in names]
    ax.legend([handles[i] for i in order], [names[i] for i in order], loc="lower left",
              frameon=False, fontsize=8.5, ncol=5, bbox_to_anchor=(0, 1.0))
    save(fig, out / "changes.svg")


def mods(runs, out):
    widths = [len(m[1]) for m in MODS.values()]
    fig, axes = plt.subplots(1, len(MODS), figsize=(8.6, 3.4), sharey=True,
                             gridspec_kw={"width_ratios": widths, "wspace": 0.08})
    for ax, (game, (policies, variants)) in zip(axes, MODS.items()):
        ax.axhline(1, color=MUTED, lw=1, zorder=1)
        for i, (suffix, _) in enumerate(variants):
            values = [score(runs, p, f"mod-{suffix}") / score(runs, p) for p in policies]
            xs = [i + (k - (len(values) - 1) / 2) * 0.07 for k in range(len(values))]
            ax.scatter(xs, values, s=40, marker=MARKER[game], color=COLOR[game],
                       edgecolors="white", linewidths=1, zorder=3)
        ax.set_xticks(range(len(variants)), [v[1] for v in variants], fontsize=9, color=INK)
        ax.set_xlim(-0.6, len(variants) - 0.4)
        ax.set_title(GAMES[game], fontsize=10.5, loc="left", color=INK)
        ax.tick_params(axis="x", length=0)
    axes[0].set_yscale("log")
    axes[0].set_ylim(0.05, 8)
    axes[0].yaxis.set_major_formatter(FuncFormatter(ratio_label))
    axes[0].yaxis.set_minor_formatter(NullFormatter())
    axes[0].set_yticks([0.1, 0.25, 0.5, 1, 2, 4])
    axes[0].yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    axes[0].set_ylabel("Modified ÷ original game")
    for ax in axes[1:]:
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    save(fig, out / "modified-games.svg")


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, default=root / ".runs")
    parser.add_argument("--out", type=Path, default=root / "docs" / "assets")
    args = parser.parse_args()
    style()
    landing(args.runs, args.out)
    changes(args.runs, args.out)
    mods(args.runs, args.out)


if __name__ == "__main__":
    main()
