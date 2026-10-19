#!/usr/bin/env python3
"""Normalize OCAtari support references from retained, hash-bound freeze manifests.

Default: read-only preview. --apply requires an explicit new --journal path.
The versioned intent contains before/after hashes and durable replacement files;
--resume finishes a partially installed intent. Only generated overviews, the
published index and plan metadata are replaced. Original run bytes, inventory,
operation manifests, source hashes and result/status values are never changed.
Run while the coordinator holds maintenance and excludes other catalog writers.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research/jaxatari/scaffolds/common"))
import run_storage as S

MAX_EVIDENCE = 2 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise S.StorageError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def ordinary(path):
    path = Path(path)
    require(path.is_absolute(), f"Expected absolute path: {path}")
    for ancestor in (path, *path.parents):
        require(not ancestor.is_symlink(), f"Symlink is not allowed: {ancestor}")
    require(stat.S_ISREG(path.lstat().st_mode), f"Expected regular file: {path}")
    return path.read_bytes()


def verify_inventory(value):
    home = Path(value["plan_path"]).parent if "plan_path" in value else Path(value["journal"]).parent
    snapshot = home / "inventory.json"
    path = snapshot if snapshot.exists() else Path(value["inventory_path"])
    require(sha(ordinary(path)) == value["inventory_sha256"], "Frozen inventory hash mismatch")


def logical(path, expected, root):
    require(isinstance(expected, str) and len(expected) == 64, f"Missing evidence hash: {path}")
    with S.open_logical(path, mode="rb", repository=root, expected_sha256=expected) as stream:
        data = stream.read(MAX_EVIDENCE + 1)
    require(len(data) <= MAX_EVIDENCE and sha(data) == expected, f"Evidence hash/size mismatch: {path}")
    return data


def original_entry(plan, path):
    matches = []
    for op in plan["operations"]:
        source = Path(op["source"])
        if Path(path).is_relative_to(source):
            rel = Path(path).relative_to(source).as_posix()
            matches.extend(e for e in op["manifest"] if e["path"] == rel and e["type"] == "file")
    require(len(matches) == 1, f"Evidence is not uniquely bound by the original operation manifests: {path}")
    return matches[0]


def support_entries(row, plan, root):
    freeze = row.get("freeze_manifest") or {}
    if not freeze:
        return []
    freeze_path, freeze_sha = freeze["path"], freeze["sha256"]
    require(original_entry(plan, freeze_path)["sha256"] == freeze_sha, f"Freeze hash differs from original manifest: {freeze_path}")
    frozen = json.loads(logical(freeze_path, freeze_sha, root))
    manifest = frozen.get("source_manifest")
    if not manifest:
        return []  # Older one-file freezes provide no support closure claim.
    require(frozen.get("name") == "supervisor-final" and frozen.get("source_manifest_version") == 1
            and isinstance(manifest, dict), f"Unsupported OCAtari freeze: {freeze_path}")
    selected = {entry["path"]: entry["sha256"] for entry in row.get("selected_policy_references", [])}
    require(selected.get(frozen.get("policy")) == frozen.get("sha256"), f"Selected policy is not bound to the final freeze: {freeze_path}")
    capsule = Path(row["path"]) / "capsule"
    entries = []
    for relative, expected in sorted(manifest.items()):
        rel = PurePosixPath(relative)
        require(not rel.is_absolute() and ".." not in rel.parts and "\\" not in relative
                and rel.suffix == ".py", f"Unsafe or unsupported frozen source path: {relative}")
        path = str(capsule.joinpath(*rel.parts))
        original = original_entry(plan, path)
        require(original["sha256"] == expected, f"Support hash differs from original operation manifest: {path}")
        content = logical(path, expected, root)
        require(original["bytes"] == len(content), f"Original source size differs: {path}")
        if path in selected:
            require(selected[path] == expected, f"Selected source hash mismatch: {path}")
            continue
        entries.append({"path": path, "sha256": expected, "bytes": len(content),
                        "role": "selected_policy_support_bound_by_supervisor_final_manifest",
                        "evidence": {"path": freeze_path, "sha256": freeze_sha,
                                     "json_pointer": "/source_manifest/" + relative.replace("~", "~0").replace("/", "~1"),
                                     "selected_policy_sha256": frozen["sha256"]}})
    require(str(Path(frozen["policy"]).relative_to(capsule)) in manifest,
            f"The selected policy is absent from its source manifest: {freeze_path}")
    return entries


def prepare(plan_path):
    plan_path = Path(plan_path).absolute()
    plan_bytes = ordinary(plan_path)
    plan = json.loads(plan_bytes)
    require(plan.get("schema") == "foundry-storage-migration-v1" and plan.get("state") == "complete",
            "Requires a completed migration plan")
    root = S.install_root(Path(plan["root"]))
    verify_inventory(plan)
    index_path = root / ".runs/index.json"
    index_bytes = ordinary(index_path)
    index = json.loads(index_bytes)
    require(index.get("schema") == "foundry-run-index-v1" and index.get("migration_id") == plan["migration_id"],
            "Index belongs to another migration")
    require(plan_path.is_relative_to(root / ".runs/_control/migrations"), "Plan must be a generated migration control file")
    generated = {g["path"]: g for g in plan["generated_metadata"]}
    documents, changes = [], []
    for row in plan["records"]:
        if not row.get("available") or not str(row.get("family", "")).lower().startswith("ocatari"):
            continue
        refs = support_entries(row, plan, root)
        existing = row.get("support_policy_references", [])
        by_path = {e["path"]: e for e in existing}
        additions = []
        for entry in refs:
            if entry["path"] in by_path:
                require(by_path[entry["path"]].get("sha256") == entry["sha256"], f"Conflicting existing support reference: {entry['path']}")
            else:
                additions.append(entry)
        if not additions:
            continue
        matches = [r for r in index.get(row["catalog_section"], []) if r.get("record_id") == row["record_id"]]
        require(len(matches) == 1 and matches[0] == row, f"Plan/index row drift: {row['record_id']}")
        metadata_path = Path(row["metadata_path"])
        require(metadata_path == Path(row["current_path"]) / "run.json", f"Unexpected generated overview: {metadata_path}")
        require(str(metadata_path) in generated and generated[str(metadata_path)]["owner_record_id"] == row["record_id"],
                f"Overview is not registered generated metadata: {metadata_path}")
        before = ordinary(metadata_path)
        require(sha(before) == generated[str(metadata_path)]["sha256"], f"Generated overview hash drift: {metadata_path}")
        overview = json.loads(before)
        require(overview.get("schema") == "foundry-run-overview-v1" and overview.get("record") == row,
                f"Generated overview row drift: {metadata_path}")
        updated = copy.deepcopy(row)
        updated["support_policy_references"] = existing + additions
        row.update(updated)
        matches[0].update(updated)
        overview["record"] = updated
        after = encoded(overview)
        generated[str(metadata_path)]["sha256"] = sha(after)
        documents.append((metadata_path, before, after))
        changes.append({"record_id": row["record_id"], "catalog_id": row.get("catalog_id"), "added_support_references": additions})
    if changes:
        documents.extend([(index_path, index_bytes, encoded(index)), (plan_path, plan_bytes, encoded(plan))])
    return plan, documents, changes


def atomic_bytes(path, content, mode=0o600):
    path = Path(path)
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(temporary).unlink(missing_ok=True)


def install_intent(journal_path):
    journal_path = Path(journal_path).absolute()
    intent = json.loads(ordinary(journal_path))
    require(intent.get("schema") == "foundry-catalog-enrichment-intent-v1", "Unsupported enrichment intent")
    root = Path(intent["root"])
    verify_inventory(intent)
    plan_path = Path(intent["plan_path"])
    current_plan = json.loads(ordinary(plan_path))
    require(sha(encoded(current_plan["operations"])) == intent["original_operations_sha256"], "Original operation manifests changed")
    for change in intent["changes"]:
        rows = [r for r in current_plan["records"] if r.get("record_id") == change["record_id"]]
        require(len(rows) == 1, "Enrichment record is missing or ambiguous during recovery")
        derived = support_entries(rows[0], current_plan, root)
        require(all(entry in derived for entry in change["added_support_references"]),
                "Support evidence changed before enrichment installation/recovery")
    allowed = {str(plan_path), str(root / ".runs/index.json"), *intent["generated_metadata_paths"]}
    require(len(allowed) == len(intent["documents"]), "Duplicate or missing enrichment target")
    for document in intent["documents"]:
        path = Path(document["path"])
        require(str(path) in allowed and path.is_relative_to(root / ".runs"), f"Forbidden enrichment target: {path}")
        staged = journal_path.parent / document["staged"]
        require(staged.parent == journal_path.parent and staged.name.startswith(journal_path.name + ".after-"), "Unsafe intent staging path")
        require(sha(ordinary(staged)) == document["after_sha256"], f"Staged metadata hash mismatch: {staged}")
        actual = sha(ordinary(path))
        require(actual in {document["before_sha256"], document["after_sha256"]}, f"Concurrent metadata change: {path}")
    for document in intent["documents"]:
        path = Path(document["path"])
        if sha(ordinary(path)) == document["before_sha256"]:
            atomic_bytes(path, ordinary(journal_path.parent / document["staged"]), document["mode"])
        document["installed"] = True
        atomic_bytes(journal_path, encoded(intent))
    intent["state"] = "complete"
    intent["completed_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    atomic_bytes(journal_path, encoded(intent))
    return intent


def apply(plan_path, journal_path, plan, documents, changes):
    journal_path = Path(journal_path).absolute()
    control = Path(plan["root"]) / ".runs/_control"
    require(journal_path.is_relative_to(control) and journal_path.parent.is_dir(), "Journal must be an explicit existing private control directory")
    require(".." not in journal_path.parts, "Journal path must not traverse parent segments")
    for ancestor in (journal_path.parent, *journal_path.parent.parents):
        require(not ancestor.is_symlink(), f"Journal directory traverses symlink: {ancestor}")
    require(not journal_path.exists(), "Journal exists; review it and use --resume")
    require(all(sha(ordinary(path)) == sha(before) for path, before, _ in documents), "Metadata changed since preview")
    intent = {"schema": "foundry-catalog-enrichment-intent-v1", "state": "prepared",
              "root": plan["root"], "plan_path": str(Path(plan_path).absolute()),
              "inventory_path": plan["inventory_path"], "inventory_sha256": plan["inventory_sha256"],
              "original_operations_sha256": sha(encoded(plan["operations"])),
              "generated_metadata_paths": [str(path) for path, _, _ in documents[:-2]],
              "changes": changes, "documents": []}
    for number, (path, before, after) in enumerate(documents):
        staged = journal_path.with_name(journal_path.name + f".after-{number:03d}.json")
        require(not staged.exists(), f"Staging file already exists: {staged}")
        with staged.open("xb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(after)
            stream.flush()
            os.fsync(stream.fileno())
        intent["documents"].append({"path": str(path), "before_sha256": sha(before), "after_sha256": sha(after),
                                    "mode": stat.S_IMODE(path.stat().st_mode), "staged": staged.name, "installed": False})
    # Exclusive creation records the complete intent before any metadata replacement.
    with journal_path.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(encoded(intent))
        stream.flush()
        os.fsync(stream.fileno())
    directory = os.open(journal_path.parent, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return install_intent(journal_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--journal", type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    require(not args.resume or (args.apply and args.journal), "--resume requires --apply --journal")
    require(not args.apply or args.journal, "--apply requires --journal")
    if args.resume:
        intent = json.loads(ordinary(args.journal))
        require(intent.get("plan_path") == str(args.plan.absolute()), "Intent belongs to another plan")
        print(json.dumps(install_intent(args.journal), indent=2))
        return 0
    plan, documents, changes = prepare(args.plan)
    if args.apply and changes:
        report = apply(args.plan, args.journal, plan, documents, changes)
    else:
        report = {"schema": "foundry-catalog-enrichment-preview-v1", "applied": False,
                  "changes": changes, "metadata_files_to_replace": [str(p) for p, _, _ in documents],
                  "scope": "Support references derived from retained final source manifests; originals and frozen inventory remain unchanged."}
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (S.StorageError, OSError, ValueError, KeyError) as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        raise SystemExit(1)
