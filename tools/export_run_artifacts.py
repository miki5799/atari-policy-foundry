#!/usr/bin/env python3
"""Export portable essential central-run evidence, without executing policies.

Only results/runs/** and results/run-artifacts.json are written. Original run
records are read-only. Existing run snapshots are immutable: changed evidence
gets a new content-addressed snapshot; authored game pages are never touched.
Uses only the Python standard library. No game, policy or runtime is imported.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile


CONFIG_KEYS = (
    "schema", "run_id", "game", "branch", "source_commit", "upstream_commit",
    "scaffold_version", "scaffold_revision", "scaffold_base_commit", "baseline_parent_commit",
    "preparation_parent_commit", "backend", "model", "reasoning_effort",
    "run_kind", "harness", "observation_version", "diagnostic_access",
    "learning_seconds", "native_frame_budget", "public_history_max_bytes",
    "development_seeds", "development_folds", "evaluation_seeds",
    "evaluation_max_decisions", "evaluation_episode_timeout_seconds",
    "action_repeat", "sticky_probability", "startup_noop_frames",
    "random_noop_start", "native_seed_mapping", "capsule_manifest_sha256",
    "require_research_artifacts", "evaluation_panel_revision",
    "operations_contract", "maintenance_base_commit", "learner_runtime_identity",
    "model_provider", "provider", "study_id", "study_arm", "study_contract_sha256",
    "resource_contract", "final_episode_native_frames", "final_panel_size", "final_panel_native_frame_ceiling",
    "scoring_contract", "storage_contract", "storage_revision", "storage_contract_sha256",
    "storage_source_closure", "broker_state_contract", "public_history_bytes",
    "telemetry_revision", "telemetry_contract", "telemetry_contract_sha256", "telemetry_source_closure",
    "capsule_revision", "capability_contract", "capability_source_closure",
    "resume_contract", "resume_source_closure", "ownership_contract", "ownership_source_closure",
    "learner_backend", "pi_adapter_revision", "pi_source_closure", "pi_pre_reservation_identity",
    "pi_event_revision", "pi_event_contract", "pi_event_contract_sha256",
)
STATUS_KEYS = (
    "run_id", "run_kind", "state", "started_at", "learning_deadline",
    "learning_finished_at", "finished_at", "updated_at", "learner_exit_code",
    "learning_budget_exhausted", "evaluation_completed", "evaluation_total",
    "final_panel_incomplete", "error", "note", "cancellation_reason",
    "stopped_at", "cancelled_at", "completion_reason", "learner_nonzero_exit_note",
    "evaluation_stopped_by_user", "evaluation_interrupted", "evaluation_not_started",
    "final_panel_completion_accepted_by_user", "status_reclassified_at",
    "result_schema", "gameplay_status", "learner_status", "reporting_status", "reporting_errors",
    "cleanup_errors",
)
BUDGET_KEYS = ("seconds_remaining", "charged_native_frames", "completed_native_frames", "native_frame_budget",
               "public_history_bytes", "public_history_byte_budget", "uncertain_reserved_native_frames",
               "execution_observed_native_frames", "uncertain_settled_native_frames",
               "uncheckpointed_settled_native_frames", "uncertain_charged_native_frames",
               "public_history_native_frames", "resource_contract", "broker_state_contract",
               "storage_contract", "durable_receipt_bytes", "durable_receipts",
               "durable_checkpoint_failed", "broker_database_bytes", "broker_close_errors")
FREEZE_KEYS = (
    "policy_sha256", "policy_manifest", "policy_manifest_sha256",
    "runtime_manifest_sha256", "frozen_at", "learner_exit_code", "run_kind",
    "information_contract", "stop_certificate_required", "stop_certificate_valid",
    "stop_reason", "stop_note", "research_artifacts",
    "operations_contract", "learner_context_manifest_sha256",
    "resource_contract", "learning_safety_seconds", "final_episode_native_frames",
    "final_panel_size", "final_panel_native_frame_ceiling",
    "scoring_contract", "storage_contract", "storage_revision", "storage_contract_sha256",
    "storage_source_closure",
    "scaffold_version", "scaffold_revision", "native_frame_budget", "learning_seconds",
    "evaluation_max_decisions", "action_repeat", "sticky_probability", "startup_noop_frames",
    "public_history_bytes", "broker_state_contract",
    "telemetry_revision", "telemetry_contract", "telemetry_contract_sha256", "telemetry_source_closure",
    "capsule_revision", "capability_contract", "capability_source_closure", "capability_packaging",
    "resume_contract", "resume_source_closure", "ownership_contract", "ownership_source_closure",
    "learner_backend", "provider", "pi_adapter_manifest_sha256", "pi_source_closure", "pi_runtime_identity",
    "pi_event_revision", "pi_event_contract", "pi_event_contract_sha256",
)
RESULT_KEYS = (
    "status", "run_kind", "full_natural_episodes", "guard_censored",
    "completed_returns_mean", "completed_returns_median", "completed_returns_iqm",
    "natural_returns_mean", "natural_mean_scope", "failed_episodes",
    "operational_censored", "finished_at", "limitation",
    "runtime_and_policy_unchanged", "frozen_policy_unchanged", "final_panel_incomplete",
    "continuation_parent_run_id", "parent_policy_sha256",
    "result_schema", "gameplay_status", "learner_status", "reporting_status", "reporting_errors",
    "expected_episodes", "recorded_episodes", "missing_episode_records", "excess_episode_records",
    "duplicate_seeds", "unexpected_seeds", "episode_end_counts",
    "panel_identity_complete",
    "resource_contract", "learning_safety_seconds", "final_episode_native_frames", "final_panel_size",
    "bounded_returns", "natural_returns", "natural_subset_note",
    "scoring_contract", "scoring", "completed_returns_mean_scope",
)
EPISODE_KEYS = (
    "seed", "status", "return", "decisions", "native_frames", "outcome", "seconds",
    "maximum_level", "conflicting_flag_decisions", "error", "cancelled_at", "progress_scope",
    "result_schema", "execution_status", "technical_status", "episode_end", "censor_reason", "return_scope",
    "valid_completed_return", "error_scope", "semantic_conflict", "cleanup_error",
    "scoring_contract", "scoring_eligible", "scoring_errors", "bounded_return",
    "observed_prefix_return", "prefix_accounting_complete", "prefix_scope", "reporting_status",
)
REVISION_KEYS = (
    "upstream_commit", "upstream_branch", "source_commit", "original_upstream_commit",
    "policy_sha256", "panel_status", "evaluated_at", "note",
)
PANEL_KEYS = (
    "at", "requested_by_user", "revision_kind", "selection_rule", "selected_seed",
    "original_evaluation_seeds", "original_config_sha256", "effective_config_sha256",
    "selected_episode_sha256", "original_episode_files_preserved",
    "reservation_and_consumption_unchanged", "extra_native_frames",
)
CANCEL_KEYS = (
    "requested_at", "finished_at", "run_id", "reason", "status", "interrupted_seeds",
    "not_started_seeds", "frozen_policy_sha256", "policy_unchanged", "panel_scope",
)
ID_KEYS = ("commit", "dirty", "upstream_commit", "python")
EXCLUSIONS = [
    "Raw conversations, model transcripts, launch/auth configuration and process IDs",
    "Environments, runtime installations, runtime file manifests and worktrees",
    "Full development histories, public-history databases and training-event streams",
    "Research MODEL/FRONTIERS text; available frozen artifact checksums remain recorded",
    "Historical human-normalized score fields; original records remain local",
]
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
PERSONAL_PATH = re.compile(r"(?<![A-Za-z0-9_./-])(?:[A-Za-z]:\\|/(?:Users|home|private|var/folders)/)[^\s\"'<>]*")
SECRET = re.compile(r"(?i)(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|glpat-[A-Za-z0-9_-]{16,}|AKIA[A-Z0-9]{16}|Bearer\s+[A-Za-z0-9._-]{16,})")


def encoded(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()


def digest(content):
    return hashlib.sha256(content).hexdigest()


def category(state):
    if state in ("completed", "completed_with_limitations"):
        return "completed"
    if state and "cancel" in state:
        return "cancelled"
    if state and ("fail" in state or state == "interrupted"):
        return "failed"
    return "recorded-active-or-unknown"


def safe_relative(name):
    path = PurePosixPath(name)
    if not name or path.is_absolute() or ".." in path.parts or "\\" in name or any(c in name for c in "\r\n\x00"):
        raise ValueError(f"Unsafe relative policy path: {name!r}")
    return path


def sanitize(value, source):
    """Whitelist callers select fields; here machine paths become symbolic refs."""
    if isinstance(value, dict):
        return {str(k): sanitize(v, source) for k, v in value.items()}
    if isinstance(value, list):
        return [sanitize(v, source) for v in value]
    if isinstance(value, str):
        value = value.replace(str(source) + "/", "source-repo:/")
        value = PERSONAL_PATH.sub("<external-source-path>", value)
        value = SECRET.sub("<redacted-credential>", value)
    return value


def picked(value, keys, source):
    return sanitize({k: value[k] for k in keys if k in value}, source)


class SourceRecords:
    def __init__(self, source):
        self.source, self.records = source.resolve(), {}

    def bytes(self, path):
        if not path.resolve().is_relative_to(self.source):
            raise ValueError("Source file escapes the selected source repository")
        content = path.read_bytes()
        name = path.relative_to(self.source).as_posix()
        self.records[name] = {"source_path": name, "sha256": digest(content), "bytes": len(content)}
        return content

    def json(self, path):
        return json.loads(self.bytes(path)) if path.is_file() else {}


def policy_sources(run, freeze, records):
    """Verify original exact source bytes; never import or normalize code."""
    frozen = run / "private/frozen"
    if not freeze:
        return "no-freeze-record", [], None
    manifest = freeze.get("policy_manifest")
    expected = manifest.get("files") if isinstance(manifest, dict) else None
    if expected is None:
        expected = {"policy.py": freeze.get("policy_sha256")}
    if not isinstance(expected, dict) or not expected:
        raise ValueError(f"Empty/invalid frozen policy manifest: {run.name}")
    files = []
    for name, sha in sorted(expected.items()):
        relative = safe_relative(name)
        if not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{64}", sha):
            raise ValueError(f"Missing/invalid expected policy hash: {run.name}/{name}")
        candidates = [frozen / "policy-sources" / relative, frozen / relative]
        selected = next((p for p in candidates if p.is_file()), None)
        if selected is None:
            raise ValueError(f"Missing frozen source: {run.name}/{name}")
        content = records.bytes(selected)
        if digest(content) != sha:
            raise ValueError(f"Frozen source hash mismatch: {run.name}/{name}")
        if SECRET.search(content.decode("utf-8")):
            raise ValueError(f"Credential-like token in frozen source: {run.name}/{name}; exact source withheld")
        files.append({"relative_path": relative.as_posix(), "source_path": selected.relative_to(records.source).as_posix(),
                      "sha256": sha, "bytes": len(content), "content": content})
    packed_record = None
    packed = frozen / "policy.py"
    if packed.is_file():
        content = records.bytes(packed)
        if digest(content) != freeze.get("policy_sha256"):
            raise ValueError(f"Frozen entrypoint hash mismatch: {run.name}")
        packed_record = records.records[packed.relative_to(records.source).as_posix()]
    mf = frozen / "policy-manifest.json"
    if mf.is_file():
        content = records.bytes(mf)
        if freeze.get("policy_manifest_sha256") and digest(content) != freeze["policy_manifest_sha256"]:
            raise ValueError(f"Frozen manifest hash mismatch: {run.name}")
    return "verified-frozen-source", files, packed_record


def episode_files(directory, records):
    return [{"source_path": p.relative_to(records.source).as_posix(),
             "episode": picked(records.json(p), EPISODE_KEYS, records.source)}
            for p in sorted(directory.glob("seed-*.json"))]


def evaluation(result, config, directory, records):
    aggregate = [picked(e, EPISODE_KEYS, records.source) for e in result.get("episodes", [])]
    files = episode_files(directory, records)
    observed = {e["seed"] for e in aggregate if "seed" in e}
    observed.update(e["episode"]["seed"] for e in files if "seed" in e["episode"])
    return {"effective_seeds": config.get("evaluation_seeds", []),
            "recorded_aggregate": picked(result, RESULT_KEYS, records.source),
            "aggregate_episodes": aggregate, "episode_file_records": files,
            "effective_seeds_without_episode_record": [s for s in config.get("evaluation_seeds", []) if s not in observed],
            "scope": "Recorded final evaluation only. Missing records are not inferred successes; error/cancelled progress is not a complete return."}


def prepare_run(run, source, catalog_row, snapshot_date):
    records = SourceRecords(source)
    config = records.json(run / "config.json")
    status = records.json(run / "private/status.json")
    result = records.json(run / "private/result.json")
    freeze = records.json(run / "private/frozen/freeze.json")
    identity = records.json(run / "private/run-identity.json")
    availability, policies, packed = policy_sources(run, freeze, records)
    compact_status = picked(status, STATUS_KEYS, source)
    compact_status["budget"] = picked(status.get("budget", {}), BUDGET_KEYS, source)
    compact_freeze = picked(freeze, FREEZE_KEYS, source)
    if freeze:
        compact_freeze["learning_budget"] = picked(freeze.get("learning_budget", {}), BUDGET_KEYS, source)
        if isinstance(freeze.get("runtime_manifest"), (dict, list)):
            compact_freeze["runtime_manifest_file_count"] = len(freeze["runtime_manifest"])
    data = {
        "schema": 1, "run_id": run.name, "export_snapshot_date": snapshot_date,
        "scope": "Portable essential records from the central run store; historical status snapshot, no live process inspection or new execution.",
        "configuration": picked(config, CONFIG_KEYS, source), "recorded_status": compact_status,
        "status_category": category(status.get("state")),
        "catalog_snapshot_entry": catalog_row,
        "freeze": compact_freeze, "source_identity": picked(identity, ID_KEYS, source),
        "policy_availability": availability,
        "policy_files": [{k: v for k, v in p.items() if k != "content"} for p in policies],
        "packed_frozen_entrypoint_record": packed,
        "final_evaluation": evaluation(result, config, run / "private/evaluation", records),
        "evaluation_revision": picked(result.get("evaluation_revision", {}), REVISION_KEYS, source),
        "excluded_content": EXCLUSIONS,
    }
    for revision in sorted((run / "private/evaluation-revisions").glob("*")):
        if not revision.is_dir() or not SAFE_ID.fullmatch(revision.name):
            continue
        rr = records.json(revision / "result.json")
        rs = records.json(revision / "results.json")
        st = records.json(revision / "status.json")
        if rr or rs or st:
            # Results may be a duplicate aggregate; retain its checksum and use
            # its episode array only if the ordinary result array is absent.
            aggregate = rr or rs
            data.setdefault("retained_evaluation_revisions", []).append({
                "name": revision.name, "recorded_status": picked(st, STATUS_KEYS, source),
                "evaluation": evaluation(aggregate, config, revision / "evaluation", records),
                "evaluation_revision": picked(aggregate.get("evaluation_revision", {}), REVISION_KEYS, source),
            })
    panel = run / "private/panel-reduction-1seed-20261005"
    if panel.is_dir():
        pr = records.json(panel / "record.json")
        pc = records.json(panel / "config.json")
        ps = records.json(panel / "status.json")
        records.json(panel / "lifecycle.json")
        cancellation = records.json(run / "private/evaluation-cancellation.json")
        original_seeds = pr.get("original_evaluation_seeds", pc.get("evaluation_seeds", []))
        observed = {e["episode"].get("seed"): e for e in data["final_evaluation"]["episode_file_records"]}
        never_started = set(cancellation.get("not_started_seeds", []))
        original = []
        for seed in original_seeds:
            if seed in observed:
                original.append(observed[seed])
            else:
                original.append({"episode": {"seed": seed, "status": "not-started" if seed in never_started else "not-recorded"},
                                 "classification_source": "cancellation record" if seed in never_started else "absence of retained episode record"})
        data["original_panel"] = {
            "revision_record": picked(pr, PANEL_KEYS, source),
            "configuration": picked(pc, CONFIG_KEYS, source),
            "recorded_status": picked(ps, STATUS_KEYS, source),
            "cancellation": picked(cancellation, CANCEL_KEYS, source),
            "frozen_policy_sha256": freeze.get("policy_sha256"), "episodes": original,
            "scope": "Original scheduled panel before retrospective reduction; unstarted or cancelled seeds are not final successful episodes.",
        }
    data["source_records"] = dict(sorted(records.records.items()))
    data = sanitize(data, source)
    data["snapshot_sha256"] = digest(encoded(data))
    return data, policies


class Writer:
    def __init__(self):
        self.written = self.preserved = 0

    def put(self, path, content, *, mutable=False):
        if path.exists():
            if path.read_bytes() == content:
                self.preserved += 1
                return
            if not mutable:
                raise ValueError(f"Refusing to overwrite existing immutable artifact: {path.name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        self.written += 1


def run_readme(data, folder, output):
    policy = "\n".join(f"- [{p['relative_path']}](policy/{p['relative_path']}) — SHA-256 `{p['sha256']}`" for p in data["policy_files"])
    if not policy:
        policy = "No frozen policy was available in the source records at this snapshot."
    count = len(data["final_evaluation"]["aggregate_episodes"])
    files = len(data["final_evaluation"]["episode_file_records"])
    panel = "\nThe metadata also preserves the original scheduled panel before retrospective reduction.\n" if "original_panel" in data else ""
    revisions = "\nOriginal and corrected final-evaluation revisions remain separate in the metadata.\n" if "retained_evaluation_revisions" in data else ""
    index = Path(os.path.relpath(output / "results/run-artifacts.json", folder)).as_posix()
    return f"""# {data['run_id']}

