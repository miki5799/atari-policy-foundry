#!/usr/bin/env python3
"""Prepare sanitized journal-instruction arms and reduce learner-block results.

This module neither launches nor reserves runs. A preview remains unlaunchable
until the root coordinator freezes identities, budget and fresh paired panels.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import shutil
import statistics

PUBLIC_FILES = ("AGENTS.md", "RUN.md", "GAME.md", "TOOLS.md", "lab.py", "environment.py")
JOURNAL_INSTRUCTION = """\n\nExperimental working method\n\n+Use a compact append-only journal in MEMORY.md. Before a new gameplay
measurement, record the question and its predicted distinguishing observation.
After the measurement, append the observed result and the resulting decision.
Use your own organization and keep entries brief. Reuse an existing entry when
the measurement belongs to the same question. This instruction adds no tools,
mandatory experiment count, stop rule, or score for documentation volume.
Keep all existing information, budget, and policy-selection rules unchanged.
""".replace("\n+", "\n")


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_arm(base_capsule, destination, arm, metadata):
    if arm not in {"control", "journal_instruction"}:
        raise ValueError("Unknown intervention arm")
    if destination.exists() or metadata.exists():
        raise ValueError("Refusing to overwrite capsule or coordinator metadata")
    if metadata.resolve().is_relative_to(destination.resolve()):
        raise ValueError("Coordinator provenance must remain outside the learner capsule")
    missing = [name for name in PUBLIC_FILES if not (base_capsule / name).is_file()]
    if missing:
        raise ValueError("Incomplete sanitized base export: " + ", ".join(missing))
    # Copy exactly the qualified six public inputs; no policies, notes, caches,
    # history, parent artifacts, hidden directories or coordination documents.
    for name in PUBLIC_FILES:
        if (base_capsule / name).is_symlink():
            raise ValueError("Public base inputs must not be symlinked")
    destination.mkdir(parents=True)
    for name in PUBLIC_FILES:
        shutil.copyfile(base_capsule / name, destination / name)
    if arm == "journal_instruction":
        run = destination / "RUN.md"
        run.write_text(run.read_text() + JOURNAL_INSTRUCTION)
    base_hashes = {name: hash_file(base_capsule / name) for name in PUBLIC_FILES}
    arm_hashes = {name: hash_file(destination / name) for name in PUBLIC_FILES}
    record = {"schema": 1, "arm": arm, "base_public_inputs": base_hashes,
              "public_inputs": arm_hashes, "changed_public_files": [n for n in PUBLIC_FILES if arm_hashes[n] != base_hashes[n]],
              "intervention": "journal instruction only; no enforcement or automatic context projection",
              "status": "unreserved-preview", "fresh_discovery_inputs": True,
              "launch_gate": "Root must bind the qualified source, actual capsule manifest and unused paired panel before reservation/launch."}
    metadata.parent.mkdir(parents=True, exist_ok=True)
    metadata.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    return record


def validate_contract(contract):
    errors = []
    if contract.get("status") != "frozen":
        errors.append("Study is still draft")
    if contract.get("root_budget_approved") is not True:
        errors.append("Root budget decision is pending")
    if contract.get("independent_learner_execution_authorized") is not True:
        errors.append("Current local-only steering forbids independent model learner execution")
    for k in ("source_commit", "cli_sha256", "catalog_sha256", "runtime_manifest_sha256",
              "context_manifest_sha256", "evaluator_sha256", "sensor_sha256", "manual_sha256"):
        value = contract["identities"].get(k)
        length = 40 if k == "source_commit" else 64
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{" + str(length) + r"}", value):
            errors.append("Unpinned identity: " + k)
    shared = contract["shared"]
    n = contract["replications"]["pairs"]
    if shared["native_frame_budget"] * n * 2 > contract["budget"]["maximum_learning_native_frames"]:
        errors.append("Learning frame plan exceeds total cap")
    if shared["action_repeat"] * shared["evaluation_max_decisions"] != shared["evaluation_native_frame_horizon"]:
        errors.append("Final horizon disagrees with repeat/decision cap")
    panels = contract.get("paired_final_panels", [])
    if len(panels) != n:
        errors.append("Root paired final panels are not assigned")
    else:
        seen = set()
        for panel in panels:
            if len(panel.get("seeds", [])) != shared["final_episodes_per_learner"]:
                errors.append("Final panel size mismatch")
            if seen.intersection(panel.get("seeds", [])):
                errors.append("Panels overlap across independent blocks")
            seen.update(panel.get("seeds", []))
            if not panel.get("root_reservation_record"):
                errors.append("Panel lacks root reservation binding")
    if contract.get("seed_diagnosis_status") != "qualified-variation-in-scope":
        errors.append("Seed diagnosis has not qualified intended start variation")
    return errors


def reduce_pairs(results):
    """Complete-block descriptive pilot analysis, with exact sign-flip diagnostic.

    Block labels must be randomized before runs; technical failures are retained
    but not manufactured into game score zero. No unplanned best-policy selection.
    """
    by_pair = {}
    for row in results:
        key = row["pair"]
        arms = by_pair.setdefault(key, {})
        if row["arm"] in arms:
            raise ValueError("Duplicate learner for a block arm")
        arms[row["arm"]] = row
    complete = []
    incomplete = []
    for pair, arms in sorted(by_pair.items()):
        if (set(arms) != {"control", "journal_instruction"}
                or any(r.get("technical_status") != "completed" or r.get("valid_bounded_mean") is None for r in arms.values())):
            incomplete.append({"pair": pair, "records": list(arms.values())})
            continue
        a, b = arms["control"], arms["journal_instruction"]
        if not a.get("final_seeds") or a.get("final_seeds") != b.get("final_seeds"):
            raise ValueError("Paired arms do not share the declared final panel")
        if any(isinstance(r["valid_bounded_mean"], bool) or not isinstance(r["valid_bounded_mean"], (float, int))
               or not math.isfinite(r["valid_bounded_mean"]) for r in (a, b)):
            raise ValueError("Learner means must be finite numeric observations")
        complete.append({"pair": pair, "control": a["valid_bounded_mean"],
                         "journal_instruction": b["valid_bounded_mean"],
                         "difference": b["valid_bounded_mean"] - a["valid_bounded_mean"]})
    differences = [r["difference"] for r in complete]
    mean = statistics.mean(differences) if differences else None
    p = None
    if differences:
        if len(differences) > 20:
            raise ValueError("Exact enumeration bound is 20 complete blocks")
        null = [abs(sum(s*d for s, d in zip(signs, differences)) / len(differences))
                for signs in itertools.product((-1, 1), repeat=len(differences))]
        p = sum(x >= abs(mean) - 1e-12 for x in null) / len(null)
    return {"complete_pairs": complete, "incomplete_pairs": incomplete,
            "mean_paired_difference": mean, "median_paired_difference": statistics.median(differences) if differences else None,
            "sample_sd_of_differences": statistics.stdev(differences) if len(differences) > 1 else None,
            "exact_two_sided_signflip_p": p,
            "statistical_unit": "learner pair; never final episode",
            "claim_scope": "descriptive pilot; n=3 blocks cannot establish conventional significance (minimum two-sided p=0.25)",
            "assumptions": "Exact diagnostic requires pre-run randomized arm assignment within blocks and fixed selection/analysis. Complete-pair exclusions can bias effects and remain visible."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    p = subs.add_parser("prepare-arm")
    p.add_argument("--base-capsule", type=Path, required=True)
    p.add_argument("--destination", type=Path, required=True)
    p.add_argument("--metadata", type=Path, required=True)
    p.add_argument("--arm", choices=("control", "journal_instruction"), required=True)
    p = subs.add_parser("validate-contract")
    p.add_argument("contract", type=Path)
    p = subs.add_parser("reduce-pairs")
    p.add_argument("results", type=Path)
    p.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "prepare-arm":
        print(json.dumps(prepare_arm(args.base_capsule, args.destination, args.arm, args.metadata)))
    elif args.command == "validate-contract":
        errors = validate_contract(json.loads(args.contract.read_text()))
        print(json.dumps({"launchable": not errors, "blocking_fields": errors}, ensure_ascii=False))
        raise SystemExit(bool(errors))
    else:
        data = reduce_pairs(json.loads(args.results.read_text()))
        args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps({"complete_pairs": len(data["complete_pairs"]), "incomplete_pairs": len(data["incomplete_pairs"])}))


if __name__ == "__main__":
    main()
