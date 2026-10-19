#!/usr/bin/env python3
"""Read retained JSON and frozen policy bytes; export the supervisor snapshot.

This utility never imports a game, policy, evaluator or learner. Plotting uses
matplotlib only. Raw run directories are deliberately not shipped with the
review snapshot. Run with --source-repo pointing to the retained working copy.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import statistics

from export_run_artifacts import discover_runs, logical_bytes, logical_exists, source_root


SNAPSHOT_DATE = "2026-10-08"
COHORT = {
    "frostbite": "jaxatari-frostbite-v412-20m-gpt61-sol-xhigh-20261005-01",
    "seaquest": "jaxatari-seaquest-v412-20m-gpt61-sol-xhigh-20261005-01",
    "mspacman": "jaxatari-mspacman-v412-20m-gpt61-sol-xhigh-20261007-01",
    "donkeykong": "jaxatari-donkeykong-v412-20m-gpt61-sol-xhigh-20261007-01",
    "kingkong": "jaxatari-kingkong-v412-20m-gpt61-sol-xhigh-20261007-01",
    "kangaroo": "jaxatari-kangaroo-v412-20m-gpt61-sol-xhigh-20261005-01",
}
NAMES = {"frostbite": "Frostbite", "seaquest": "Seaquest", "mspacman": "Ms. Pac-Man",
         "donkeykong": "Donkey Kong", "kingkong": "King Kong", "kangaroo": "Kangaroo"}
CONFIG_KEYS = ("game", "branch", "source_commit", "upstream_commit", "backend",
               "scaffold_version", "model", "reasoning_effort", "run_kind",
               "learning_seconds", "native_frame_budget", "observation_version",
               "action_repeat", "sticky_probability", "random_noop_start",
               "native_seed_mapping", "diagnostic_access", "evaluation_max_decisions",
               "evaluation_episode_timeout_seconds")
EPISODE_KEYS = ("seed", "status", "return", "decisions", "native_frames", "outcome",
                "maximum_level", "conflicting_flag_decisions")
RESULT_KEYS = ("completed_returns_mean", "completed_returns_median", "completed_returns_iqm",
               "natural_returns_mean", "full_natural_episodes", "guard_censored",
               "frozen_policy_unchanged", "final_panel_incomplete")
STATUS_KEYS = ("state", "started_at", "learning_deadline", "learning_finished_at",
               "finished_at", "updated_at", "learner_exit_code", "learning_budget_exhausted",
               "evaluation_completed", "final_panel_incomplete", "error", "note",
               "cancellation_reason", "stopped_at", "cancelled_at")


def read(path: Path):
    return json.loads(logical_bytes(path, path.parent)) if logical_exists(path, path.parent) else {}


def sha(path: Path):
    return hashlib.sha256(logical_bytes(path, path.parent)).hexdigest()


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def selected_fields(data, keys):
    return {key: data.get(key) for key in keys}


def assert_no_personal_paths(value):
    assert not re.search(r'''(?:^|[\s'"])/(?:Users|home|private)/|[A-Za-z]:\\\\''', str(value)), "Machine-specific path in export"


def fmt(value):
    return f"{value:,.2f}".rstrip("0").rstrip(".") if isinstance(value, (int, float)) else "—"


def category(state):
    if state in ("completed", "completed_with_limitations"):
        return "completed"
    if state and "cancel" in state:
        return "cancelled"
    if state and ("fail" in state or state == "interrupted"):
        return "failed"
    return "recorded-active-or-unknown"


def supervisor_snapshot_runs(runs, storage_rows):
    """Keep the historical JAXAtari snapshot separate from other families."""
    return {rid: path for rid, path in runs.items() if not storage_rows[rid] or
            (storage_rows[rid].get("kind") in {"research_run", "archived_research_run"}
             and storage_rows[rid].get("family") != "ocatari-v0")}


def provenance(root: Path, source: Path):
    result = {}
    for name in ("config.json", "private/status.json", "private/result.json",
                 "private/frozen/freeze.json", "private/run-identity.json"):
        path = root / name
        if logical_exists(path, source):
            result[name] = {"path": path.relative_to(source).as_posix(), "sha256": sha(path)}
    return result


def catalog_row(root: Path, source: Path):
    config, status, result = (read(root / name) for name in
                              ("config.json", "private/status.json", "private/result.json"))
    freeze = read(root / "private/frozen/freeze.json")
    episodes = result.get("episodes", [])
    row = {
        "run_id": config.get("run_id") or root.name,
        "configuration": selected_fields(config, CONFIG_KEYS),
        "recorded_status": selected_fields(status, STATUS_KEYS),
        "status_category": category(status.get("state")),
        "learning_frames_charged": status.get("budget", {}).get("charged_native_frames"),
        "learning_frames_completed": status.get("budget", {}).get("completed_native_frames"),
        "effective_evaluation_seeds": config.get("evaluation_seeds", []),
        "recorded_episode_count": len(episodes),
        "episode_outcomes": dict(Counter(str(e.get("outcome", "not-recorded")) for e in episodes)),
        "episode_statuses": dict(Counter(str(e.get("status", "not-recorded")) for e in episodes)),
        "recorded_metrics": selected_fields(result, RESULT_KEYS),
        "policy_sha256": freeze.get("policy_sha256"),
        "source_metadata": provenance(root, source),
    }
    assert_no_personal_paths(row)
    return row


def export_cohort(root: Path, source: Path, output: Path, game: str):
    row = catalog_row(root, source)
    config = read(root / "config.json")
    result = read(root / "private/result.json")
    freeze = read(root / "private/frozen/freeze.json")
    identity = read(root / "private/run-identity.json")
    episodes = [selected_fields(e, EPISODE_KEYS) for e in result.get("episodes", [])]
    returns = [e["return"] for e in episodes if e["status"] == "completed"]
    assert row["status_category"] == "completed", root.name
    assert sorted(config["evaluation_seeds"]) == sorted(e["seed"] for e in episodes)
    assert statistics.mean(returns) == result["completed_returns_mean"]
    assert statistics.median(returns) == result["completed_returns_median"]
    assert result.get("frozen_policy_unchanged") is True
    manifest = freeze["policy_manifest"]
    copied = {}
    for name, expected in manifest["files"].items():
        relative = Path(name)
        assert not relative.is_absolute() and ".." not in relative.parts
        policy = root / "private/frozen/policy-sources" / relative
        if not logical_exists(policy, source):
            policy = root / "private/frozen" / relative
        assert sha(policy) == expected, policy
        content = logical_bytes(policy, source).decode("utf-8")
        assert_no_personal_paths(content)
        target = output / "results" / game / "policy" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(logical_bytes(policy, source))
        copied[name] = {"path": target.relative_to(output).as_posix(), "sha256": expected}
    notes = ["One independent learner run; evaluation episodes are not independent learner replications.",
             "JAXAtari semantic observations; no ALE equivalence or published-method ranking."]
    if game == "frostbite":
        notes.append("Post-hoc environment correction to frostbranch-fix@654b5bb; original consumed 20-seed panel replayed, frozen policy unchanged. No untouched-panel claim.")
    if game == "kangaroo":
        notes.append("One deterministic 20M-frame horizon return, not a natural game-over return. Original 20-seed panel was retrospectively reduced to the first completed seed in scheduled order; original failures/cancellations remain retained.")
    row.update({
        "episodes": episodes,
        "final_returns": returns,
        "frozen_source_identity": selected_fields(identity, ("commit", "dirty", "upstream_commit", "python")),
        "policy_manifest": manifest,
        "policy_files": copied,
        "frozen_at": freeze.get("frozen_at"),
        "evaluation_upstream_commit": result.get("evaluation_revision", {}).get("upstream_commit", config.get("upstream_commit")),
        "notes": notes,
    })
    if game == "frostbite":
        revision = result["evaluation_revision"]
        row["evaluation_revision"] = selected_fields(revision, (
            "upstream_commit", "upstream_branch", "source_commit", "original_upstream_commit",
            "policy_sha256", "panel_status"))
        row["correction_evidence"] = {
            "branch": "analysis/v412-20m-evaluator-20261005",
            "commit": "ce6522b5bbb6698594dbcb9b920f7e13445c09f8",
            "path": "research/jaxatari/analyses/frostbite-final-fix-20261007/RESULT.md",
        }
    if game == "kangaroo":
        row["retained_original_panel"] = {
            "path": (root / "private/panel-reduction-1seed-20261005").relative_to(source).as_posix(),
            "natural_episodes": 0, "horizon_episodes": 6, "policy_failures": 1,
            "user_cancelled_episodes": 2, "unstarted_seeds": 11,
            "selection_rule": "first completed seed in originally scheduled order",
        }
    write_json(output / "results" / game / "result.json", row)
    return row


def draw(cohort, output: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, MaxNLocator
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "svg.fonttype": "none", "axes.titleweight": "bold"})
    background, ink, blue, teal, amber = "#f5f7fb", "#182a43", "#345ecb", "#008777", "#cd751c"

    def panel(ax, game, row):
        episodes = sorted(row["episodes"], key=lambda e: e["return"])
        ax.set_facecolor("white")
        ax.set_title(NAMES[game], loc="left", color=ink, fontsize=16, pad=35)
        med = row["recorded_metrics"]["completed_returns_median"]
        ax.text(0, 1.10, f"Median {fmt(med)}", transform=ax.transAxes, color=ink, fontsize=12)
        natural = sum(e["outcome"] == "game_over" for e in episodes)
        detail = f"{len(episodes)} episodes · {natural} natural endings"
        if game == "frostbite": detail += " · corrected environment*"
        if game == "kangaroo": detail = "1 horizon episode · retrospective panel*"
        ax.text(0, 1.025, detail, transform=ax.transAxes, color="#64718a", fontsize=9)
        ax.axhline(med, color=teal, linewidth=1.3, linestyle=(0, (5, 4)), zorder=2)
        for i, ep in enumerate(episodes, 1):
            guard = ep["outcome"] != "game_over"
            ax.scatter([i], [ep["return"]], color=amber if guard else blue,
                       marker="D" if guard else "o", s=42 if guard else 35,
                       edgecolors="white", linewidths=.7, zorder=3)
        ax.set_xlim(.3, 20.7)
        hi = max(e["return"] for e in episodes)
        ax.set_ylim(0, hi * 1.19 if hi else 1)
        ax.set_xticks([1, 5, 10, 15, 20])
        ax.set_xlabel("Episode rank by return", fontsize=9, color="#64718a")
        ax.set_ylabel("Game points", fontsize=9, color="#64718a")
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x/1e6:g}M" if abs(x) >= 1e6 else f"{x/1e3:g}k" if abs(x) >= 1e3 else f"{x:g}"))
        ax.tick_params(length=0, labelsize=9, colors="#64718a", pad=7)
        ax.grid(axis="y", color="#e8edf5", linewidth=.7, zorder=0)
        for spine in ax.spines.values(): spine.set_visible(False)
        if game == "kangaroo":
            ax.text(.32, .46, "20,000,000 native frames\nGuard reached; game still running",
                    transform=ax.transAxes, fontsize=11, color=amber, linespacing=1.6)

    assets = output / "assets/results"
    assets.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(3, 2, figsize=(13.5, 12.2), facecolor=background)
    fig.subplots_adjust(left=.085, right=.965, top=.80, bottom=.105, wspace=.25, hspace=.79)
    fig.text(.075, .953, "Six games. One documented cohort.", fontsize=26, weight="bold", color=ink)
    fig.text(.075, .916, "PRELIMINARY  /  v4.1.2–20M  /  GPT-6.1-Sol · xhigh  /  5–7 October 2026", fontsize=10, color=blue, weight="bold")
    fig.text(.075, .889, "All recorded effective final returns; separate score scales for each game.", fontsize=12, color="#64718a")
    for ax, (game, row) in zip(axes.flat, cohort.items()): panel(ax, game, row)
    fig.text(.075, .052, "● Natural game over     ◆ Frame horizon     – – Median      |      Ranks describe distributions, not learning curves.", fontsize=9, color=ink)
    fig.text(.075, .031, "* Frostbite: corrected simulator, consumed panel replay. Kangaroo: one retrospectively selected horizon episode.", fontsize=9, color="#64718a")
    for suffix in ("svg", "png"):
        fig.savefig(assets / f"cohort.{suffix}", dpi=150, facecolor=background,
                    metadata={"Creator": "Atari Policy Foundry", "Date": SNAPSHOT_DATE} if suffix == "svg" else {"Software": "Atari Policy Foundry"})
    svg = assets / "cohort.svg"
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
    plt.close(fig)
    for game, row in cohort.items():
        fig, ax = plt.subplots(figsize=(8, 4.3), facecolor=background)
        fig.subplots_adjust(left=.13, right=.95, top=.72, bottom=.18)
        panel(ax, game, row)
        fig.savefig(assets / f"{game}.png", dpi=140, facecolor=background)
        plt.close(fig)


def readmes(cohort, context, catalog, output):
    counts = Counter(r["status_category"] for r in catalog)
    overview = """# Preliminary results