Essential central-store evidence exported {data['export_snapshot_date']}. Recorded status:
**{data['recorded_status'].get('state', 'not recorded')}**; this is a historical snapshot,
not a statement that a process is currently running. No learner or game was executed.

[Configuration, freeze/stop identity, complete recorded final outcomes and source checksums](artifact.json).
The aggregate contains {count} episodes; {files} individual episode files are retained as compact records.
Errors and cancelled progress remain distinct from completed returns. Missing episodes
are explicitly listed. Evaluation episodes are not independent learner replications.
{panel}{revisions}
Frozen policy sources (exact bytes, verified against the original freeze):

{policy}

The original source records, full development histories and raw conversations remain
local. Source paths in the metadata are symbolic references relative to the retained
source repository, not files bundled here. These reading artifacts are not complete
runtime installations. [Artifact index and any later snapshots]({index}).
""".encode()


def export(source, output, catalog_path, snapshot_date):
    source, output = source.resolve(), output.resolve()
    catalog_path = catalog_path.resolve()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", snapshot_date):
        raise ValueError("Snapshot date must be YYYY-MM-DD")
    catalog_bytes = catalog_path.read_bytes()
    catalog = json.loads(catalog_bytes)
    catalog_rows = {r["run_id"]: r for r in catalog["runs"]}
    central = source / ".local/jaxatari/runs"
    paths = {p.parent.name: p.parent for p in central.glob("*/config.json")}
    plans = []
    for rid, run in sorted(paths.items()):
        if not SAFE_ID.fullmatch(rid):
            raise ValueError("Unsafe source run directory name")
        row = catalog_rows.get(rid)
        captured = None if row is None else {"snapshot_date": catalog.get("snapshot_date"),
            "recorded_state": row.get("recorded_status", {}).get("state"), "status_category": row.get("status_category")}
        plans.append(prepare_run(run, source, captured, snapshot_date))
    writer, entries = Writer(), []
    index_path = output / "results/run-artifacts.json"
    previous = json.loads(index_path.read_text()) if index_path.is_file() else {}
    for data, policies in plans:
        home = output / "results/runs" / data["run_id"]
        artifact = home / "artifact.json"
        content = encoded(data)
        folder = home
        if artifact.is_file() and artifact.read_bytes() != content:
            folder = home / "snapshots" / data["snapshot_sha256"][:16]
        writer.put(folder / "artifact.json", content)
        for policy in policies:
            writer.put(folder / "policy" / policy["relative_path"], policy["content"])
        writer.put(folder / "README.md", run_readme(data, folder, output))
        policy_records = [{**{k: v for k, v in p.items() if k != "content"},
                           "path": (folder / "policy" / p["relative_path"]).relative_to(output).as_posix()} for p in policies]
        snapshots = [home / "artifact.json", *sorted((home / "snapshots").glob("*/artifact.json"))]
        entries.append({"run_id": data["run_id"], "source_available_at_export": True,
            "catalog_snapshot_entry": data["catalog_snapshot_entry"],
            "recorded_state": data["recorded_status"].get("state"), "status_category": data["status_category"],
            "policy_availability": data["policy_availability"], "policy_files": policy_records,
            "artifact_path": (folder / "artifact.json").relative_to(output).as_posix(),
            "readme_path": (folder / "README.md").relative_to(output).as_posix(),
            "artifact_sha256": digest(content), "snapshot_sha256": data["snapshot_sha256"],
            "retained_snapshot_paths": [p.relative_to(output).as_posix() for p in snapshots if p.is_file()],
            "source_records": data["source_records"]})
    seen = {e["run_id"] for e in entries}
    for old in previous.get("runs", []):
        if old["run_id"] not in seen:
            entries.append({**old, "source_available_at_export": False})
    entries.sort(key=lambda e: e["run_id"])
    policies = [p for e in entries for p in e["policy_files"]]
    index = {
        "schema": 1, "export_snapshot_date": snapshot_date,
        "scope": "Essential central .local/jaxatari/runs artifacts; no claim to cover all historical branches or source repositories.",
        "status_interpretation": "Recorded source metadata only; active/unknown labels are historical snapshots, not live process checks.",
        "preservation": "Existing per-run artifact/policy/README bytes are never overwritten. Changed source records create content-addressed snapshots; the index points to the selected latest export. Game/cohort/context READMEs and catalog are never modified.",
        "catalog_snapshot": {"path": catalog_path.relative_to(output).as_posix(), "sha256": digest(catalog_bytes),
                             "bytes": len(catalog_bytes), "snapshot_date": catalog.get("snapshot_date"), "recorded_runs": len(catalog_rows)},
        "counts": {"runs": len(entries), "source_runs_at_export": len(paths),
                   "with_verified_frozen_policy": sum(bool(e["policy_files"]) for e in entries),
                   "without_frozen_policy": sum(not e["policy_files"] for e in entries),
                   "policy_source_files": len(policies), "policy_source_bytes": sum(p["bytes"] for p in policies),
                   "status_categories": dict(Counter(e["status_category"] for e in entries)),
                   "catalog_runs_without_current_source": sorted(set(catalog_rows) - set(paths)),
                   "source_runs_not_in_catalog": sorted(set(paths) - set(catalog_rows))},
        "excluded_content": EXCLUSIONS, "runs": entries,
    }
    writer.put(index_path, encoded(index), mutable=True)
    rows = "\n".join(f"| [{e['run_id']}]({e['readme_path'].removeprefix('results/runs/')}) | {e.get('recorded_state') or 'not recorded'} | {len(e['policy_files'])} |" for e in entries)
    readme = f"""# Essential run artifacts

