#!/usr/bin/env python3
"""Probe original frozen Seaquest vertical-motion estimator without gameplay.

Optional capture samples unambiguous-looking public observation pairs from a
retained development history. Those traces are not attributed to the final
policy. The original final Policy.track is then called on isolated pairs.
This probes an estimator mechanism, not collisions, returns or a repaired skill.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parents[3]
RUN_ID = "jaxatari-seaquest-a32-sol61-xhigh-20261005-01"
POLICY_PATH = f"results/runs/{RUN_ID}/policy/policy.py"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def shark(x, y):
    return {"category": "Shark", "x": x, "y": y, "width": 16, "height": 7,
            "hud": False, "orientation": None, "value": None}


def capture(raw_repository):
    path = raw_repository / ".local/jaxatari/runs" / RUN_ID / "capsule/history1.json"
    rows = json.loads(path.read_text())
    examples = []
    counts = {"positive_dy": 0, "negative_dy": 0}
    for row in rows:
        old = [o for o in row.get("observation", {}).get("objects", []) if o["category"] == "Shark"]
        new = [o for o in row.get("next_observation", {}).get("objects", []) if o["category"] == "Shark"]
        # Avoid multiple-body association ambiguity and obvious respawn/wraps.
        # Physical identity still is not proven without a native object ID.
        if len(old) != 1 or len(new) != 1:
            continue
        a, b = old[0], new[0]
        dy = b["y"] - a["y"]
        if not (0 < abs(dy) < 9 and abs(b["x"] - a["x"]) < 26 and 3 < a["x"] < 157 and 3 < b["x"] < 157):
            continue
        direction = "positive_dy" if dy > 0 else "negative_dy"
        counts[direction] += 1
        if sum(e["direction"] == direction for e in examples) < 3:
            examples.append({"kind": "retained_public_pair", "history_row_index": row["index"],
                             "direction": direction, "recorded_action": row.get("action"),
                             "previous_shark": a, "current_shark": b,
                             "pair_scope": "one observed shark before/after; physical continuity inferred, not native identity proof"})
    return {"schema": 1, "date": "2026-10-14", "trace_source": str(path.relative_to(raw_repository)),
            "trace_sha256": sha(path), "trace_rows": len(rows), "eligible_public_pair_counts": counts,
            "recorded_pairs": examples,
            "trace_policy_attribution": "Unknown from history1.json alone; not claimed to be the final frozen policy's trajectory",
            "synthetic_pairs": [
                {"kind": "synthetic_upward", "previous_shark": shark(50, 72), "current_shark": shark(51, 70)},
                {"kind": "synthetic_downward", "previous_shark": shark(50, 70), "current_shark": shark(51, 72)},
                {"kind": "synthetic_stationary", "previous_shark": shark(50, 70), "current_shark": shark(51, 70)}]}


def original_policy_class(source):
    module = ast.parse(source)
    classes = [node for node in module.body if isinstance(node, ast.ClassDef) and node.name == "Policy"]
    if len(classes) != 1:
        raise ValueError("Expected one frozen Policy class")
    namespace = {}
    # Definitions/constants only are compiled; no source module imports, file
    # loading or policy.act/gameplay calls are executed by this mechanism probe.
    exec(compile(ast.Module(body=classes, type_ignores=[]), "frozen-seaquest-policy-class", "exec"), namespace)
    return namespace["Policy"]


def analyze(repository, inputs):
    path = repository / POLICY_PATH
    artifact = json.loads((repository / "results/runs" / RUN_ID / "artifact.json").read_text())
    if sha(path) != artifact["freeze"]["policy_sha256"]:
        raise ValueError("Original controller bytes differ from retained frozen input identity")
    source = path.read_text()
    Policy = original_policy_class(source)
    cases = []
    for pair in inputs["synthetic_pairs"] + inputs["recorded_pairs"]:
        policy = Policy()
        policy.track([pair["previous_shark"]])
        tracks = policy.track([pair["current_shark"]])
        current, vx, vy = tracks[0]
        dy = current["y"] - pair["previous_shark"]["y"]
        # Exact expression from the original act's Shark prediction (140-144).
        base = min((70.5, 94.5, 118.5, 138.5), key=lambda z: abs(z-current["y"]))
        predictions = [{"native_frame_offset": k,
                        "estimated_y": max(base-3.5, min(base+3.5, current["y"]+vy*k/4))}
                       for k in (0, 4, 8, 24)]
        cases.append({**pair, "observed_pair_dy": dy, "original_estimated_vx": vx,
                      "original_estimated_vy": vy, "original_shark_y_prediction": predictions,
                      "estimator_scope": "Fresh original Policy.track on one isolated observation pair; not a full controller replay"})
    return {"schema": 1, "date": "2026-10-14", "run_id": RUN_ID,
            "original_policy_path": POLICY_PATH, "original_policy_sha256": sha(path),
            "cases": cases, "inputs_sha256": sha(HERE / "seaquest_motion_inputs.json"),
            "finding": "The newer frozen A3.2 Sol6.1 controller contains and uses a nonzero vertical-motion estimate in bounded Shark predictions.",
            "limits": ["This does not prove collision avoidance, model fidelity, return improvement or repair of the historical v4.1.2 behavior.",
                       "Recorded observation pairs may come from an earlier development candidate; no final-policy trace attribution.",
                       "A single public shark does not supply a native identity guarantee.",
                       "Isolated-pair state differs from fully accumulated controller memory; continuous-policy and collision evidence remain needed.",
                       "Lane clipping and association thresholds are mechanism assumptions, not verified Seaquest dynamics.",
                       "No policy mutation, simulator step, model call or new reservation."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-raw-repository", type=Path)
    args = parser.parse_args()
    if args.capture_raw_repository:
        inputs = capture(args.capture_raw_repository)
        (HERE / "seaquest_motion_inputs.json").write_text(json.dumps(inputs, ensure_ascii=False, indent=2) + "\n")
    inputs = json.loads((HERE / "seaquest_motion_inputs.json").read_text())
    result = analyze(REPOSITORY, inputs)
    (HERE / "seaquest_motion_analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    lines = ["# Seaquest: vertikale Bewegung im neueren Policykandidaten", "",
             f"Quelle: eingefrorene A3.2-Sol6.1-Policy `{RUN_ID}`. Keine neue Policy und keine Spielframes.", "",
             "Die neuere Policy schätzt in `track` vertikale Objektgeschwindigkeit und nutzt sie in der begrenzten Hai-y-Projektion. Synthetische Aufwärts-/Abwärts-/Stillstandspaare und kleine extrahierte öffentliche Entwicklungspaare prüfen genau diesen Mechanismus.", "",
             "| Fall | Öffentlich beobachtetes dy | Geschätztes vy |", "|---|---:|---:|"]
    for case in result["cases"]:
        label = case["kind"] + (f" · row{case['history_row_index']}" if "history_row_index" in case else "")
        lines.append(f"| {label} | {case['observed_pair_dy']} | {case['original_estimated_vy']:.3f} |")
    lines += ["", "Dies belegt einen Mechanismuskandidaten, keinen lokalen Gameplayfix. Die gespeicherte History wird nicht als Finalpolicy-Trajektorie ausgegeben; einzelne öffentliche Paare beweisen keine native Objektidentität. Erfasst sind isolierte Estimatorschritte, keine Kollisionsvermeidung, Controllerleistung oder ALE-Parität.", "",
              "Nächster fachlicher Schritt: vorhandene geeignet zugeordnete Traces auf relevante Gefahrenlagen prüfen; danach gegebenenfalls einen gezielten eigenen Diagnose-/Reparaturvertrag. Die ursprüngliche v4.1.2-Grenze bleibt historisch korrekt, und höhere neue Gesamtscores beantworten sie nicht.", "",
              "Offline reproduzierbar: `python3 seaquest_motion_audit.py`. Kleine öffentliche Inputpaare und ihre Provenienz stehen in `seaquest_motion_inputs.json`; Ergebnisse und Grenzen in `seaquest_motion_analysis.json`."]
    (HERE / "SEAQUEST_MOTION.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({"estimator_cases": len(result["cases"]), "gameplay_frames": 0, "model_calls": 0}))


if __name__ == "__main__":
    main()