**Supervisor review snapshot · 8 October 2026.** These are exploratory results,
provided as placeholders for a later scientific evaluation protocol. They show
what the current policies did under their recorded contracts; they do not
establish a benchmark ranking or a causal advantage of one scaffold.

![Six-game final-return distributions](../assets/results/cohort.png)

The displayed cohort contains the latest completed **v4.1.2–20M / GPT-6.1-Sol /
xhigh** run for each of six games, selected by run date rather than score.
Each learner had a maximum of two hours and 20 million charged native learning
frames. Evaluation used CPU JAXAtari semantic observations, action repeat four,
zero sticky actions, no random startup NOOPs, and a 20-million-frame / two-hour
limit per episode. The caps are allowances, not actual compute spent.

| Game | Final mean | Final median | Natural / horizon | Learning frames used |
| --- | ---: | ---: | ---: | ---: |
"""
    for game, row in cohort.items():
        ep = row["episodes"]
        natural = sum(e["outcome"] == "game_over" for e in ep)
        overview += f"| [{NAMES[game]}]({game}/README.md) | {fmt(row['recorded_metrics']['completed_returns_mean'])} | {fmt(row['recorded_metrics']['completed_returns_median'])} | {natural} / {len(ep)-natural} | {fmt(row['learning_frames_charged'])} |\n"
    overview += """
