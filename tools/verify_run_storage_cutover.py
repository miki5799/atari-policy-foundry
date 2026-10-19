#!/usr/bin/env python3
"""Read-only acceptance of the installed run catalog; never execute a policy."""
from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def verify_policy_references(storage, original, current, repository, available=True):
    """Preserve every original reference and verify all current catalog refs."""
    counts = {}
    for category in ('selected_policy_references', 'support_policy_references'):
        references = current.get(category, [])
        if not isinstance(references, list):
            raise AssertionError(f'Invalid current policy reference list: {current["record_id"]} {category}')
        for reference in original.get(category, []):
            if reference not in references:
                raise AssertionError(f'Original policy reference changed or disappeared: {current["record_id"]} {category} {reference.get("path")}')
        counts[category] = 0
        for reference in references:
            if not isinstance(reference, dict) or not reference.get('path'):
                raise AssertionError(f'Invalid current policy reference: {current["record_id"]} {category}')
            if not available:
                # Historical metadata survives intentional deletion. Its bytes
                # must remain unavailable; never resurrect or hash that data.
                try:
                    storage.resolve_path(reference['path'], repository)
                except FileNotFoundError:
                    pass
                except storage.StorageError as exc:
                    if not str(exc).startswith(('Historical path is tombstones:', 'Historical path is absent:')):
                        raise
                else:
                    raise AssertionError(f'Unavailable historical policy reference resolved: {reference["path"]}')
                continue
            if not reference.get('exists', True):
                continue
            sha = reference.get('sha256')
            if not isinstance(sha, str) or len(sha) != 64 or any(c not in '0123456789abcdef' for c in sha):
                raise AssertionError(f'Current policy reference lacks a SHA-256 binding: {reference["path"]}')
            storage.resolve_path(reference['path'], repository, sha)
            evidence = reference.get('evidence')
            if isinstance(evidence, dict) and evidence.get('path') and evidence.get('sha256'):
                storage.resolve_path(evidence['path'], repository, evidence['sha256'])
            counts[category] += 1
    return counts


def verify(repository, inventory, authority, source_checkouts=(), expect_open=False):
    repository = Path(repository).resolve()
    library = repository / ".local/jaxatari/run-storage-runtime/run_storage.py"
    if not library.is_file():
        raise RuntimeError("The verified worktree-independent storage runtime is not installed")
    spec = importlib.util.spec_from_file_location("installed_run_storage", library)
    storage = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(storage)
    original = json.loads(Path(inventory).read_text())
    index = json.loads((repository / ".runs/index.json").read_text())
    rows = {row["record_id"]: row for row in index["records"]}
    if len(rows) != len(index["records"]):
        raise AssertionError("Duplicate catalog record IDs")
    assert set(rows) == {row["record_id"] for row in original["records"]}
    assert index.get("planned_generation_slots") == original.get("planned_generation_slots", [])
    assert all(not Path(slot["path"]).exists() for slot in index["planned_generation_slots"])
    counts = {"catalog_records": len(rows), "existing_records": 0,
              "selected_policy_references": 0, "support_policy_references": 0, "result_files": 0,
              "config_files": 0, "locator_targets": 0,
              "old_original_paths_absent": 0, "export_locations_retained": 0}
    counts["planned_generation_slots"] = len(index["planned_generation_slots"])
    for row in original["records"]:
        current = rows[row["record_id"]]
        assert current.get("run_id") == row.get("run_id"), row["record_id"]
        for category, count in verify_policy_references(storage, row, current, repository, available=row["path_exists"]).items():
            counts[category] += count
        if not row["path_exists"]:
            assert not current.get("available"), row["record_id"]
            assert not Path(row["path"]).exists(), row["path"]
            try:
                storage.resolve_path(row["path"], repository)
            except (storage.StorageError, FileNotFoundError):
                pass
            else:
                raise AssertionError(f"Absent historical path resolved: {row['path']}")
            continue
        counts["existing_records"] += 1
        assert current.get("available") is True, row["record_id"]
        assert Path(current["current_path"]).is_dir(), row["record_id"]
        assert current["current_path"] == row["migration"]["target"], row["record_id"]
        components = row["migration"].get("components") or [
            {"source": row["path"], "target": row["migration"]["target"]}]
        for component in components:
            resolved = storage.resolve_path(component["source"], repository)
            assert resolved == Path(component["target"]), component
            counts["locator_targets"] += 1
            assert not Path(component["source"]).exists(), component["source"]
            counts["old_original_paths_absent"] += 1
        if row.get("result_path") and not row.get("missing_results"):
            data = storage.read_json(row["result_path"], repository)
            assert isinstance(data, dict), row["record_id"]
            counts["result_files"] += 1
        if row.get("config_path") and row.get("config_sha256"):
            storage.resolve_path(row["config_path"], repository, row["config_sha256"])
            counts["config_files"] += 1
    for row in original["exports"]:
        assert Path(row["path"]).exists(), row["path"]
        counts["export_locations_retained"] += 1
    for section in ("technical_packages", "studies"):
        expected = {row.get("record_id") or row["study_id"]: row for row in original[section]}
        actual = {row["record_id"]: row for row in index[section]}
        assert set(expected) == set(actual), section
        for key, row in actual.items():
            assert row["available"] and Path(row["metadata_path"]).is_file(), key
            assert row["current_path"] == expected[key]["migration"]["target"], key
        counts[section] = len(actual)
    authority = Path(authority)
    registry = repository / ".local/jaxatari/run-registry.json"
    availability = repository / ".local/jaxatari/run-availability.json"
    assert digest(registry) == digest(authority / "run-registry.json")
    assert digest(availability) == digest(authority / "run-availability.json")
    expected_ledger = json.loads((authority / "CONSUMED_PANELS.json").read_text())
    main = repository / ".local/jaxatari/worktrees/coordination-main-v42"
    actual_ledger = json.loads((main / "consolidation/CONSUMED_PANELS.json").read_text())
    assert all(actual_ledger.get(key) == value for key, value in expected_ledger.items())
    roots = [storage.install_root(repository)]
    for checkout in source_checkouts:
        roots.append(storage.install_root(checkout))
    assert all(root == repository for root in roots), roots
    try:
        storage.require_starts_allowed(repository)
        open_gate = True
    except storage.StorageError:
        open_gate = False
    assert open_gate is expect_open, "Unexpected start-admission gate state"
    return {"schema": "foundry-run-storage-cutover-acceptance-v1",
            "checked_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "counts": counts, "registry_sha256": digest(registry),
            "availability_sha256": digest(availability),
            "preexisting_consumption_entries_unchanged": True,
            "shared_root_checks": len(roots), "start_admission_open": open_gate,
            "new_scientific_executions": 0, "errors": []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--authority-before", required=True)
    parser.add_argument("--source-checkout", action="append", default=[])
    parser.add_argument("--expect-open", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    result = verify(args.repository, args.inventory, args.authority_before,
                    args.source_checkout, args.expect_open)
    text = json.dumps(result, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
