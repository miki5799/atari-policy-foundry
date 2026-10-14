#!/usr/bin/env python3
"""Offline learner-level analysis; no simulator, inference or reservations.

The portable nine-run catalog is the result input. Optional local capture reads
only usage and non-secret runtime identity fields and writes a portable snapshot.
Raw runs, policies, ledgers and historical verification are never modified.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import gzip
import hashlib
import json
import math
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parents[3]
RUNS = tuple(
    f"jaxatari-{game}-a32-sol61-xhigh-20261006-{rep:02d}"
    for game in ("donkeykong", "kingkong") for rep in range(1, 4)
) + tuple(
    f"jaxatari-{game}-v412-20m-gpt61-sol-xhigh-20261007-01"
    for game in ("mspacman", "donkeykong", "kingkong")
)
USAGE_FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
                "output_tokens", "reasoning_output_tokens")
CONTEXT_FIELDS = ("cli_version", "model_catalog_sha256", "model", "multi_agent_version",
                  "disabled_features", "skills_include_instructions", "model_instructions_file")


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path: Path):
    return json.loads(path.read_text())


def write(path: Path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def capture_cost_inputs(raw_repository: Path) -> dict:
    """Extract fixed numeric fields, never transcript/tool text or auth material."""
    rows = []
    for run_id in RUNS:
        private = raw_repository / ".local/jaxatari/runs" / run_id / "private"
        sources = []
        usage = []
        event_types = Counter()
        path = private / "learner-events.jsonl.gz"
        if path.exists():
            sources.append({"path": str(path.relative_to(raw_repository)), "sha256": sha(path)})
            with gzip.open(path, "rt") as stream:
                for line in stream:
                    event = json.loads(line)
                    event_types[str(event.get("type", "unknown"))] += 1
                    if event.get("type") == "turn.completed" and isinstance(event.get("usage"), dict):
                        fields = {k: event["usage"][k] for k in USAGE_FIELDS if k in event["usage"]}
                        if not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0
                                   for v in fields.values()):
                            raise ValueError(f"Invalid numeric usage in {run_id}")
                        usage.append(fields)
        context = {}
        path = private / "learner-context.json"
        if path.exists():
            sources.append({"path": str(path.relative_to(raw_repository)), "sha256": sha(path)})
            context = {k: v for k, v in read(path).items() if k in CONTEXT_FIELDS}
        launch_identity = {}
        path = private / "learner-launch.json"
        if path.exists():
            sources.append({"path": str(path.relative_to(raw_repository)), "sha256": sha(path)})
            launch = read(path)
            launch_identity = {k: launch[k] for k in ("cli_sha256", "model", "reasoning_effort") if k in launch}
        rows.append({"run_id": run_id, "completed_turn_usage": usage,
                     "event_types": dict(event_types), "context_identity": context,
                     "launch_identity": launch_identity, "sources": sources})
    return {"schema": 1, "date": "2026-10-14", "runs": rows,
            "scope": "Whitelist extraction of native completed-turn usage and non-secret identities; no transcript export.",
            "limitations": ["CLI events are not complete effective provider requests.",
                            "Reasoning/cached fields are reported separately, not added again to output/input totals.",
                            "No monetary cost, active compute time or continuous OS contention measurement."]}


def describe(values: list[float]) -> dict:
    if not values:
        return {"n": 0, "mean": None, "median": None, "sample_sd": None}
    mean = statistics.mean(values)
    sd = statistics.stdev(values) if len(values) > 1 else None
    return {"n": len(values), "mean": mean, "median": statistics.median(values),
            "min": min(values), "max": max(values), "sample_sd": sd,
            "coefficient_of_variation": sd / abs(mean) if sd is not None and mean else None}


def learner_uncertainty(values: list[float]) -> dict:
    result = describe(values)
    result["unit"] = "independent learner final-policy mean; never individual final episodes"
    result["t95_interval"] = None
    result["leave_one_learner_out_means"] = []
    if len(values) == 3:
        # t(df=2) CDF: 1/2 + t/(2*sqrt(t*t+2)); invert at 0.975.
        critical = math.sqrt(2 * 0.95**2 / (1 - 0.95**2))
        half_width = critical * result["sample_sd"] / math.sqrt(3)
        result["t95_interval"] = [result["mean"] - half_width, result["mean"] + half_width]
        result["t95_assumption"] = "Illustrative only: iid approximately normal learner means; n=3 cannot substantiate these assumptions. No clipping."
        result["leave_one_learner_out_means"] = [statistics.mean(values[:i] + values[i+1:]) for i in range(3)]
    elif len(values) == 1:
        result["limitation"] = "One learner: between-learner dispersion/interval are not estimable."
    return result


def elapsed(start, end):
    return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds() if start and end else None


def analyze(repository: Path, costs: dict) -> dict:
    cost_by_id = {r["run_id"]: r for r in costs["runs"]}
    rows = []
    sources = []
    for run_id in RUNS:
        path = repository / "results/runs" / run_id / "artifact.json"
        a = read(path)
        sources.append({"path": str(path.relative_to(repository)), "sha256": sha(path)})
        c = a["configuration"]
        f = a["freeze"]
        status = a["recorded_status"]
        episodes = a["final_evaluation"]["aggregate_episodes"]
        valid = [e for e in episodes if e.get("status") == "completed" and isinstance(e.get("return"), (int, float))]
        natural = [e for e in valid if e.get("outcome") == "game_over"]
        budget = f["learning_budget"]
        usage_events = cost_by_id[run_id]["completed_turn_usage"]
        usage_totals = {k: sum(e[k] for e in usage_events)
                        if usage_events and all(k in e for e in usage_events) else None for k in USAGE_FIELDS}
        missing_usage_fields = {k: sum(k not in e for e in usage_events) for k in USAGE_FIELDS}
        rows.append({
            "run_id": run_id, "game": c["game"], "method": "A3.2" if "-a32-" in run_id else "v4.1.2-20M",
            "source_commit": c["source_commit"], "upstream_commit": c["upstream_commit"],
            "policy_sha256": f["policy_sha256"], "run_kind": f.get("run_kind"),
            "configuration": c, "historical_information_contract": f.get("information_contract"),
            "recorded_state": status["state"], "learner_exit_code": f.get("learner_exit_code"),
            "learning_frame_cap": c["native_frame_budget"], "learning_seconds_cap": c["learning_seconds"],
            "charged_learning_frames": budget["charged_native_frames"],
            "completed_learning_frames": budget["completed_native_frames"],
            "frame_cap_consumed_fraction": budget["charged_native_frames"] / c["native_frame_budget"],
            "recorded_learning_elapsed_seconds": elapsed(status.get("started_at"), status.get("learning_finished_at")),
            "recorded_total_elapsed_seconds": elapsed(status.get("started_at"), status.get("finished_at")),
            "final_frame_horizon": c["evaluation_max_decisions"] * c["action_repeat"],
            "final_episodes": len(episodes), "natural_final_episodes": len(natural),
            "valid_bounded_mean": statistics.mean(e["return"] for e in valid) if valid else None,
            "natural_episode_returns": describe([e["return"] for e in natural]),
            "final_frames_used": sum(e.get("native_frames", 0) for e in episodes),
            "episode_seconds_sum": sum(e.get("seconds", 0) for e in episodes),
            "distinct_outcome_summaries": len({(e.get("return"), e.get("native_frames"), e.get("decisions"), e.get("outcome")) for e in episodes}),
            "outcome_summary_limit": "Equal summary fields do not establish equal full trajectories; distinct summaries do not prove seed effects under identical actions.",
            "completed_turn_usage": usage_totals, "completed_usage_turns": len(usage_events),
            "usage_missing_fields": missing_usage_fields,
            "context_identity": cost_by_id[run_id]["context_identity"],
            "launch_identity": cost_by_id[run_id]["launch_identity"],
        })
    cohorts = []
    for method, game in sorted({(r["method"], r["game"]) for r in rows}):
        runs = [r for r in rows if r["method"] == method and r["game"] == game]
        cohorts.append({"method": method, "game": game,
                        "run_ids": [r["run_id"] for r in runs],
                        "learner_final_means": [r["valid_bounded_mean"] for r in runs],
                        "learner_uncertainty": learner_uncertainty([r["valid_bounded_mean"] for r in runs]),
                        "charged_learning_frames": describe([r["charged_learning_frames"] for r in runs]),
                        "learning_elapsed_seconds": describe([r["recorded_learning_elapsed_seconds"] for r in runs]),
                        "usage_totals": {k: sum(r["completed_turn_usage"][k] for r in runs)
                                         if all(r["completed_turn_usage"][k] is not None for r in runs) else None
                                         for k in USAGE_FIELDS}})
    return {"schema": 1, "date": "2026-10-14", "runs": rows, "cohorts": cohorts,
            "input_sources": sources, "cost_inputs_sha256": sha(HERE / "cost_inputs.json"),
            "totals": {"learners": len(rows), "final_episodes": sum(r["final_episodes"] for r in rows),
                       "charged_learning_frames": sum(r["charged_learning_frames"] for r in rows),
                       "final_frames": sum(r["final_frames_used"] for r in rows)},
            "scope": "New offline analysis of existing portable results and whitelist cost snapshot; no historical runtime verification repeated.",
            "limitations": ["All nine learners included without best-replica selection.",
                            "Different methods have different information, learning/final budgets and panels; no causal ranking.",
                            "Three A3.2 learners per game give weak variance evidence; one 20M learner cannot estimate method variance.",
                            "Wall timestamps include waiting, CPU contention and host state; episode-second sums are not wall time.",
                            "Identical Donkey Kong outcome summaries are not 20 independent learner replicas or a proof of trajectory equality.",
                            "Historical baseline freeze omits public history; configuration diagnostic_access is retained rather than silently rewriting freeze."]}


def markdown(data: dict) -> str:
    def usage_number(value):
        return f"{value:,}" if value is not None else "unbekannt"
    lines = ["# Bestandsanalyse auf Learner-Ebene", "", "Stand: 14. Oktober 2026. Alle sechs A3.2-Learner und drei 20M-Ergänzungen sind enthalten.",
             "Keine neuen Modellaufrufe, Frames oder Reservierungen. Historische Runtimeverifikation wird nicht wiederholt.", "",
             "| Run | Finalmean | Lernframes / Cap | Lernwandzeit min | Finalframes | Input / cached / Output |",
             "|---|---:|---:|---:|---:|---:|"]
    for r in data["runs"]:
        u = r["completed_turn_usage"]
        lines.append(f"| {r['run_id']} | {r['valid_bounded_mean']:,.2f} | {r['charged_learning_frames']:,} / {r['learning_frame_cap']:,} | {r['recorded_learning_elapsed_seconds']/60:.2f} | {r['final_frames_used']:,} | {usage_number(u['input_tokens'])} / {usage_number(u['cached_input_tokens'])} / {usage_number(u['output_tokens'])} |")
    lines += ["", "| Kohorte | Learner n | Mittel der Learnermeans | SD zwischen Learnern | CV | Illustrativer t95-Bereich |",
              "|---|---:|---:|---:|---:|---|"]
    for c in data["cohorts"]:
        x = c["learner_uncertainty"]
        sd = f"{x['sample_sd']:,.2f}" if x["sample_sd"] is not None else "nicht schätzbar"
        cv = f"{100*x['coefficient_of_variation']:.1f}%" if x["coefficient_of_variation"] is not None else "—"
        interval = " / ".join(f"{v:,.2f}" for v in x["t95_interval"]) if x["t95_interval"] else "nicht schätzbar"
        lines.append(f"| {c['method']} · {c['game']} | {x['n']} | {x['mean']:,.2f} | {sd} | {cv} | {interval} |")
    lines += ["", "Die t-Bereiche setzen unabhängige annähernd normalverteilte Learnermeans voraus. n=3 belegt diese Annahmen nicht; die Bereiche sind eine illustrative Sensitivitätsangabe, keine bestätigte Abdeckung. Negative Untergrenzen werden nicht versteckt.", "",
              "Donkey Kong hat innerhalb jedes Learners 20 identische Outcomezusammenfassungen; King Kong hat unterschiedliche Zusammenfassungen. Daraus folgt weder Trajektorienidentität noch ein kontrollierter Seedwirkungsnachweis. Die statistische Einheit bleibt der unabhängige Learner.", "",
              "A3.2 und 20M sind kein kontrollierter Vergleich: Informationswege, maximale Lernframes, Finalhorizonte und Panelbedingungen unterscheiden sich. Auch bei gemeinsamem Zeitcap wurden deutlich unterschiedliche tatsächliche Framezahlen genutzt.", "",
              "Usagefelder stammen aus nativen abgeschlossenen CLI-Turns. Cached Input ist kein zusätzlicher Input; Reasoning Output wird nicht erneut zum Output addiert. Eine monetäre Kostenschätzung oder vollständige Providerrequest-Telemetrie wird daraus nicht abgeleitet.", "",
              "Maschinenlesbare Einzelverträge, Unsicherheit, Leave-one-out-Sensitivität und Provenienz: `inventory_analysis.json`. Reproduzierbar offline mit `python3 analyze_inventory.py`; lokale Usageaufnahme optional über `--capture-raw-root REPOSITORY`."]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=REPOSITORY)
    parser.add_argument("--capture-raw-root", type=Path)
    args = parser.parse_args()
    if args.capture_raw_root:
        write(HERE / "cost_inputs.json", capture_cost_inputs(args.capture_raw_root))
    data = analyze(args.repository, read(HERE / "cost_inputs.json"))
    write(HERE / "inventory_analysis.json", data)
    (HERE / "INVENTORY_RESULT.md").write_text(markdown(data))
    print(json.dumps(data["totals"]))


if __name__ == "__main__":
    main()