**Two qualifications belong next to the numbers.** Frostbite uses an unchanged
frozen policy evaluated after a simulator repair; its already consumed original
20-seed panel was deliberately replayed. Kangaroo reports a single deterministic
20-million-frame horizon return after a retrospective panel reduction. It is not
a natural complete-game score; original timeouts and cancellations remain in the
retained evidence. These two revisions are explicit in the per-game records.

Each game has one learner run in this cohort. Twenty evaluation seeds do not
mean twenty independent learner replications, and deterministic games can repeat
the same trajectory. Game score scales differ. Original Atari / ALE parity has
not been established, so no human normalization or external leaderboard is used.
Concurrent CPU load and different simulator revisions also limit comparisons.

## Context and evidence

- [Latest A3.2 context](context/README.md) keeps every matching completed Sol61
  replication, including all three Donkey Kong and King Kong runs. Different
  budgets and contracts make this descriptive context only.
- [Selected cohort JSON](selected-cohort.json) contains complete final score arrays,
  episode outcomes, frozen source identities and metadata checksums.
- [Complete central-run catalog](catalog.json) retains all recorded statuses,
  including failed and cancelled attempts. It covers the central run store,
  not every historical branch, archive or retained source repository.
- Per-game folders contain small, byte-verified frozen policy copies. They are
  readable research artifacts; the raw runtime installations are not bundled.
