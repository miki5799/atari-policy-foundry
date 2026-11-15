"""Build a reviewable crosswalk from frozen inventories, without opening runs."""
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "runtime-source-compatibility-20261107/INVENTORY.json"
RECIPES = HERE.parent / "run-configuration-20261026/INVENTORY.json"


def proposal(old, conditions):
    if old is None or old["technical_only"]:
        return None
    view = old["view"]
    run, final = view["run"], view["evaluation"]
    method = run["method"]
    if method["profile"] not in ("interactive", "rollout"):
        return None

    starts = run["task"]["starts"]
    validation = [panel for group in method.get("validation", {}).values() for panel in group]
    size = len(validation[0]) if validation else 4
    expected = list(range(len(starts) + len(validation) * size))
    if (any(len(panel) != size for panel in validation)
            or [*starts, *(seed for panel in validation for seed in panel)] != expected
            or conditions.get("random_noop_start", 0) != 0):
        return None
    rollout = method["profile"] == "rollout"
    objective = {"metric": "horizon_return", "frames": final["frames"]}
    return {
        "task": {"game": run["task"]["game"], "startup": "none",
                 "sticky": run["task"].get("sticky", conditions.get("sticky_probability", 0))},
        "learner": {"backend": "codex", **run["learner"]},
        "tools": "policy-tests" if rollout else "free", "feedback": "trajectory",
        "instructions": "free", "journal": "off",
        "starts": {"train": len(starts), "validation_panels": len(validation), "validation_size": size},
        "tests": {"mode": "sync" if rollout else "async",
                  "frames": method["rollout_frames"] if rollout else 12_000},
        "objective": objective, "budget": run["budget"],
        "evaluation": {**final, "metric": "horizon_return"},
    }


def build(source, recipes):
    views = {row["run"]: row for row in recipes["records"]}
    for entry in source["records"]:
        old = views.get(entry["run_id"])
        conditions = entry.get("conditions") or {}
        target = proposal(old, conditions)
        alternative = None
        if target is not None:
            disposition = "new_experiment_proposal"
            differences = ["common tools, context and freeze", "one optional Validation sequence",
                           "explicit learning objective inferred from the historical assessment horizon",
                           "new run and new held-out claim required"]
            if target["tools"] == "free":
                differences.append("explicit 12k development policy tests in the successor")
            if entry["game"] == "donkeykong":
                differences.append("one native FIRE activation on reset")
        elif entry["family"] in ("controlled-search-S", "controlled-search-R"):
            disposition = "archive_with_successor_example"
            alternative = {"file": "configs/runs/kingkong-search.json",
                           "search": "revision" if entry["family"].endswith("-R") else "independent"}
            differences = ["the example uses a 100k policy horizon, common scoring and a new budget",
                           "original A/V claims and any F results retain their recorded scope"]
        else:
            disposition = "archive_only"
            differences = ["technical qualification retained at its original scope" if old and old["technical_only"]
                           else "no sufficiently specified target in the audited grouped run recipes"]
        yield {
            "record_id": entry["record_id"], "run_id": entry["run_id"], "kind": entry["kind"],
            "family": entry["family"], "game": entry["game"],
            "original_path": entry["path"], "original_metadata": entry.get("metadata_files", []),
            "source_commit": entry.get("resolved_source_commit") or entry.get("source_commit"),
            "original_recipe_sha256": old["original_recipe_sha256"] if old else None,
            "result_recorded": entry.get("result_exists"), "registry_present": entry.get("registry_present"),
            "original_status": entry.get("status"), "available": entry["available"],
            "disposition": disposition, "target_config": target, "successor_example": alternative,
            "differences_or_missing_evidence": differences,
        }

    for entry in source["registry_only"]:
        yield {
            "record_id": None, "run_id": entry["run_id"], "game": entry["game"],
            "original_path": entry["path"], "source_commit": entry.get("source_commit"),
            "registry_present": True, "original_status": entry["status"],
            "disposition": "claim_only", "target_config": None,
            "differences_or_missing_evidence": ["claim preserved in the registry; no attached source-audited run"],
        }


if __name__ == "__main__":
    source, recipes = (json.loads(path.read_text()) for path in (SOURCE, RECIPES))
    for row in build(source, recipes):
        print(json.dumps(row, sort_keys=True, separators=(",", ":")))