Portable evidence exported **{snapshot_date}**, alongside the unchanged central-run
catalog snapshot of **{catalog.get('snapshot_date')}**. This collection contains
{len(entries)} runs, {index['counts']['with_verified_frozen_policy']} verified frozen policy sets and
{index['counts']['without_frozen_policy']} runs without a recorded frozen policy.
It includes completed, failed, cancelled and recorded active/unknown states;
these labels are snapshots, not live process checks.

[Machine-readable artifact index, exact policy hashes and original record checksums](../run-artifacts.json)
· [Exploratory selected cohort](../README.md).

Each run contains compact configuration, freeze/stop identity and complete available
final episode records. Failed-run episode files are preserved even when no aggregate
result was produced. Kangaroo's original reduced panel and Frostbite's retained
evaluation revisions are separate from their effective final panels. Missing fields
and episodes are not reconstructed. Frozen source bytes are checked before copying.

Raw conversations, full development histories, environments and runtime installations
remain local. Source paths are relative symbolic references. This package is a reading
and preservation surface, not a complete execution base or a new experiment.

The generator [export_run_artifacts.py](../../tools/export_run_artifacts.py) only writes
this directory and the artifact index. Existing run snapshots remain byte-identical;
changed evidence gets a new snapshot. Authored game/result pages and the catalog are
never overwritten. No game or policy is imported or executed.