- [Montezuma transfer diagnosis](montezumarevenge/README.md) is a separate
  environment-fidelity investigation, outside the six-game learner cohort.

"""
    overview += f"Catalog scope: **{len(catalog)} recorded runs** — {counts['completed']} completed, {counts['failed']} failed, {counts['cancelled']} cancelled, and {counts['recorded-active-or-unknown']} recorded as active/unknown. Status labels are retained metadata, not proof that a process is currently running. Missing fields remain null. Historical score summaries may include horizon-limited episodes; their outcome counts remain explicit.\n"
    (output / "results/README.md").write_text(overview)
    for game, row in cohort.items():
        qualifiers = "\n\n".join(row["notes"])
        text = f"""# {NAMES[game]}

**Preliminary · v4.1.2–20M · GPT-6.1-Sol / xhigh.** One fresh learner run,
with a two-hour / 20-million-native-frame learning allowance.

![{NAMES[game]} final returns](../../assets/results/{game}.png)

| Final mean | Final median | IQM | Learning frames used |
| ---: | ---: | ---: | ---: |
| {fmt(row['recorded_metrics']['completed_returns_mean'])} | {fmt(row['recorded_metrics']['completed_returns_median'])} | {fmt(row['recorded_metrics']['completed_returns_iqm'])} | {fmt(row['learning_frames_charged'])} |

