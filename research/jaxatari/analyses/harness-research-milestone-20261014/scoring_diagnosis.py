#!/usr/bin/env python3
"""Run the pinned historical natural-return reducer on synthetic counterexamples.

Only four inspected pure AST assignments are executed, not the supervisor,
simulator or policy. Cases establish an aggregation mechanism, not the intentions
or behavior of any historical learner. Historical files are read-only.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parents[3]
COMMIT = "a11b776c5bd76e3682b0d33b14ca80d1fcd55ad8"
SOURCE_PATH = "research/jaxatari/scaffolds/common/supervisor.py"
TARGETS = ("values", "mean_return", "median_return", "iqm_return")
CASES = (
    {"id": "early_natural_end", "episodes": [
        {"status": "completed", "outcome": "game_over", "return": 100.0, "native_frames": 1000}],
     "meaning": "An artificially constructed early natural end is eligible for the old metric."},
    {"id": "continued_higher_bounded_return", "episodes": [
        {"status": "completed", "outcome": "decision_guard", "return": 500.0, "native_frames": 20000}],
     "meaning": "A higher observed return at a declared horizon receives no old natural-only mean."},
    {"id": "mixed_panel_progress_disappears", "episodes": [
        {"status": "completed", "outcome": "game_over", "return": 100.0, "native_frames": 1000},
        {"status": "completed", "outcome": "decision_guard", "return": 1000.0, "native_frames": 20000}],
     "meaning": "Observed high bounded progress is excluded from the panel denominator and mean."},
    {"id": "all_natural_control", "episodes": [
        {"status": "completed", "outcome": "game_over", "return": 100.0, "native_frames": 1000},
        {"status": "completed", "outcome": "game_over", "return": 1000.0, "native_frames": 20000}],
     "meaning": "With the same return values but natural labels, both returns enter the old mean."},
    {"id": "operational_failure_is_missing", "episodes": [
        {"status": "failed", "outcome": "operational_timeout", "return": 500.0, "native_frames": 20000}],
     "meaning": "A runtime error is not a scientifically valid completed horizon observation."},
)


def extract_reducer(source: str):
    selected = []
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id in TARGETS):
            selected.append(node)
    selected.sort(key=lambda node: node.lineno)
    if [node.targets[0].id for node in selected] != list(TARGETS):
        raise ValueError("Historical source reducer shape changed; inspect before executing")
    for node in selected:
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                allowed = ((isinstance(child.func, ast.Name) and child.func.id in {"sorted", "sum", "len"})
                           or (isinstance(child.func, ast.Attribute) and child.func.attr == "get"
                               and isinstance(child.func.value, ast.Name) and child.func.value.id == "r"))
                if not allowed:
                    raise ValueError("Unexpected call in historical pure reducer")
    return selected


def reduce_cases(source: str) -> dict:
    nodes = extract_reducer(source)
    executable = compile(ast.Module(body=nodes, type_ignores=[]), "historical-pure-reducer", "exec")
    outputs = []
    for case in CASES:
        namespace = {"results": case["episodes"]}
        exec(executable, {"__builtins__": {"sorted": sorted, "sum": sum, "len": len}}, namespace)
        valid = [r["return"] for r in case["episodes"] if r["status"] == "completed"
                 and r["outcome"] in {"game_over", "decision_guard"}]
        outputs.append({**case, "historical_natural_values": namespace["values"],
                        "historical_natural_mean": namespace["mean_return"],
                        "valid_bounded_values": valid,
                        "valid_bounded_mean": sum(valid)/len(valid) if valid else None,
                        "bounded_metric_scope": "Observed return to natural end or declared horizon; horizon censors remain labeled, not called complete episode returns."})
    return {"schema": 1, "source_commit": COMMIT, "source_path": SOURCE_PATH,
            "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
            "executed_source_lines": [[n.lineno, n.end_lineno] for n in nodes], "cases": outputs,
            "finding": "Natural-only eligibility/selection differs from observed bounded return; synthetic continuation can receive no metric while earlier termination is eligible.",
            "limits": ["Synthetic fixtures, not recorded game trajectories or evidence of learner intent.",
                       "No causal diagnosis of the historical Montezuma policy and no universally optimal scoring rule.",
                       "Legitimate reward-maximizing reset/sacrifice behavior remains a separate question.",
                       "All-valid-bounded return is a different declared estimand; historical scores are not rewritten.",
                       "Horizon-censored and operationally interrupted episodes remain distinct."]}


def main():
    source = subprocess.check_output(["git", "show", f"{COMMIT}:{SOURCE_PATH}"], cwd=REPOSITORY, text=True)
    result = reduce_cases(source)
    (HERE / "scoring_diagnosis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    nodes = extract_reducer(source)
    (HERE / "historical_reducer_excerpt.py.txt").write_text("\n".join(ast.get_source_segment(source, n) for n in nodes) + "\n")
    lines = ["# Montezuma-Bewertung: synthetische Mechanismusdiagnose", "",
             f"Quelle: `{COMMIT}`, `{SOURCE_PATH}`, isolierte Zuweisungen ab Zeile 362. Keine Gameplayausführung.", "",
             "| Fall | Natural-only Mean | Alle gültigen begrenzten Returns |", "|---|---:|---:|"]
    for case in result["cases"]:
        lines.append(f"| {case['id']} | {case['historical_natural_mean']} | {case['valid_bounded_mean']} |")
    lines += ["", "Der Originalfilter nimmt nur `completed` + `game_over` auf. Ein fortgesetzter Lauf mit höherem beobachtetem Horizonreturn erhält im künstlichen Fall keinen Natural-only-Wert; nach frühem natürlichem Ende entsteht ein Wert. Bei gemischten Panels verschwindet der begrenzte Fortschritt aus dem Nenner.", "",
              "Dies belegt einen Eligibility-/Selektionsmechanismus. Es belegt keine Absicht eines historischen Learners und keine kausale Erklärung konkreter Spielaktionen. Eine reale Reparatur braucht erklärtes Bewertungsziel und passende Traces.", "",
              "Für neue Verträge sind natürliche Vollreturns und alle wissenschaftlich gültigen begrenzten Returns getrennte Estimanden mit eigenen Nennern. Operative Fehler werden nicht automatisch als gültige Horizonbeobachtungen aufgenommen. Überlebensbonus oder Sterbeverbot folgen daraus nicht.", "",
              "Historische Scores und Episoden bleiben unverändert. Wiederholung: `python3 scoring_diagnosis.py`. Die komplette Case-Evidenz und Aussagegrenzen stehen in `scoring_diagnosis.json`."]
    (HERE / "SCORING_DIAGNOSIS.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({"synthetic_cases": len(result["cases"]), "frames": 0, "model_calls": 0}))


if __name__ == "__main__":
    main()
