#!/usr/bin/env python3
"""Read fixed retained Publictrace windows; no policy/observer/runtime imports."""
import argparse
import gzip
import hashlib
import json
import platform
import sys
from pathlib import Path


CASES = (
    ("case-0-original", 100001796,
     "aaf1e734960e6662239223fc0e433e6a15f2b9bbd7e0e94af9c25a1c28c88201",
     (436, 953, 1418, 1842, 2543, 2988, 3374, 3841)),
    ("case-3-original", 100001797,
     "0b6b61bce2771c2707e3e4281d43b10e176427537b72b870dce2c30568a63ecd",
     (465, 681, 1144, 1612, 2132, 2471, 2990, 3277, 3895)),
)
PREFIX = 4096
WINDOW = 256


def digest(data):
    return hashlib.sha256(data).hexdigest()


def obj(observation, category):
    return next((item for item in observation["objects"]
                 if item["category"] == category), None)


def hud(observation, category):
    item = obj(observation, category)
    if item is None or type(item["value"]) is not int:
        raise ValueError("Missing/noninteger public HUD: " + category)
    return item["value"]


def window(rows, start):
    initial = rows[start]["observation_before"]
    player = obj(initial, "Player")
    if player is None:
        raise ValueError("Fixed historical activation input lacks Player")
    out = {
        "input_index": start,
        "input_jsonl_line_1based": start + 2,
        "source_input_line_sha256": rows[start]["_line_sha256"],
        "player": player,
        "oxygen": hud(initial, "OxygenBar"),
        "carried": hud(initial, "CollectedDivers"),
        "lives": hud(initial, "Lives"),
        "six_divers_trigger": hud(initial, "CollectedDivers") == 6,
        "low_oxygen_trigger": hud(initial, "OxygenBar") < 10,
        "patrol_at_activation": obj(initial, "SurfaceSubmarine"),
        "window_max_transitions": WINDOW,
        "window_last_allowed_transition": min(start + WINDOW, PREFIX) - 1,
        "missing_player_after_indices": [],
        "life_increase_transition_indices": [],
        "refill_after_indices": [],
        "refill_patrol_absent_after_indices": [],
        "refill_visible_patrol_pairs": [],
        "first_loss_transition": None,
        "first_success_transition": None,
        "first_surface_after_index": None,
        "minimum_public_patrol_gap": None,
        "minimum_gap_after_indices": [],
    }
    outcome = None
    samples = 0
    for index in range(start, min(start + WINDOW, PREFIX)):
        row = rows[index]
        before, after = row["observation_before"], row["observation_after"]
        after_index = index + 1
        samples += 1
        p = obj(after, "Player")
        if p is None:
            out["missing_player_after_indices"].append(after_index)
        old_lives, new_lives = hud(before, "Lives"), hud(after, "Lives")
        if new_lives > old_lives:
            out["life_increase_transition_indices"].append(index)
        loss = new_lives < old_lives
        success = p is not None and p["y"] <= 46 and hud(after, "OxygenBar") >= 63 and hud(after, "CollectedDivers") == 0
        # Include the terminal sample in the descriptive surface interval.
        # A simultaneous loss takes outcome precedence over apparent success.
        if p is not None and p["y"] <= 46:
            out["refill_after_indices"].append(after_index)
            if out["first_surface_after_index"] is None:
                out["first_surface_after_index"] = after_index
            patrol = obj(after, "SurfaceSubmarine")
            if patrol is None:
                out["refill_patrol_absent_after_indices"].append(after_index)
            else:
                gap = max(0, patrol["x"] - (p["x"] + p["width"]),
                          p["x"] - (patrol["x"] + patrol["width"]))
                out["refill_visible_patrol_pairs"].append({"after_index": after_index, "gap": gap})
        if loss:
            out["first_loss_transition"] = index
            outcome = "public-life-loss"
        elif success:
            out["first_success_transition"] = index
            outcome = "public-refill-success"
        elif row["transition"]["terminated"] or row["transition"]["truncated"]:
            outcome = "retained-natural-or-runtime-end-before-window-answer"
        if outcome is not None:
            break
    if outcome is None:
        outcome = "window-expired" if samples == WINDOW else "case-prefix-censored"
    pairs = out["refill_visible_patrol_pairs"]
    if pairs:
        minimum = min(pair["gap"] for pair in pairs)
        out["minimum_public_patrol_gap"] = minimum
        out["minimum_gap_after_indices"] = [pair["after_index"] for pair in pairs if pair["gap"] == minimum]
    end = start + samples - 1
    out.update(outcome=outcome, actual_window_transitions=samples,
               outcome_transition_index=end, outcome_after_index=end + 1,
               outcome_jsonl_line_1based=end + 2,
               source_outcome_line_sha256=rows[end]["_line_sha256"],
               missing_player_is_warning_not_imputed_loss=True,
               case_prefix_censored=outcome == "case-prefix-censored")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retained-cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    source_bytes = Path(__file__).read_bytes()
    report = {
        "schema": "o13-fixed-publictrace-oracle-v1",
        "scope": "Historical Public JSON window facts at the 17 already fixed proposal indices; no policy/observer execution or new utility measurement",
        "proposal_commit": "bacdffb6f4c859b7cabc325ec2d7b6f1b854d5b3",
        "interpreter": {"version": sys.version, "implementation": platform.python_implementation(), "executable": sys.executable},
        "source_sha256": digest(source_bytes),
        "activation_indices_source": "6e0a01c RETAINED_ACTIVATION_SCOPE.json; fixed before this readback, not rediscovered with the new observer",
        "new_runtime_imports_policy_workers_frames_models_auth_registry": 0,
        "case_prefix_input_count": PREFIX,
        "cases": [],
    }
    golden = []
    table = ["# Feste historische Publictrace-Erwartungen", "",
             "Nur vorbereitende Alttrace-Ableitungen; keine privaten Methodencalls oder neue Nutzenmessung.", "",
             "Inputindex und Afterindex sind nullbasiert; Transition d führt zu Afterindex d+1. JSONL-Zeile d+2 ist einsbasiert (Zeile1: Initialzustand).", "",
             "| Fall | Input / Zeile | Trigger6/O2<10 | Patrol | Fenster | Ergebnis / Transition | Refill-Samples | minGap | fehlender Player |", 
             "|---|---:|---|---|---:|---|---:|---:|---:|"]
    for name, seed, expected_sha, starts in CASES:
        path = args.retained_cases / name / "public_trace.jsonl.gz"
        raw = path.read_bytes()
        if digest(raw) != expected_sha:
            raise ValueError("Retained compressed trace identity differs: " + name)
        rows = []
        with gzip.open(path, "rb") as stream:
            initial_line = next(stream)
            initial = json.loads(initial_line)
            for index in range(PREFIX):
                line = next(stream)
                row = json.loads(line)
                if row["observation_before"]["episode_step"] != index or row["observation_after"]["episode_step"] != index + 1:
                    raise ValueError("Unexpected retained input ordering")
                if index and row["observation_before"] != rows[-1]["observation_after"]:
                    raise ValueError("Retained Public chain is discontinuous")
                row["_line_sha256"] = digest(line)
                rows.append(row)
        if initial["initial_observation"] != rows[0]["observation_before"]:
            raise ValueError("Initial retained Public observation differs")
        events = [window(rows, start) for start in starts]
        report["cases"].append({
            "case": name, "seed": seed, "source_trace": str(path),
            "compressed_bytes": len(raw), "compressed_sha256": digest(raw),
            "retained_prefix_native_frames": sum(row["transition"]["native_frames"] for row in rows),
            "historical_activation_n": len(starts), "activations": events,
        })
        for event in events:
            p = event["minimum_public_patrol_gap"]
            table.append(f"| {name} | {event['input_index']} / {event['input_jsonl_line_1based']} | {int(event['six_divers_trigger'])}/{int(event['low_oxygen_trigger'])} | {event['patrol_at_activation'] is not None} | {event['actual_window_transitions']} | {event['outcome']} / {event['outcome_transition_index']} | {len(event['refill_after_indices'])} | {p if p is not None else 'N/A'} | {len(event['missing_player_after_indices'])} |")
            selected = {event["input_index"], event["outcome_transition_index"]}
            if event["first_surface_after_index"] is not None:
                selected.add(event["first_surface_after_index"] - 1)
            if event["minimum_gap_after_indices"]:
                selected.add(event["minimum_gap_after_indices"][0] - 1)
            if event["missing_player_after_indices"]:
                selected.add(event["missing_player_after_indices"][0] - 1)
            for index in sorted(selected):
                golden.append({"case": name, "activation_input_index": event["input_index"],
                               "transition_index": index, "jsonl_line_1based": index + 2,
                               "row": rows[index]})
    (args.output / "ORACLE.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    (args.output / "TABLE.md").write_text("\n".join(table) + "\n")
    payload = b"".join((json.dumps(row, separators=(",", ":"), ensure_ascii=False) + "\n").encode() for row in golden)
    (args.output / "PUBLIC_GOLDEN_ROWS.jsonl.gz").write_bytes(gzip.compress(payload, mtime=0))
    print(json.dumps({"status": "historical-public-readback-only", "fixed_activations": sum(len(c[3]) for c in CASES), "golden_rows": len(golden), "native_frames": 0}))


if __name__ == "__main__":
    main()