{qualifiers}

Run: `{row['run_id']}`. Source: `{row['configuration']['source_commit']}`;
evaluation environment: `{row['evaluation_upstream_commit']}`.
CPU, repeat four, sticky probability zero, no random startup NOOPs.

[Episode returns and provenance](result.json) · [Frozen policy](policy/policy.py) ·
[Six-game overview](../README.md)
"""
        (output / "results" / game / "README.md").write_text(text)
    text = """# A3.2 context

**Descriptive context, not a matched scaffold comparison.** These are all
completed central-store A3.2 / GPT-6.1-Sol / xhigh runs in this snapshot.
Learning allowance: two hours / one million native frames. The final horizon
is 800,000 native frames, versus 20 million in the displayed v4.1.2–20M cohort.
Different prompt/tool contracts and budgets prevent a causal scaffold ranking.
Each row represents one learner; repeated evaluation seeds are not learner
replications. No best replication is selected.

| Game | Run date / repetition | Final mean | Final median | Natural / horizon |
| --- | --- | ---: | ---: | ---: |
"""
    for row in context:
        rid = row["run_id"]
        date_rep = rid.rsplit("-", 2)
        date = date_rep[-2]
        date = f"{date[:4]}-{date[4:6]}-{date[6:8]}"
        game = row["configuration"]["game"]
        outcomes = row["episode_outcomes"]
        text += f"| {NAMES[game]} | {date} / {date_rep[-1]} | {fmt(row['recorded_metrics']['completed_returns_mean'])} | {fmt(row['recorded_metrics']['completed_returns_median'])} | {outcomes.get('game_over',0)} / {outcomes.get('decision_guard',0)} |\n"
    text += "\n[All context records](runs.json) · [Cohort overview](../README.md)\n"
    (output / "results/context/README.md").write_text(text)


def montezuma_diagnostic(source: Path, output: Path):
    report_path = Path("research/evaluations/montezuma-fidelity-pickup-20261007/RESULT.md")
    retained = source / ".local/montezuma-no-sticky-20260924" / report_path
    if not logical_exists(retained, source):
        return
    target = output / "results/montezumarevenge"
    target.mkdir(parents=True, exist_ok=True)
    write_json(target / "diagnostic.json", {
        "schema": 1, "snapshot_date": SNAPSHOT_DATE,
        "kind": "coordinated environment-fidelity diagnosis; not a held-out learner evaluation",
        "source": {
            "branch": "eval/montezuma-jax-transfer-20260924", "commit": "4bfc1d5",
            "path": report_path.as_posix(), "sha256": sha(retained),
        },
        "environment_commit": "a82a2ed788c51014f9ef4228ab9e5632b3538d39",
        "policy": "Unchanged original frozen OCAtari scheduled_route; five dependencies and object adapter unchanged.",
        "episodes": [
            {"environment": "ALE", "return": 38400, "decisions": 5658, "native_frames": 22642,
             "outcome": "natural", "scope": "Full reference reused from previous diagnosis"},
            {"environment": "JAXAtari montezuma-fidelity", "return": 4900, "decisions": 1235,
             "native_frames": 4951, "outcome": "natural", "last_room": 22,
             "scope": "Final environment-corrected diagnostic episode"},
        ],
        "native_player_first_mismatch_frame": 130,
        "first_requested_action_mismatch_decision": 147,
        "matching_initial_requested_actions": 146,
        "limitations": ["Diagnostic consumed/reusable seeds; no untouched panel or independent discovery claim.",
                        "Player geometry, contacts, enemy phase and room-transition differences remain.",
                        "Equal return does not establish equal trajectories or ALE fidelity."],
    })
    (target / "README.md").write_text("""# Montezuma's Revenge: transfer diagnosis

