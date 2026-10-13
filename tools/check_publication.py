#!/usr/bin/env python3
"""Check the review surface without importing an Atari runtime or running games."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
IGNORED_DIRS = {".git", ".local", ".venv", "__pycache__", "node_modules"}
MARKDOWN_LINK = re.compile(r"!?\[[^\]\n]*\]\((<[^>]+>|[^\s)]+)(?:\s+[^)]*)?\)")
MACHINE_PATH = re.compile(r"(?:/(?:Users|home)/[^/\s]+/|[A-Z]:\\Users\\)")
SECRET = re.compile(
    rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"
    rb"|\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b"
    rb"|\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{25,}\b"
    rb"|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
    rb"|\bxox[baprs]-[A-Za-z0-9-]{20,}\b"
)


def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def git(*args: str) -> str | None:
    completed = subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return completed.stdout.strip() if completed.returncode == 0 else None


def main() -> int:
    errors: list[str] = []
    counts = {"markdown": 0, "json": 0, "csv": 0, "history_refs": 0, "local_only_refs_absent": 0, "exact_source_files": 0, "imported_source_files": 0, "external_source_files": 0, "coordination_source_files": 0, "frozen_policy_files": 0, "frozen_learning_files": 0, "preserved_media_files": 0}
    parsed_json: dict[str, object] = {}
    exact_source_files: set[Path] = set()
    inside_git = git("rev-parse", "--show-toplevel") == str(ROOT)
    tracked_paths = set((git("ls-files") or "").splitlines()) if inside_git else None
    manifests = sorted((ROOT / "implementations").glob("*/SOURCE_MANIFEST.json"))
    manifests += sorted((ROOT / "archive").rglob("SOURCE_MANIFEST.json"))
    for source_manifest in manifests:
        relative_manifest = source_manifest.relative_to(ROOT).as_posix()
        source = {}
        try:
            source = json.loads(source_manifest.read_text(), object_pairs_hook=unique_keys)
            source_commit = source["source_commit"]
            if not re.fullmatch(r"[0-9a-f]{40}", source_commit):
                raise ValueError("invalid source_commit")
            for record in source["files"] + source.get("license_files", []):
                target = (source_manifest.parent / record["path"]).resolve()
                if not target.is_relative_to(ROOT):
                    raise ValueError("source file path leaves the repository")
                if target in exact_source_files:
                    raise ValueError("duplicate source file")
                data = target.read_bytes()
                if len(data) != record["bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
                    errors.append(f"{relative_manifest}: source file integrity mismatch: {record['path']}")
                imported = source_manifest.is_relative_to(ROOT / "archive/nudge-foundry")
                external = source_manifest.is_relative_to(ROOT / "archive/source-workspaces")
                coordination = source_manifest.is_relative_to(ROOT / "archive/coordination-20261013")
                if inside_git and not (imported or external):
                    original_path = record.get("source_path", record["path"])
                    original_blob = git("rev-parse", "--verify", f"{source_commit}:{original_path}")
                    copied_blob = git("hash-object", str(target))
                    if original_blob != record["git_blob"] or copied_blob != record["git_blob"]:
                        errors.append(f"{relative_manifest}: source Git blob mismatch: {record['path']}")
                if imported or external:
                    blob = record.get("git_blob")
                    if blob is not None and hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() != blob:
                        errors.append(f"{relative_manifest}: imported Git blob mismatch: {record['path']}")
                    counts["imported_source_files" if imported else "external_source_files"] += 1
                exact_source_files.add(target)
                if coordination:
                    counts["coordination_source_files"] += 1
                elif not (imported or external):
                    counts["exact_source_files"] += 1
        except (OSError, KeyError, TypeError, ValueError) as exc:
            errors.append(f"{relative_manifest}: {exc}")
        if isinstance(source, dict):
            for key in ("patch", "change_inventory", "result_source_link"):
                record = source.get(key)
                if isinstance(record, dict) and "path" in record:
                    try:
                        target = (source_manifest.parent / record["path"]).resolve()
                        if not target.is_relative_to(ROOT):
                            raise ValueError("auxiliary source path leaves repository")
                        data = target.read_bytes()
                        if len(data) != record["bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
                            errors.append(f"{relative_manifest}: {key} integrity mismatch")
                    except (OSError, KeyError, TypeError, ValueError) as exc:
                        errors.append(f"{relative_manifest}: {exc}")
    artifact_index = ROOT / "results/run-artifacts.json"
    if artifact_index.exists():
        try:
            artifact_data = json.loads(artifact_index.read_text(), object_pairs_hook=unique_keys)
            rows = artifact_data["runs"]
            identifiers = [row["run_id"] for row in rows]
            if artifact_data.get("schema") != 1 or len(set(identifiers)) != len(identifiers) or len(rows) != artifact_data["counts"]["runs"]:
                raise ValueError("invalid schema, duplicate run IDs or mismatched run count")
            catalog_record = artifact_data["catalog_snapshot"]
            catalog_path = (ROOT / catalog_record["path"]).resolve()
            if not catalog_path.is_relative_to(ROOT) or hashlib.sha256(catalog_path.read_bytes()).hexdigest() != catalog_record["sha256"]:
                raise ValueError("catalog snapshot integrity mismatch")
            catalog_ids = {row["run_id"] for row in json.loads(catalog_path.read_text())["runs"]}
            if not catalog_ids.issubset(identifiers):
                raise ValueError("catalog run omitted from artifact index")
            for row in artifact_data["runs"]:
                artifact = (ROOT / row["artifact_path"]).resolve()
                if not artifact.is_relative_to(ROOT) or hashlib.sha256(artifact.read_bytes()).hexdigest() != row["artifact_sha256"]:
                    errors.append("results/run-artifacts.json: artifact integrity mismatch: " + row["run_id"])
                for record in row["policy_files"]:
                    target = (ROOT / record["path"]).resolve()
                    if not target.is_relative_to(ROOT):
                        raise ValueError("frozen policy path leaves repository")
                    data = target.read_bytes()
                    if len(data) != record["bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
                        errors.append("results/run-artifacts.json: frozen policy integrity mismatch: " + record["path"])
                    exact_source_files.add(target)
                    counts["frozen_policy_files"] += 1
        except (OSError, KeyError, TypeError, ValueError) as exc:
            errors.append(f"results/run-artifacts.json: {exc}")
    notes_index = ROOT / "results/learning-notes.json"
    if notes_index.exists():
        try:
            notes = json.loads(notes_index.read_text(), object_pairs_hook=unique_keys)
            rows = notes["runs"]
            run_ids = [row["run_id"] for row in rows]
            paths = [record["path"] for record in notes["files"]]
            if (notes.get("schema") != 1 or len(set(run_ids)) != len(run_ids)
                    or len(set(paths)) != len(paths)
                    or len(paths) != notes["counts"]["files"]
                    or len(rows) != notes["counts"]["runs_with_notes"]):
                raise ValueError("invalid learning-notes schema")
            metadata_by_run = {}
            for row in rows:
                target = (ROOT / row["metadata_path"]).resolve()
                if not target.is_relative_to(ROOT) or hashlib.sha256(target.read_bytes()).hexdigest() != row["metadata_sha256"]:
                    raise ValueError("learning-note metadata integrity mismatch: " + row["run_id"])
                metadata_by_run[row["run_id"]] = row["metadata_path"]
            for record in notes["files"]:
                if metadata_by_run.get(record["run_id"]) != record["run_metadata_path"]:
                    raise ValueError("learning-note metadata/run mismatch: " + record["path"])
                target = (ROOT / record["path"]).resolve()
                if not target.is_relative_to(ROOT):
                    raise ValueError("learning-note path leaves repository")
                data = target.read_bytes()
                if len(data) != record["bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
                    errors.append("results/learning-notes.json: note integrity mismatch: " + record["path"])
                exact_source_files.add(target)
                counts["frozen_learning_files"] += 1
            if sum(record["bytes"] for record in notes["files"]) != notes["counts"]["note_bytes"]:
                raise ValueError("learning-note byte count mismatch")
        except (OSError, KeyError, TypeError, ValueError) as exc:
            errors.append(f"results/learning-notes.json: {exc}")
    for manifest in sorted((ROOT / "results").rglob("PRESERVATION.json")):
        try:
            media = json.loads(manifest.read_text(), object_pairs_hook=unique_keys)
            if media.get("schema_version") != 1 or not re.fullmatch(r"[0-9a-f]{40}", media["source_commit"]):
                raise ValueError("invalid media preservation schema or source commit")
            records = media["files"]
            if len({record["path"] for record in records}) != len(records):
                raise ValueError("duplicate preserved media path")
            for record in records + [media["portable_source_result"]]:
                target = (ROOT / record["path"]).resolve()
                if not target.is_relative_to(ROOT):
                    raise ValueError("preserved media path leaves repository")
                data = target.read_bytes()
                if len(data) != record["bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
                    raise ValueError("preserved media integrity mismatch: " + record["path"])
            counts["preserved_media_files"] += len(records)
            if inside_git:
                for key in ("source_result", "source_report"):
                    record = media[key]
                    blob = git("rev-parse", "--verify", media["source_commit"] + ":" + record["path"])
                    if blob != record["git_blob"]:
                        raise ValueError("preserved media source Git blob mismatch")
                    original = subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", blob], capture_output=True, check=True).stdout
                    if len(original) != record["bytes"] or hashlib.sha256(original).hexdigest() != record["sha256"]:
                        raise ValueError("preserved media source integrity mismatch")
        except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
            errors.append(f"{manifest.relative_to(ROOT)}: {exc}")
    files = sorted(
        path for path in ROOT.rglob("*")
        if path.is_file() and not any(part in IGNORED_DIRS for part in path.relative_to(ROOT).parts)
        and (tracked_paths is None or path.relative_to(ROOT).as_posix() in tracked_paths)
    )

    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        data = path.read_bytes()
        if SECRET.search(data):
            errors.append(f"{relative}: credential marker detected (value withheld)")
        if path.suffix not in {".md", ".json", ".csv", ".svg", ".py", ".txt"}:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            errors.append(f"{relative}: expected UTF-8 text")
            continue
        is_exact_source = path.resolve() in exact_source_files
        maintained_history = relative in {"PROJECT_STATE.md", "consolidation/CONSUMED_PANELS.json"}
        if not (is_exact_source or maintained_history) and MACHINE_PATH.search(text):
            errors.append(f"{relative}: machine-specific absolute path")

        if path.suffix == ".md":
            counts["markdown"] += 1
            if is_exact_source or maintained_history:
                continue
            for match in MARKDOWN_LINK.finditer(text):
                destination = match.group(1).strip("<>")
                parsed = urlsplit(destination)
                if parsed.scheme or parsed.netloc or not parsed.path:
                    continue
                target = (path.parent / unquote(parsed.path)).resolve()
                if not target.is_relative_to(ROOT):
                    errors.append(f"{relative}: local link leaves repository: {destination}")
                elif not target.exists():
                    errors.append(f"{relative}: broken local link: {destination}")
        elif path.suffix == ".json":
            counts["json"] += 1
            try:
                parsed_json[relative] = json.loads(text, object_pairs_hook=unique_keys)
            except (json.JSONDecodeError, ValueError) as exc:
                errors.append(f"{relative}: {exc}")
        elif path.suffix == ".csv":
            counts["csv"] += 1
            try:
                with path.open(newline="", encoding="utf-8") as handle:
                    reader = csv.reader(handle)
                    header = next(reader, [])
                    if not header or len(set(header)) != len(header):
                        errors.append(f"{relative}: empty or duplicate CSV column names")
                    for number, row in enumerate(reader, 2):
                        if len(row) != len(header):
                            errors.append(f"{relative}:{number}: CSV column count differs from header")
            except csv.Error as exc:
                errors.append(f"{relative}: {exc}")

    manifest = parsed_json.get("archive/branches.json")
    audit = parsed_json.get("archive/hygiene-report.json")
    if not isinstance(manifest, list) or not manifest:
        errors.append("archive/branches.json: expected a nonempty branch list")
    else:
        if isinstance(audit, dict):
            expected = audit.get("scope", {}).get("original_local_heads")
            if expected != len(manifest):
                errors.append("archive/branches.json: branch count differs from hygiene audit")
        original_names: set[str] = set()
        history_names: set[str] = set()
        for row in manifest:
            if not isinstance(row, dict):
                errors.append("archive/branches.json: branch entry must be an object")
                continue
            original = row.get("original_branch")
            preserved = row.get("history_branch")
            commit = row.get("commit")
            if not isinstance(original, str) or original in original_names:
                errors.append("archive/branches.json: missing or duplicate original branch")
            else:
                original_names.add(original)
            if not isinstance(preserved, str) or preserved in history_names:
                errors.append("archive/branches.json: missing or duplicate history branch")
            else:
                history_names.add(preserved)
            if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
                errors.append(f"archive/branches.json: invalid commit for {original}")
                continue
            if inside_git and isinstance(preserved, str):
                actual = git("rev-parse", "--verify", f"refs/heads/{preserved}^{{commit}}")
                if actual is None:
                    actual = git("rev-parse", "--verify", f"refs/remotes/origin/{preserved}^{{commit}}")
                if actual != commit:
                    errors.append(f"archive/branches.json: preserved ref mismatch for {original}")
                else:
                    counts["history_refs"] += 1

    latest = parsed_json.get("archive/history-20261012.json")
    if isinstance(latest, dict):
        for row in latest.get("branches", []) + latest.get("working_tree_snapshots", []) + latest.get("tags", []):
            ref = row.get("preserved_ref")
            identity = row.get("object", row.get("commit"))
            if not isinstance(ref, str) or not isinstance(identity, str) or not re.fullmatch(r"[0-9a-f]{40}", identity):
                errors.append("archive/history-20261012.json: invalid preserved identity")
            elif inside_git:
                actual = git("rev-parse", "--verify", ref)
                if actual is None and ref.startswith("refs/heads/"):
                    actual = git("rev-parse", "--verify", ref.replace("refs/heads/", "refs/remotes/origin/", 1))
                if actual is None and row.get("remote_export") is False and ref.startswith("refs/heads/history-local/"):
                    counts["local_only_refs_absent"] += 1
                elif actual != identity:
                    errors.append(f"archive/history-20261012.json: preserved ref mismatch: {ref}")
                else:
                    counts["history_refs"] += 1

    receipt = parsed_json.get("archive/publication-20261012.json")
    if isinstance(receipt, dict):
        for row in receipt.get("additional_preserved_refs", []):
            ref, identity = row.get("ref"), row.get("commit")
            if not isinstance(ref, str) or not ref.startswith("refs/heads/history/") or not isinstance(identity, str) or not re.fullmatch(r"[0-9a-f]{40}", identity):
                errors.append("archive/publication-20261012.json: invalid additional preserved identity")
            elif inside_git:
                actual = git("rev-parse", "--verify", ref)
                if actual is None:
                    actual = git("rev-parse", "--verify", ref.replace("refs/heads/", "refs/remotes/origin/", 1))
                if actual != identity:
                    errors.append(f"archive/publication-20261012.json: preserved ref mismatch: {ref}")
                else:
                    counts["history_refs"] += 1

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"Publication checks failed: {len(errors)} issue(s).", file=sys.stderr)
        return 1
    print("Publication checks passed: " + ", ".join(f"{key}={value}" for key, value in counts.items()))
    if counts["history_refs"] == 0:
        print("History identity checks skipped: no repository metadata in this source export.")
    print("No Atari runtime, gameplay, network requests or scientific evaluations were executed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
