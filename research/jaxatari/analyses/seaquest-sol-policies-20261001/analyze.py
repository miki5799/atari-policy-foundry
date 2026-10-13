"""Offline audit of retained Seaquest policies and public development histories.

No environment imports, reset/step calls, or new panel consumption.
"""
import argparse
import gzip
import hashlib
import json
import pathlib
import shutil
import sqlite3
import statistics
import tempfile
import zlib
from collections import Counter


RUNS = {
    "sol61_a2": ("jaxatari-seaquest-a2-gpt61-sol-xhigh-20261001-01", ["validation_b.json"]),
    "sol61_v412": ("jaxatari-seaquest-v412-gpt61-sol-xhigh-20261001-01", [
        "eval_v5_small.json", "eval_v5_rest.json", "broad_v5.json",
        "final_v5_67.json", "final_v5_8.json", "final_v5_9.json"]),
    "sol56_a2": ("jaxatari-seaquest-a2-sol-xhigh-20261001-01", [
        "v8_subset.json", "val_b_v8.json", "v8_tail.json"]),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fields(obs):
    hud = {o["category"]: o["value"] for o in obs["objects"] if o["hud"]}
    player = next((o for o in obs["objects"] if o["category"] == "Player"), None)
    return hud, player


def empty_tank_probe(policy_path, x, y):
    """Illustrative synthetic public input; no environment or reachability claim."""
    namespace = {}
    exec(compile(policy_path.read_text(), str(policy_path), "exec"), namespace)
    policy = namespace["Policy"]()
    policy.last_oxygen = 1
    observation = {"objects": [
        {"category": "Player", "x": x, "y": y, "width": 16, "height": 11, "hud": False},
        *({"category": c, "value": v, "hud": True} for c, v in
          [("OxygenBar", 1), ("CollectedDivers", 0), ("Lives", 3)])]}
    return {"synthetic_input": {"x": x, "y": y, "oxygen": 1, "carried": 0,
                                "divers_visible": 0, "hazards_visible": 0},
            "requested_action": policy.act(observation),
            "scope": "One code decision only; no simulator step or natural-reachability proof."}


def episode_history(con, ep):
    branch, depth = ep["history"].split(":")
    metadata = con.execute("SELECT parent FROM branches WHERE id=?", (branch,)).fetchone()
    assert metadata and metadata[0] is None, "Only independent full histories are audited."
    reward, last_depth = 0, -1
    counters = Counter()
    deaths, deliveries, oxygens = [], [], []
    actions = Counter()
    max_carried, max_lives = 0, 0
    for index, body in con.execute(
        "SELECT depth,body FROM history WHERE branch=? AND depth<=? ORDER BY depth",
        (branch, int(depth)),
    ):
        assert index == last_depth + 1
        last_depth = index
        row = json.loads(zlib.decompress(body))
        obs = row.get("next_observation") or row.get("initial_observation")
        if obs is None:
            continue
        hud, player = fields(obs)
        max_carried = max(max_carried, hud.get("CollectedDivers", 0))
        max_lives = max(max_lives, hud.get("Lives", 0))
        if "observation" not in row:
            continue
        before, pbefore = fields(row["observation"])
        reward += row.get("reward", 0)
        actions[str(row["action"])] += 1
        life_delta = hud.get("Lives", 0) - before.get("Lives", 0)
        counters["observed_reserve_life_gains"] += max(0, life_delta)
        counters["observed_reserve_life_losses"] += max(0, -life_delta)
        if player and pbefore:
            # Death animation hides x offscreen; projection clips x to zero.
            # This is a public proxy, later than the collision itself.
            if pbefore["x"] > 0 and player["x"] == 0:
                deaths.append({"depth": index, "x": pbefore["x"], "y": pbefore["y"],
                               "oxygen": before.get("OxygenBar"),
                               "carried": before.get("CollectedDivers"),
                               "action": row["action"]})
            if pbefore["x"] > 0 and player["x"] > 0 and pbefore["y"] > 46 and player["y"] == 46:
                carried = before.get("CollectedDivers", 0)
                if carried == 6:
                    deliveries.append(index)
                    oxygens.append(before.get("OxygenBar", 0))
                else:
                    counters["partial_surface_arrivals"] += 1
            if pbefore["x"] > 0 and pbefore["y"] > 52:
                counters["active_underwater_decisions"] += 1
                if before.get("CollectedDivers", 0) == 6:
                    counters["six_diver_underwater_decisions"] += 1
                    if row["action"] not in (10, 14, 15):
                        counters["six_diver_decisions_without_requested_up"] += 1
            if pbefore["x"] > 0 and pbefore["y"] == 46 and before.get("OxygenBar", 0) < 64:
                counters["surface_low_oxygen_decisions"] += 1
    assert last_depth == int(depth), (branch, last_depth, depth)
    assert reward == ep["return"], (branch, reward, ep["return"])
    return {"seed": ep["seed"], "history": ep["history"], "outcome": ep["outcome"],
            "return": ep["return"], "decisions": int(depth),
            "full_surface_arrivals": len(deliveries), "oxygen_at_full_arrivals": oxygens,
            "max_carried": max_carried, "max_reserve_lives": max_lives,
            "death_hide_onsets": deaths, "actions": dict(actions), **counters}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    report = {"scope": "Offline source and retained-result/history audit; zero new native frames.",
              "success_definition": "Completed policy gameplay is successful even if summary formatting/HNS lookup failed.",
              "selection": "Both GPT-6.1 Sol Seaquest runs; fresh GPT-5.6 Sol A2 from same date/source as 6.1 A2.",
              "runs": {},
              "limitations": [
                  "Final panels have per-seed summaries, not retained observation trajectories; behavioral counts below are development data.",
                  "Development sets and horizons differ; counts are descriptive and not a matched ablation.",
                  "x-to-zero detection is a delayed public death-animation proxy, not a causal death classifier.",
                  "Full surface arrivals are observable six-diver arrivals, not private successful_rescues counters.",
                  "No ALE equivalence or causal model/scaffold ranking."]}
    with tempfile.TemporaryDirectory(prefix="seaquest-policy-audit-") as tmp:
        for label, (name, result_names) in RUNS.items():
            root = args.repository / ".local/jaxatari/runs" / name
            private, capsule = root / "private", root / "capsule"
            policy = private / "frozen/policy.py"
            h = sha(policy)
            assert h == sha(capsule / "policy.py")
            submitted, history_hashes = {}, {}
            for line in (private/"training-events.jsonl").read_text().splitlines():
                event = json.loads(line)
                key = event.get("request") or event.get("job")
                if event.get("sha256") and key:
                    submitted[key] = event["sha256"]
                event_hash = event.get("policy_sha256") or submitted.get(key)
                if event_hash:
                    for ep in event.get("episodes", []):
                        history_hashes[ep["history"]] = event_hash
            status = json.loads((private / "status.json").read_text())
            config = json.loads((private / "run-config.json").read_text())
            finals = [json.loads(p.read_text()) for p in sorted((private / "evaluation").glob("seed-*.json"))]
            assert len(finals) == 20 and all(e["outcome"] == "game_over" for e in finals)
            scores = sorted(e["return"] for e in finals)
            data = {"run_id": name, "model": config["model"], "source_commit": config["source_commit"],
                    "frozen_policy_sha256": h, "policy_lines": len(policy.read_text().splitlines()),
                    "charged_learning_frames": status["budget"]["charged_native_frames"],
                    "synthetic_empty_tank_probe": empty_tank_probe(policy, 76,
                        {"sol61_a2": 88, "sol61_v412": 93, "sol56_a2": 109}[label]),
                    "final": {"mean": statistics.mean(scores), "median": statistics.median(scores),
                              "iqm": statistics.mean(scores[5:15]), "min": min(scores), "max": max(scores),
                              "sample_sd": statistics.stdev(scores),
                              "mean_decisions": statistics.mean(e["decisions"] for e in finals),
                              "pooled_points_per_decision": sum(scores)/sum(e["decisions"] for e in finals),
                              "natural_episodes": 20, "per_seed": finals},
                    "input_hashes": {"policy": h, "status": sha(private/"status.json"),
                                     "config": sha(private/"run-config.json"),
                                     "training_events": sha(private/"training-events.jsonl"),
                                     "public_history_archive": sha(private/"public-history.sqlite.gz")},
                    "development_histories": []}
            db = pathlib.Path(tmp) / (label + ".sqlite")
            with gzip.open(private/"public-history.sqlite.gz", "rb") as src, db.open("wb") as dest:
                shutil.copyfileobj(src, dest)
            con = sqlite3.connect("file:"+str(db)+"?mode=ro", uri=True)
            for result_name in result_names:
                path = capsule / result_name
                result = json.loads(path.read_text())
                result = result.get("result", result)
                if result.get("policy_sha256") is not None:
                    assert result["policy_sha256"] == h
                    assert submitted.get(result["job"]) == h
                for ep in result["episodes"]:
                    assert (history_hashes.get(ep["history"]) or result.get("policy_sha256")) == h, (name, ep["history"])
                    summary = episode_history(con, ep)
                    summary["source_result"] = result_name
                    data["development_histories"].append(summary)
                data["input_hashes"][result_name] = sha(path)
            con.close()
            db.unlink()
            report["runs"][label] = data
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    for label, data in report["runs"].items():
        episodes = data["development_histories"]
        print(label, json.dumps({"final": {k:v for k,v in data["final"].items() if k != "per_seed"},
              "history_episodes": len(episodes),
              "full_surface_arrivals": [e["full_surface_arrivals"] for e in episodes],
              "max_reserve_lives": [e["max_reserve_lives"] for e in episodes],
              "hide_onsets": sum(len(e["death_hide_onsets"]) for e in episodes),
              "hide_y_counts": dict(Counter(str(d["y"]) for e in episodes for d in e["death_hide_onsets"])),
              "mean_oxygen_at_full_arrivals": statistics.mean(o for e in episodes for o in e["oxygen_at_full_arrivals"]) if any(e["oxygen_at_full_arrivals"] for e in episodes) else None}))


if __name__ == "__main__":
    main()