**Separate diagnostic, outside the six-game results cohort.** An unchanged
OCAtari route policy is used to expose differences between ALE and JAXAtari.
The 8 October environment corrections improve pickup timing, selected geometry
and snake cleanup. They do not establish simulator equivalence.

| Recorded episode | Return | Native frames | Ending |
| --- | ---: | ---: | --- |
| Full ALE reference, reused | 38,400 | 22,642 | Natural |
| Corrected JAXAtari diagnostic | 4,900 | 4,951 | Natural, room 22 |

The first **146 requested actions** now match the ALE reference, while the first
native player mismatch still occurs at frame **130**. The policy reaches room 22;
remaining contact, timing and transition differences prevent a fidelity claim.
These are individual diagnostic trajectories, not a fresh held-out comparison.

[Compact diagnostic and source reference](diagnostic.json) · [Results overview](../README.md)
""")


def main():
    global SNAPSHOT_DATE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-repo", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--no-plots", action="store_true")
    parser.add_argument("--snapshot-date", default=date.today().isoformat())
    args = parser.parse_args()
    source, output = source_root(args.source_repo), args.output.resolve()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.snapshot_date):
        raise ValueError("Snapshot date must be YYYY-MM-DD")
    SNAPSHOT_DATE = args.snapshot_date
    if (output / "results").is_dir() and any((output / "results").iterdir()):
        raise ValueError("Existing results are historical snapshots; choose a fresh --output directory")
    runs, storage_rows = discover_runs(source)
    # This reading catalog remains the JAXAtari supervisor cohort. Controlled
    # searches and OCAtari are selected separately via export_run_artifacts
    # --run-id, never folded into the fixed six-game comparison below.
    runs = supervisor_snapshot_runs(runs, storage_rows)
    catalog = [catalog_row(path, source) for rid, path in sorted(runs.items())
               if logical_exists(path / "private/status.json", source)]
    assert catalog, "No retained central-run records found"
    if not set(COHORT.values()).issubset(runs):
        raise ValueError("The fixed scientific cohort is incomplete in the selected source")
    write_json(output / "results/catalog.json", {
        "schema": 1, "snapshot_date": SNAPSHOT_DATE,
        "scope": "Available supervisor research runs discovered in the shared catalog; child attempts, controlled searches and diagnostics are separate evidence.",
        "status_interpretation": "Recorded status only; active labels may be stale. No process inspection performed.",
        "null_interpretation": "Not recorded in selected metadata; no contract equivalence inferred.",
        "status_counts": dict(Counter(r["status_category"] for r in catalog)),
        "runs": catalog,
    })
    cohort = {game: export_cohort(runs[run], source, output, game) for game, run in COHORT.items()}
    context = [r for r in catalog if r["configuration"]["scaffold_version"] == "jaxatari-baseline-A3.2"
               and r["configuration"]["model"] == "gpt-6.1-sol"
               and r["configuration"]["reasoning_effort"] == "xhigh"
               and r["status_category"] == "completed"]
    write_json(output / "results/selected-cohort.json", {
        "schema": 1, "snapshot_date": SNAPSHOT_DATE,
        "selection": "Latest completed v4.1.2-20M GPT-6.1-Sol/xhigh run per game in this six-game cohort, by date; no best-of selection.",
        "cohort": cohort,
    })
    write_json(output / "results/context/runs.json", {"schema": 1, "snapshot_date": SNAPSHOT_DATE, "runs": context})
    readmes(cohort, context, catalog, output)
    montezuma_diagnostic(source, output)
    if not args.no_plots:
        draw(cohort, output)
    print(f"Exported {len(catalog)} central records, {len(cohort)} selected policies, {len(context)} A3.2 context runs.")


if __name__ == "__main__":
    main()