| Run | Recorded state | Frozen source files |
| --- | --- | ---: |
{rows}
""".encode()
    writer.put(output / "results/runs/README.md", readme, mutable=True)
    exported = [p for p in (output / "results/runs").rglob("*") if p.is_file()] + [index_path]
    return {**index["counts"], "portable_files": len(exported), "portable_bytes": sum(p.stat().st_size for p in exported),
            "files_written": writer.written, "identical_files_preserved": writer.preserved}


def self_test():
    """Integrity failures, bundle bytes, redaction and preservation; no runtime."""
    with tempfile.TemporaryDirectory(prefix="foundry-run-export-") as tmp:
        root = Path(tmp).resolve()
        source, output = root / "source", root / "output"
        catalog = output / "results/catalog.json"
        catalog.parent.mkdir(parents=True)
        catalog.write_bytes(encoded({"snapshot_date": "2000-01-01", "runs": []}))
        authored = output / "results/README.md"
        authored.write_bytes(b"authored overview\n")
        run = source / ".local/jaxatari/runs/fixture"
        frozen = run / "private/frozen"
        frozen.mkdir(parents=True)
        run.joinpath("config.json").write_bytes(encoded({"game": "fixture", "evaluation_seeds": [1, 2]}))
        run.joinpath("private/status.json").write_bytes(encoded({"state": "failed", "error": "/" + "Users" + "/example/secret/file.py:17"}))
        contents = {"policy.py": b"# preserve CRLF\r\nclass Policy: pass\r\n", "helper.py": b"answer = 42\n"}
        for name, content in contents.items():
            target = frozen / "policy-sources" / name
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(content)
        packed = b"# packed entrypoint\n"
        frozen.joinpath("policy.py").write_bytes(packed)
        freeze = {"policy_sha256": digest(packed), "policy_manifest": {"files": {n: digest(b) for n, b in contents.items()}}}
        frozen.joinpath("freeze.json").write_bytes(encoded(freeze))
        report = export(source, output, catalog, "2000-01-02")
        assert report["policy_source_files"] == 2
        home = output / "results/runs/fixture"
        original = home.joinpath("artifact.json").read_bytes()
        assert b"/Users/" not in original
        assert sanitize(".local/jaxatari/runs/fixture/private/status.json", source) == ".local/jaxatari/runs/fixture/private/status.json"
        assert all(home.joinpath("policy", n).read_bytes() == b for n, b in contents.items())
        assert export(source, output, catalog, "2000-01-02")["files_written"] == 0
        run.joinpath("private/status.json").write_bytes(encoded({"state": "completed"}))
        export(source, output, catalog, "2000-01-02")
        assert home.joinpath("artifact.json").read_bytes() == original
        assert len(list(home.joinpath("snapshots").glob("*/artifact.json"))) == 1
        assert authored.read_bytes() == b"authored overview\n"
        frozen.joinpath("policy-sources/helper.py").write_bytes(b"changed\n")
        try:
            export(source, output, catalog, "2000-01-02")
        except ValueError as error:
            assert "hash mismatch" in str(error)
        else:
            raise AssertionError("Hash mismatch was not rejected")
        try:
            safe_relative("../escape.py")
        except ValueError:
            pass
        else:
            raise AssertionError("Traversal was not rejected")
        legacy = source / ".local/jaxatari/runs/legacy/private/frozen"
        legacy.mkdir(parents=True)
        legacy.joinpath("policy.py").write_bytes(contents["policy.py"])
        records = SourceRecords(source)
        availability, files, _ = policy_sources(legacy.parents[1], {"policy_sha256": digest(contents["policy.py"])}, records)
        assert availability == "verified-frozen-source" and files[0]["content"] == contents["policy.py"]
    return "Synthetic integrity checks passed: bundle/legacy bytes, credential/path filtering, immutable snapshots, authored-page preservation, hash mismatch and traversal rejection."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-repo", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--snapshot-date", default="2026-10-13")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        print(self_test())
        return
    if args.source_repo is None:
        parser.error("--source-repo is required for export")
    print(json.dumps(export(args.source_repo, args.output, args.output / "results/catalog.json", args.snapshot_date), indent=2))


if __name__ == "__main__":
    main()
