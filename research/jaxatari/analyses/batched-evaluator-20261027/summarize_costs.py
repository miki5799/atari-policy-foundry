"""Recompute historical single-evaluator costs without importing JAX or policies.

Reads immutable Git evidence only. This is arithmetic over previous measurements,
not a benchmark or an evaluator. Run from any directory in this checkout.
"""
import hashlib
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[4]
OUTPUT = Path(__file__).with_name("SINGLE_PROCESS_COSTS_20261028.json")


def retained(ref, path):
    commit = subprocess.check_output(
        ["git", "rev-parse", ref], cwd=ROOT, text=True).strip()
    raw = subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=ROOT)
    return raw, {"commit": commit, "path": path,
                 "sha256": hashlib.sha256(raw).hexdigest()}


def calculate():
    prefix = "research/jaxatari/analyses/"
    raw, source = retained("604161f5", prefix +
        "runtime-savings-20261006/attempt-2/benchmark.json")
    data = json.loads(raw)
    games = {}
    for game, record in data["games"].items():
        blocks = [row for row in record["runs"] if row["variant"] == "baseline"]
        assert len(blocks) == 2
        samples = sum(row["act"]["samples"] for row in blocks)
        assert samples == 1200
        policy = sum(row["act"]["mean_us"] * row["act"]["samples"]
                     for row in blocks) / samples
        runtime = sum(row["step"]["mean_us"] * row["step"]["samples"]
                      for row in blocks) / samples
        total = policy + runtime
        for row in blocks:
            assert row["act"]["samples"] == row["step"]["samples"]
            assert abs(row["act"]["mean_us"] + row["step"]["mean_us"]
                       - row["act_plus_step"]["mean_us"]) < 1e-7
        games[game] = {
            "timed_decisions": samples,
            "policy_request_mean_us": policy,
            "runtime_step_mean_us": runtime,
            "combined_mean_us": total,
            "runtime_step_fraction": runtime / total,
            "twenty_scalar_decisions_model_ms": {
                "policy_requests": 20 * policy / 1000,
                "runtime_steps": 20 * runtime / 1000,
                "total": 20 * total / 1000,
            },
            "hypothetical_entire_runtime_path_acceleration": {
                str(gain): {
                    "whole_act_step_speedup": total / (policy + runtime / gain),
                    "twenty_decisions_ms": 20 * (policy + runtime / gain) / 1000,
                } for gain in (2, 4, 10, 20)
            },
            "original_blocks": [
                {"round": row["round"], "policy_mean_us": row["act"]["mean_us"],
                 "runtime_mean_us": row["step"]["mean_us"]} for row in blocks],
        }
    raw, profile_source = retained("604161f5", prefix +
        "v412-20m-evaluator-20261005/profile.json")
    profile = json.loads(raw)
    direct = {game: record["direct_compiled_transition_including_host_sync"]
              for game, record in profile["games"].items()}
    offline = {
        game: {kind: 1e6 * run["seconds"] / run["requests"]
               for kind, run in record["offline_ipc_repeated_last_observation"].items()}
        for game, record in profile["games"].items()}
    metal_sources = []
    metal_results = {}
    for backend, attempt in (("cpu", "attempt-06-cpu-initialization"),
                             ("METAL", "attempt-05-metal-initialization")):
        raw, identity = retained("a9a1d67d", "research/jaxatari/metal_2026-09-07/"
                                 + attempt + "/checks/result.json")
        item = json.loads(raw)
        metal_sources.append(identity)
        # Read retained result schema explicitly; missing data must fail visibly.
        timings = item["stages"]
        metal_results[backend] = {
            "four_way_reset_cold_ms": 1000 * timings["vmap4_reset_cold"]["seconds"],
            "four_way_reset_warm_ms": 1000 * timings["vmap4_reset_warm"]["seconds"],
            "initial_render_warm_ms": 1000 * timings["initial_render_warm"]["seconds"],
            "sequential_steps": item["sequential_steps"],
        }
    report_raw, metal_report = retained("a9a1d67d",
        "research/jaxatari/metal_2026-09-07/RESULT.md")
    assert b"first compiled Seaquest step fails" in report_raw
    _, cleanup = retained("6042d727", "research/jaxatari/cleanup_2026-09-07/record.json")
    return {
        "schema": "single-evaluator-historical-cost-model-v1",
        "date": "2026-10-28",
        "scope": "Historical arithmetic only; no new runtime/benchmark execution",
        "measured_baseline": games,
        "separate_20261005_direct_four_frame_transition_measurement_us": direct,
        "separate_20261005_offline_policy_request_mean_us": offline,
        "historical_metal_initialization": metal_results,
        "sources": [source, profile_source, *metal_sources, metal_report, cleanup],
        "limitations": [
            "Two short reversed-order baseline blocks, not sustained evaluation totals.",
            "Runtime.step includes boxing, four-frame transition, projection, synchronization, decoding and bookkeeping.",
            "Policy request time includes actual Python policy computation as well as JSON/IPC/validation.",
            "Twenty-decision totals and speedups are arithmetic scenarios, not measured batches.",
            "Speedup scenarios accelerate the entire runtime path; kernel-only gains would improve less.",
            "Direct-transition measurements are a different date/load/state fixture and cannot be subtracted from the other table.",
            "Metal reset timings are one-shot initialization evidence; no Seaquest transition throughput was obtained.",
        ],
        "new_native_frames": 0, "new_policy_calls": 0, "new_reservations": 0,
    }


if __name__ == "__main__":
    result = calculate()
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"output": str(OUTPUT), "games": list(result["measured_baseline"]),
                      "scope": result["scope"]}))
