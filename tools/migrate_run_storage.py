#!/usr/bin/env python3
"""Offline, journaled same-filesystem migration; never starts a learner.

Each owner is staged deepest source first, then installed shallowest target
first. This handles independently owned subtrees without copying their bytes.
Use only under the coordinator's maintenance/registry lock.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import uuid

MODULE = Path(__file__).resolve().parents[1] / "research/jaxatari/scaffolds/common/run_storage.py"
SPEC = importlib.util.spec_from_file_location("foundry_run_storage", MODULE)
S = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(S)


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read(path):
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def inventory_source(plan):
    """Prefer durable transaction evidence over a disposable code worktree."""
    snapshot = Path(plan["journal"]).parent / "inventory.json"
    path = snapshot if snapshot.exists() else Path(plan["inventory_path"])
    no_symlink_ancestors(path, Path(plan["root"]))
    if not path.is_file() or digest(path) != plan["inventory_sha256"]:
        raise S.StorageError(f"Frozen migration inventory is missing or changed: {path}")
    return path


def pin_inventory(plan_path):
    """Retain exact input bytes without changing the executed plan or owners."""
    plan_path = absolute(plan_path)
    plan = read(plan_path)
    home = plan_path.parent
    root = Path(plan["root"])
    if (home != Path(plan["journal"]).parent or not within(home, root / ".runs/_control/migrations")
            or plan_path.name != "plan.json"):
        raise S.StorageError("Inventory snapshots belong to their migration control directory")
    no_symlink_ancestors(home, root)
    source = inventory_source(plan)
    target = home / "inventory.json"
    if source != target:
        content = source.read_bytes()
        if hashlib.sha256(content).hexdigest() != plan["inventory_sha256"]:
            raise S.StorageError("Frozen inventory changed while retaining its snapshot")
        fd, temporary = tempfile.mkstemp(prefix=".inventory-", dir=home)
        try:
            with os.fdopen(fd, "wb") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            # Do not replace a concurrently created, possibly foreign snapshot.
            os.link(temporary, target)
            S._fsync_directory(home)
        finally:
            Path(temporary).unlink(missing_ok=True)
    return {"inventory_snapshot": str(inventory_source(plan)), "sha256": plan["inventory_sha256"]}


def within(path, parent):
    return path == parent or parent in path.parents


def absolute(path):
    return Path(os.path.abspath(path))


def no_symlink_ancestors(path, stop):
    for ancestor in (path, *path.parents):
        if ancestor.is_symlink():
            raise S.StorageError(f"Owner path traverses symlink: {ancestor}")
        if ancestor == stop:
            break


def manifest(root, exclusions=()):
    """lstat only: FIFOs, sockets and devices are never opened or hashed."""
    root = Path(root)
    excluded = {absolute(p) for p in exclusions}
    entries = []
    def walk(path):
        if absolute(path) in excluded:
            return
        st = path.lstat()
        item = {"path": str(path.relative_to(root)), "mode": stat.S_IMODE(st.st_mode)}
        if stat.S_ISLNK(st.st_mode):
            item.update(type="symlink", target=os.readlink(path))
        elif stat.S_ISDIR(st.st_mode):
            item["type"] = "directory"
        elif stat.S_ISREG(st.st_mode):
            item.update(type="file", bytes=st.st_size, sha256=digest(path), mtime_ns=st.st_mtime_ns)
        else:
            kind = "fifo" if stat.S_ISFIFO(st.st_mode) else "socket" if stat.S_ISSOCK(st.st_mode) else "character_device" if stat.S_ISCHR(st.st_mode) else "block_device" if stat.S_ISBLK(st.st_mode) else "other"
            item.update(type=kind, rdev=st.st_rdev)
        entries.append(item)
        if item["type"] == "directory":
            for child in sorted(path.iterdir(), key=lambda p: p.name):
                walk(child)
    walk(root)
    return entries


def comparable(entries):
    # Directory times change when owners are removed/installed; original file
    # timestamps remain part of verification, alongside all modes and hashes.
    return {e["path"]: e for e in entries}


def compression_path(plan):
    return Path(plan["root"]) / ".runs/_control/compression" / (plan["migration_id"] + ".json")


def verify_compressed(entry):
    path = Path(entry["compressed_path"])
    st = path.lstat()
    if not stat.S_ISREG(st.st_mode):
        raise S.StorageError(f"Compressed representation is not an ordinary file: {path}")
    if digest(path) != entry["transport_sha256"] or S._logical_hash(path) != entry["logical_sha256"]:
        raise S.StorageError(f"Compressed transport/logical hash mismatch: {path}")
    if st.st_size != entry["compressed_bytes"] or stat.S_IMODE(st.st_mode) != entry.get("transport_mode", entry["mode"]) or st.st_mtime_ns != entry.get("transport_mtime_ns", entry["mtime_ns"]):
        raise S.StorageError(f"Compressed size/mode/mtime mismatch: {path}")


def verify_manifest(root, expected, exclusions=(), compressed=()):
    actual = comparable(manifest(root, exclusions))
    wanted = comparable(expected)
    for entry in compressed:
        logical, transport = Path(entry["logical_path"]), Path(entry["compressed_path"])
        if not within(logical, Path(root)) or entry["state"] not in ("verified", "compressed"):
            continue
        relative = str(logical.relative_to(root))
        if relative not in wanted:
            continue
        original = wanted[relative]
        if original.get("sha256") != entry["logical_sha256"] or original.get("bytes") != entry["logical_bytes"] or original.get("mode") != entry["mode"] or original.get("mtime_ns") != entry["mtime_ns"]:
            raise S.StorageError(f"Compression record differs from original owner manifest: {logical}")
        verify_compressed(entry)
        if relative not in actual:
            actual[relative] = original
        if entry.get("transport_owned"):
            actual.pop(str(transport.relative_to(root)), None)
    if actual != wanted:
        missing = sorted(set(wanted) - set(actual))[:5]
        extra = sorted(set(actual) - set(wanted))[:5]
        changed = [p for p in wanted.keys() & actual.keys() if wanted[p] != actual[p]][:5]
        raise S.StorageError(f"Manifest differs at {root}: missing={missing}, extra={extra}, changed={changed}")


def check_maintenance(root, confirm_closed):
    state = S._load(root / ".local/jaxatari/run-storage-maintenance.json", {})
    if state.get("active") is not True or not confirm_closed:
        raise S.StorageError("Migration requires active maintenance and explicit --confirm-closed after fresh writer checks.")
    # The coordinator holds run-registry.lock for this operation. Acquiring
    # that same lock in this CLI would deadlock its intentional owner.


def _rows(inventory):
    return [("run", r) for r in inventory.get("records", [])] + [("run", r) for r in inventory.get("technical_packages", [])] + [("study", r) for r in inventory.get("studies", [])]


def create_plan(inventory_path, repository, plan_id=None):
    root = S.install_root(repository)
    inventory_path = absolute(inventory_path)
    inventory_bytes = inventory_path.read_bytes()
    inventory = json.loads(inventory_bytes)
    identifier = plan_id or (dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:8])
    if Path(identifier).name != identifier or identifier in (".", ".."):
        raise S.StorageError("Invalid migration identifier")
    home = root / ".runs/_control/migrations" / identifier
    no_symlink_ancestors(home, root)
    if home.exists():
        raise S.StorageError(f"Migration already exists: {home}")
    home.mkdir(parents=True)
    (home / "staging").mkdir()
    operations = []
    sources = {}
    catalog = []
    package_ids = {r["record_id"] for r in inventory.get("technical_packages", [])}
    for kind, original in _rows(inventory):
        row = dict(original)
        migration = row.get("migration", {})
        target = migration.get("target")
        source = row.get("path")
        record_id = row.get("record_id") or row.get("study_id")
        if not record_id:
            raise S.StorageError("Inventory row lacks stable record/study identity")
        row["record_id"] = record_id
        row["overview_kind"] = kind
        row["catalog_section"] = "studies" if kind == "study" else "technical_packages" if record_id in package_ids else "records"
        available = bool(source and os.path.lexists(source) and row.get("kind") != "deleted")
        row.update(current_path=target if available else None, available=available, metadata_path=None)
        catalog.append(row)
        if not available or not target:
            continue
        components = migration.get("components") or [{"source": source, "target": target, "role": "owner"}]
        for component in components:
            src, dst = absolute(component["source"]), absolute(component["target"])
            external_native = row.get("kind") == "generation_attempt" and src.parent == Path("/private/tmp/native-contexts")
            if external_native:
                try:
                    uuid.UUID(src.name)
                except ValueError as exc:
                    raise S.StorageError(f"External native owner must have an opaque UUID: {src}") from exc
            no_symlink_ancestors(src, src.parent if external_native else root)
            no_symlink_ancestors(dst, root)
            if (not within(src, root) and not external_native) or within(src, root / ".runs"):
                raise S.StorageError(f"Source outside unmigrated installation: {src}")
            if not within(dst, root / ".runs") or within(dst, home):
                raise S.StorageError(f"Target outside final .runs namespace: {dst}")
            if not src.is_dir() or src.is_symlink():
                raise S.StorageError(f"Owner is not an ordinary directory: {src}")
            if src.stat().st_dev != home.stat().st_dev:
                raise S.StorageError(f"Cross-volume migration refused: {src}")
            if os.path.lexists(dst):
                raise S.StorageError(f"Target already exists, refusing overwrite: {dst}")
            if str(src) in sources:
                existing = sources[str(src)]
                if existing["target"] != str(dst):
                    raise S.StorageError(f"One source assigned to conflicting targets: {src}")
                existing["owner_record_ids"].append(record_id)
                continue
            op_id = hashlib.sha256(str(src).encode()).hexdigest()[:20]
            operation = {"operation_id": op_id, "source": str(src), "target": str(dst), "staging": str(home / "staging" / op_id), "owner_record_ids": [record_id], "role": component.get("role", "owner")}
            sources[str(src)] = operation
            operations.append(operation)
    targets = [o["target"] for o in operations]
    if len(targets) != len(set(targets)):
        raise S.StorageError("Distinct owner sources have identical target paths")
    for operation in operations:
        src = Path(operation["source"])
        children = [o["source"] for o in operations if o is not operation and within(Path(o["source"]), src)]
        operation["excluded_source_owners"] = children
        operation["manifest"] = manifest(src, children)
    source_order = [o["operation_id"] for o in sorted(operations, key=lambda o: (-len(Path(o["source"]).parts), o["source"]))]
    target_order = [o["operation_id"] for o in sorted(operations, key=lambda o: (len(Path(o["target"]).parts), o["target"]))]
    plan = {"schema": "foundry-storage-migration-v1", "migration_id": identifier, "root": str(root), "created_at": now(), "inventory_path": str(inventory_path), "inventory_sha256": hashlib.sha256(inventory_bytes).hexdigest(), "operations": operations, "stage_order": source_order, "install_order": target_order, "records": catalog, "state": "planned", "journal": str(home / "journal.jsonl"), "generated_metadata": [], "previous_controls": {}}
    with (home / "inventory.json").open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(inventory_bytes)
        stream.flush()
        os.fsync(stream.fileno())
    S._fsync_directory(home)
    path = home / "plan.json"
    S.atomic_json(path, plan)
    return path


def event(plan, action, **data):
    path = Path(plan["journal"])
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"at": now(), "action": action, **data}, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def current_location(operation):
    found = [Path(operation[k]) for k in ("source", "staging", "target") if os.path.lexists(operation[k])]
    if len(found) != 1:
        raise S.StorageError(f"Ambiguous or missing owner location {operation['operation_id']}: {found}")
    return found[0]


def rename_owner(plan, operation, source, target):
    if source == target:
        return
    if os.path.lexists(target):
        raise S.StorageError(f"Refusing to overwrite {target}")
    no_symlink_ancestors(target.parent, Path(plan["root"]))
    missing = []
    ancestor = target.parent
    while not ancestor.exists():
        missing.append(str(ancestor))
        ancestor = ancestor.parent
    plan["created_parent_directories"] = sorted(set(plan.get("created_parent_directories", [])) | set(missing))
    modes = {p: stat.S_IMODE(p.stat().st_mode) for p in (source.parent, ancestor, source)}
    temporary_modes = [{"path": str(path), "alternative_path": str(target) if path == source else None, "mode": mode, "temporary_mode": mode | stat.S_IWUSR | stat.S_IXUSR} for path, mode in modes.items() if mode != (mode | stat.S_IWUSR | stat.S_IXUSR)]
    plan["temporary_modes"] = temporary_modes
    S.atomic_json(Path(plan["journal"]).parent / "plan.json", plan)
    event(plan, "rename_intent", operation_id=operation["operation_id"], source=str(source), target=str(target))
    try:
        for item in temporary_modes:
            os.chmod(item["path"], item["temporary_mode"])
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.stat().st_dev != target.parent.stat().st_dev:
            raise S.StorageError("Same-volume rename required")
        os.rename(source, target)
        S._fsync_directory(source.parent)
        S._fsync_directory(target.parent)
    finally:
        restore_temporary_modes(plan)
    event(plan, "rename_done", operation_id=operation["operation_id"], source=str(source), target=str(target))


def restore_temporary_modes(plan):
    for item in plan.get("temporary_modes", []):
        path = Path(item["path"])
        if not path.exists() and item.get("alternative_path"):
            path = Path(item["alternative_path"])
        if not path.exists():
            raise S.StorageError(f"Cannot restore journaled mode at {item['path']}")
        actual = stat.S_IMODE(path.stat().st_mode)
        if actual not in (item["mode"], item["temporary_mode"]):
            raise S.StorageError(f"Unexpected mode during journal recovery at {path}")
        os.chmod(path, item["mode"])
    plan["temporary_modes"] = []
    S.atomic_json(Path(plan["journal"]).parent / "plan.json", plan)


def verify_operation(operation, location, plan):
    excludes = []
    # Owners removed from the source are excluded by identity, even if an
    # empty intermediate directory remains. Target descendants have separate
    # ownership and must not be counted in their parent's residual manifest.
    if location == Path(operation["source"]):
        excludes.extend(operation["excluded_source_owners"])
    elif location == Path(operation["target"]):
        known = {e["path"] for e in operation["manifest"]}
        for other in plan["operations"]:
            target = Path(other["target"])
            if other is operation or not within(target, location):
                continue
            # New intermediate target directories are routing scaffolding,
            # not original owner content. Exclude their first new segment.
            relative = target.relative_to(location)
            prefix = Path()
            for segment in relative.parts:
                prefix = prefix / segment
                if str(prefix) not in known:
                    excludes.append(str(location / prefix))
                    break
        excludes.extend(m["path"] for m in plan.get("generated_metadata", []) if within(Path(m["path"]), location))
        # Generated conflict-safe metadata directories did not exist in the
        # original owner manifest and are omitted as complete subtrees.
        if ".run-storage" not in known:
            excludes.append(str(location / ".run-storage"))
    compressed = S._load(compression_path(plan), {"entries": []})["entries"] if location == Path(operation["target"]) else []
    verify_manifest(location, operation["manifest"], excludes, compressed)


def _restore_controls(plan):
    for name, previous in plan.get("previous_controls", {}).items():
        path = Path(plan["root"]) / ".runs" / name
        if previous is None:
            path.unlink(missing_ok=True)
        else:
            S.atomic_json(path, previous)


def publish(plan, plan_path):
    root = Path(plan["root"])
    if not plan["previous_controls"]:
        plan["previous_controls"] = {name: S._load(root / ".runs" / name) for name in ("index.json", "_control/relocations.json")}
        S.atomic_json(plan_path, plan)
    generated = {m["path"]: m for m in plan["generated_metadata"]}
    for row in plan["records"]:
        if row["available"]:
            row["storage_state"] = "verified_archived"
            row["current_writer_state"] = {"value": "closed_at_migration", "observed_at_utc": plan["writers_confirmed_closed_at"], "evidence": "explicit --confirm-closed with active coordinated maintenance"}
            owner = Path(row["current_path"])
            owner.mkdir(parents=True, exist_ok=True)
            meta = S.overview_path(owner, row["overview_kind"])
        else:
            # Tombstones/planned slots have no data container, but still need
            # immutable catalog evidence for complete index reconstruction.
            safe_id = hashlib.sha256(row["record_id"].encode()).hexdigest()
            meta = root / ".runs/_control/records" / (safe_id + ".json")
        row["metadata_path"] = str(meta)
        # Persist the intent before creating the extra overview. Recovery can
        # verify and remove only that generated file, never original metadata.
        if str(meta) not in generated:
            if meta.exists():
                raise S.StorageError(f"Overview target unexpectedly exists: {meta}")
            generated[str(meta)] = {"path": str(meta), "owner_record_id": row["record_id"], "sha256": None}
            plan["generated_metadata"] = list(generated.values())
            S.atomic_json(plan_path, plan)
        if row["available"]:
            S.write_overview(row, row["overview_kind"])
        else:
            S.atomic_json(meta, {"schema": "foundry-run-overview-v1", "record": row})
        generated[str(meta)]["sha256"] = digest(meta)
        plan["generated_metadata"] = list(generated.values())
        S.atomic_json(plan_path, plan)
    rules = [{"original_prefix": o["source"], "target_prefix": o["target"], "owner_record_id": o["owner_record_ids"][0]} for o in plan["operations"]]
    tombstones, absent = [], []
    for row in plan["records"]:
        if row["available"] or not row.get("path"):
            continue
        entry = {"original_prefix": row["path"], "owner_record_id": row["record_id"], "reason": row.get("kind", "absent")}
        (tombstones if row.get("kind") == "deleted" else absent).append(entry)
    for rule in rules:
        if any(within(Path(rule["original_prefix"]), Path(item["original_prefix"])) for item in tombstones + absent):
            raise S.StorageError("An available relocation is beneath an unavailable original path")
    S.atomic_json(root / ".runs/_control/relocations.json", {"schema": "foundry-relocations-v1", "rules": rules, "tombstones": tombstones, "absent": absent})
    index = {"schema": "foundry-run-index-v1", "migration_id": plan["migration_id"]}
    for section in ("records", "technical_packages", "studies"):
        index[section] = [r for r in plan["records"] if r["catalog_section"] == section]
    S.atomic_json(root / ".runs/index.json", index)
    publish_planned_slots(plan, plan_path)


def publish_planned_slots(plan, plan_path):
    """Retain never-opened slot evidence without inventing run containers."""
    inventory = inventory_source(plan)
    slots = read(inventory).get("planned_generation_slots", [])
    if not slots:
        return
    root = Path(plan["root"])
    name = "_control/planned-generation-slots.json"
    control = root / ".runs" / name
    if name not in plan["previous_controls"]:
        plan["previous_controls"][name] = S._load(control)
        S.atomic_json(plan_path, plan)
    scope = "frozen_inventory_20261019" if plan["migration_id"] == "run-storage-20261019" else "frozen_migration_inventory"
    S.atomic_json(control, {"schema": "foundry-planned-generation-slots-v1", "scope": scope,
                            "inventory_sha256": plan["inventory_sha256"], "slots": slots})
    index = read(root / ".runs/index.json")
    index["planned_generation_slots"] = slots
    index["planned_generation_slots_scope"] = scope
    S.atomic_json(root / ".runs/index.json", index)
    event(plan, "planned_slots_catalogued", count=len(slots), scope=scope)


def migrate(plan_path, confirm_closed=False):
    plan_path = Path(plan_path)
    plan = read(plan_path)
    root = Path(plan["root"])
    check_maintenance(root, confirm_closed)
    restore_temporary_modes(plan)
    if plan["state"] == "rolled_back":
        raise S.StorageError("Rolled-back plan cannot be silently reused; make a fresh plan")
    operations = {o["operation_id"]: o for o in plan["operations"]}
    if plan["state"] == "complete":
        verify(plan_path)
        return plan
    plan.setdefault("writers_confirmed_closed_at", now())
    plan["state"] = "staging"
    S.atomic_json(plan_path, plan)
    for key in plan["stage_order"]:
        operation = operations[key]
        location = current_location(operation)
        if location == Path(operation["source"]):
            verify_operation(operation, location, plan)
            rename_owner(plan, operation, location, Path(operation["staging"]))
        elif location == Path(operation["staging"]):
            verify_operation(operation, location, plan)
        # A target indicates that installation had already begun before a
        # previous interruption; it is independently verified below.
    plan["state"] = "installing"
    S.atomic_json(plan_path, plan)
    for key in plan["install_order"]:
        operation = operations[key]
        location = current_location(operation)
        if location == Path(operation["staging"]):
            verify_operation(operation, location, plan)
            rename_owner(plan, operation, location, Path(operation["target"]))
        verify_operation(operation, Path(operation["target"]), plan)
    plan["state"] = "publishing"
    S.atomic_json(plan_path, plan)
    publish(plan, plan_path)
    plan["state"] = "complete"
    plan["completed_at"] = now()
    S.atomic_json(plan_path, plan)
    verify(plan_path)
    event(plan, "migration_complete")
    return plan


def verify(plan_path):
    plan = read(plan_path)
    for operation in plan["operations"]:
        location = current_location(operation)
        verify_operation(operation, location, plan)
    for metadata in plan.get("generated_metadata", []):
        if plan["state"].startswith("rolling_back") and not Path(metadata["path"]).exists():
            continue
        if metadata.get("sha256") and digest(metadata["path"]) != metadata["sha256"]:
            raise S.StorageError(f"Generated overview changed: {metadata['path']}")
    return {"operations_verified": len(plan["operations"]), "state": plan["state"]}


def rollback(plan_path, confirm_closed=False):
    plan_path = Path(plan_path)
    plan = read(plan_path)
    check_maintenance(Path(plan["root"]), confirm_closed)
    restore_temporary_modes(plan)
    if plan["state"] == "rolled_back":
        return verify(plan_path)
    # Verify all original bytes before any destructive rollback action.
    verify(plan_path)
    restore_compressed(plan)
    plan["state"] = "rolling_back_metadata"
    S.atomic_json(plan_path, plan)
    for metadata in plan.get("generated_metadata", []):
        path = Path(metadata["path"])
        if path.exists():
            if metadata.get("sha256") and digest(path) != metadata["sha256"]:
                raise S.StorageError(f"Refusing removal of edited overview: {path}")
            mode = path.parent.stat().st_mode
            try:
                os.chmod(path.parent, stat.S_IMODE(mode) | stat.S_IWUSR)
                path.unlink()
            finally:
                os.chmod(path.parent, stat.S_IMODE(mode))
            if path.parent.name == ".run-storage":
                owner_mode = stat.S_IMODE(path.parent.parent.stat().st_mode)
                try:
                    os.chmod(path.parent.parent, owner_mode | stat.S_IWUSR)
                    path.parent.rmdir()
                finally:
                    os.chmod(path.parent.parent, owner_mode)
    plan["generated_metadata"] = []
    _restore_controls(plan)
    S.atomic_json(plan_path, plan)
    operations = {o["operation_id"]: o for o in plan["operations"]}
    def remove_empty_created():
        for text in sorted(plan.get("created_parent_directories", []), key=lambda p: -len(Path(p).parts)):
            path = Path(text)
            if not path.exists() or not path.is_dir() or path.is_symlink():
                continue
            # Never remove an owner while its original bytes still live here.
            if any(path == Path(o["target"]) and os.path.lexists(o["target"]) for o in plan["operations"]):
                continue
            if any(path.iterdir()):
                continue
            mode = stat.S_IMODE(path.parent.stat().st_mode)
            try:
                os.chmod(path.parent, mode | stat.S_IWUSR)
                path.rmdir()
            finally:
                os.chmod(path.parent, mode)
    # Remove target descendants before their parents. Target namespace dirs
    # created for component-only owners can remain empty; no original bytes.
    for key in reversed(plan["install_order"]):
        op = operations[key]
        location = current_location(op)
        if location == Path(op["target"]):
            rename_owner(plan, op, location, Path(op["staging"]))
            remove_empty_created()
    for key in reversed(plan["stage_order"]):
        op = operations[key]
        location = current_location(op)
        if location == Path(op["staging"]):
            rename_owner(plan, op, location, Path(op["source"]))
    plan["state"] = "rolled_back"
    S.atomic_json(plan_path, plan)
    verify(plan_path)
    event(plan, "rollback_complete")
    return plan


META_WORDS = ("config", "plan", "manifest", "reservation", "status", "freeze", "result", "budget", "contract", "receipt", "launch", "prepared")


def _save_compression(path, log, entries):
    log["entries"] = list(entries.values())
    log["updated_at"] = now()
    S.atomic_json(path, log)


def restore_compressed(plan):
    path = compression_path(plan)
    log = S._load(path, {"entries": []})
    for entry in log["entries"]:
        if entry["state"] not in ("verified", "compressed", "restored"):
            raise S.StorageError("Finish interrupted compression before rollback")
        source = Path(entry["logical_path"])
        target = Path(entry["compressed_path"])
        if entry["state"] == "restored" and not target.exists():
            continue
        if target.exists():
            verify_compressed(entry)
        directory_mode = stat.S_IMODE(source.parent.stat().st_mode)
        temporary = source.with_name(source.name + ".restore-" + plan["migration_id"])
        try:
            os.chmod(source.parent, directory_mode | stat.S_IWUSR)
            if not source.exists():
                if temporary.exists():
                    # A recorded interrupted restoration may leave this exact
                    # tool-owned temporary. Verify before publishing it.
                    if digest(temporary) != entry["logical_sha256"]:
                        temporary.unlink()
                if not temporary.exists():
                    with gzip.open(target, "rb") as inp, temporary.open("xb") as out:
                        for block in iter(lambda: inp.read(1024 * 1024), b""):
                            out.write(block)
                        out.flush()
                        os.fsync(out.fileno())
                if digest(temporary) != entry["logical_sha256"]:
                    raise S.StorageError(f"Restored original hash mismatch: {source}")
                os.chmod(temporary, entry["mode"])
                os.utime(temporary, ns=(entry["mtime_ns"], entry["mtime_ns"]))
                os.rename(temporary, source)
                S._fsync_directory(source.parent)
            elif digest(source) != entry["logical_sha256"]:
                raise S.StorageError(f"Refusing to replace changed original: {source}")
            if stat.S_IMODE(source.stat().st_mode) != entry["mode"] or source.stat().st_mtime_ns != entry["mtime_ns"]:
                raise S.StorageError(f"Restored original mode/mtime mismatch: {source}")
            if entry.get("transport_owned") and target.exists():
                target.unlink()
                S._fsync_directory(source.parent)
            entry["state"] = "restored"
            S.atomic_json(path, log)
        finally:
            temporary.unlink(missing_ok=True)
            os.chmod(source.parent, directory_mode)


def _frozen_json(plan, original_path):
    """Use the immutable owner manifest, never a completed label as baseline."""
    original_path = absolute(original_path)
    matches = [operation for operation in plan['operations'] if within(original_path, Path(operation['source']))]
    if not matches:
        raise S.StorageError(f'Qualification metadata has no original owner: {original_path}')
    operation = max(matches, key=lambda item: len(Path(item['source']).parts))
    relative = str(original_path.relative_to(operation['source']))
    originals = [entry for entry in operation['manifest'] if entry['path'] == relative and entry['type'] == 'file']
    if len(originals) != 1:
        raise S.StorageError(f'Qualification metadata is not a frozen original file: {original_path}')
    expected = originals[0]
    physical = Path(operation['target']) / relative
    if not physical.exists():
        physical = Path(str(physical) + '.gz')
    no_symlink_ancestors(physical, Path(plan['root']))
    if not physical.is_file() or S._logical_hash(physical) != expected['sha256']:
        raise S.StorageError(f'Qualification metadata differs from original manifest: {original_path}')
    opener = gzip.open if str(physical).endswith('.gz') else open
    with opener(physical, 'rt', encoding='utf-8') as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise S.StorageError(f'Qualification metadata is not an object: {original_path}')
    return value, {'original_path': str(original_path), 'current_path': str(physical), 'sha256': expected['sha256']}


def qualify_compression(plan, row):
    """Read-only success qualification, including learner and evaluation phases.

    A legacy completed evaluation can coexist with a failed learner. Only a
    zero exit, an explicitly accepted budget stop, or a closed held-finish
    protocol qualifies it. Controlled searches require their actual final
    gameplay/reporting success independently of a finished search label.
    """
    identifier = row['record_id']
    status_spec = row.get('status') or {}
    state = status_spec.get('value') if isinstance(status_spec, dict) else status_spec
    summary = row.get('result_summary') or {}
    if state not in ('completed', 'finished') or summary.get('research_contract_status') in ('not_accepted', 'rejected'):
        raise S.StorageError(f'Non-success or unaccepted run is ineligible: {identifier} ({state})')
    if not isinstance(status_spec, dict) or not status_spec.get('source') or not row.get('result_path'):
        raise S.StorageError(f'Actual frozen status and result metadata are required: {identifier}')
    status, status_evidence = _frozen_json(plan, status_spec['source'])
    result, result_evidence = _frozen_json(plan, row['result_path'])
    if any(value.get('research_contract_status') in ('not_accepted', 'rejected') for value in (status, result)):
        raise S.StorageError(f'Rejected research contract cannot be compressed: {identifier}')
    phases = ('gameplay_status', 'reporting_status')
    if state == 'finished' or any(key in result or key in status for key in phases):
        if result.get('gameplay_status') != 'completed' or result.get('reporting_status') != 'succeeded':
            raise S.StorageError(f'Actual gameplay/reporting did not both succeed: {identifier}')
        if (result.get('scoring') or {}).get('status') not in (None, 'complete'):
            raise S.StorageError(f'Final scoring is incomplete: {identifier}')
    if state == 'finished':
        if status.get('phase') != 'finished' or status.get('state') not in (None, 'finished'):
            raise S.StorageError(f'Actual search lifecycle is not finished: {identifier}')
        qualification = 'finished_search_completed_gameplay_succeeded_reporting'
    else:
        if status.get('state', status.get('status')) != 'completed':
            raise S.StorageError(f'Actual lifecycle is not completed: {identifier}')
        ocatari_panel = (isinstance(result.get('artifact'), dict) and (result.get('regime') or {}).get('artifact_eligible') is True
                         and result.get('completion_rate') == 1.0 and isinstance(result.get('episodes'), list) and bool(result['episodes']))
        if result.get('status') != 'completed' and not ocatari_panel:
            raise S.StorageError(f'Actual evaluation result is not completed: {identifier}')
        exits = [value['learner_exit_code'] for value in (status, result) if 'learner_exit_code' in value]
        if not exits or any(not isinstance(code, int) or isinstance(code, bool) for code in exits) or len(set(exits)) != 1:
            raise S.StorageError(f'Learner exit is missing, invalid or inconsistent: {identifier}')
        code = exits[0]
        if code == 0:
            qualification = 'completed_learner_exit_zero'
        elif code < 0 and status.get('learning_budget_exhausted') is True:
            qualification = 'completed_accepted_learning_budget_stop'
        else:
            completion = status.get('completion') or {}
            held = completion.get('held_request') or {}
            accepted_finish = (code == -9 and status.get('learning_stop_reason') == result.get('learning_stop_reason') == 'explicit_finish'
                and status.get('learner_status') == result.get('learner_status') == 'ready_stopped'
                and completion == result.get('completion') and completion.get('protocol') == 'held-finish-ready-v1'
                and completion.get('state') == 'ready-stopped-and-closed' and held.get('protocol') == 'held-finish-ready-v1'
                and bool(held.get('request_id')) and bool(held.get('policy_sha256'))
                and isinstance(completion.get('closed_accounting'), dict) and bool(completion['closed_accounting'])
                and (status.get('native_capture') or {}).get('drain_threads_stopped') is True)
            if not accepted_finish:
                raise S.StorageError(f'Completed evaluation has nonzero learner exit without accepted budget or held-finish closure: {identifier} ({code})')
            qualification = 'completed_held_finish_ready_stopped_and_closed'
    return {'record_id': identifier, 'qualification': qualification, 'status': status_evidence, 'result': result_evidence,
            'learner_exit_code': status.get('learner_exit_code', result.get('learner_exit_code')),
            'learning_budget_exhausted': status.get('learning_budget_exhausted'),
            'learning_stop_reason': status.get('learning_stop_reason', result.get('learning_stop_reason')),
            'completion_protocol': (status.get('completion') or {}).get('protocol'),
            'completion_state': (status.get('completion') or {}).get('state'),
            'gameplay_status': result.get('gameplay_status'), 'reporting_status': result.get('reporting_status')}


def compress(plan_path, attestation_path):
    plan = read(plan_path)
    check_maintenance(Path(plan["root"]), True)
    if plan["state"] != "complete":
        raise S.StorageError("Compression requires a completely verified migration")
    attest = read(attestation_path)
    if attest.get("schema") != "foundry-compression-attestation-v1":
        raise S.StorageError("Invalid compression attestation schema")
    declarations = {r["record_id"]: r for r in attest.get("records", [])}
    if len(declarations) != len(attest.get("records", [])):
        raise S.StorageError("Duplicate compression attestation identity")
    records = {r["record_id"]: r for r in plan["records"]}
    output = compression_path(plan)
    log = S._load(output, {"schema": "foundry-compression-manifest-v1", "migration_id": plan["migration_id"], "entries": []})
    entries = {e["logical_path"]: e for e in log["entries"]}
    originals = {str(Path(o["target"]) / e["path"]): e for o in plan["operations"] for e in o["manifest"] if e["type"] == "file"}
    for identifier, declaration in declarations.items():
        row = records.get(identifier)
        if not row or not row["available"] or declaration.get("successful") is not True or declaration.get("writers_closed") is not True or not declaration.get("snapshot_utc"):
            raise S.StorageError(f"Incomplete successful/closed attestation: {identifier}")
        qualification = qualify_compression(plan, row)
        if not declaration.get("result_sha256") or declaration["result_sha256"] != qualification['result']['sha256']:
            raise S.StorageError(f"Original result hash required and must match frozen result: {identifier}")
    # Preflight the complete declaration set before writing any transport. An
    # overbroad attestation cannot partially compress earlier eligible rows.
    for identifier in declarations:
        row = records[identifier]
        owner = Path(row["current_path"])
        candidates = [(Path(o["target"]) / e["path"], e)
                      for o in plan["operations"] if identifier in o["owner_record_ids"]
                      for e in o["manifest"] if e["type"] == "file"]
        for source, original in sorted(candidates, key=lambda pair: str(pair[0])):
            previous = entries.get(str(source))
            if not source.exists():
                if previous and previous["state"] in ("verified", "compressed"):
                    verify_compressed(previous)
                    previous["state"] = "compressed"
                    _save_compression(output, log, entries)
                continue
            name = source.name
            st = source.lstat()
            if not stat.S_ISREG(st.st_mode) or source.suffix not in (".json", ".jsonl") or st.st_size < 1024 * 1024 or any(word in source.stem.lower() for word in META_WORDS):
                continue
            relative = source.relative_to(owner)
            if "capsule" not in relative.parts and not any(word in name.lower() for word in ("history", "trajectory", "trace", "export")):
                continue
            if st.st_size != original["bytes"] or stat.S_IMODE(st.st_mode) != original["mode"] or st.st_mtime_ns != original["mtime_ns"] or digest(source) != original["sha256"]:
                raise S.StorageError(f"Source differs from frozen original owner manifest: {source}")
            target = Path(str(source) + ".gz")
            original_transport = originals.get(str(target))
            if os.path.lexists(target):
                transport_stat = target.lstat()
                if not stat.S_ISREG(transport_stat.st_mode):
                    raise S.StorageError(f"Compressed target is not an ordinary file: {target}")
                tool_owned = bool(previous and previous.get("transport_owned") and previous.get("logical_sha256") == original["sha256"])
                if not tool_owned and not original_transport:
                    raise S.StorageError(f"Unknown existing compressed target cannot be reused: {target}")
                if original_transport and digest(target) != original_transport["sha256"]:
                    raise S.StorageError(f"Original compressed file has changed: {target}")
            else:
                tool_owned = True
            temporary = Path(str(target) + ".tmp-" + uuid.uuid4().hex)
            entry = {"owner_record_id": identifier, "logical_path": str(source), "compressed_path": str(target), "logical_sha256": original["sha256"], "logical_bytes": original["bytes"], "mode": original["mode"], "mtime_ns": original["mtime_ns"], "state": "planned", "transport_owned": tool_owned, "temporary_path": str(temporary)}
            entries[str(source)] = entry
            _save_compression(output, log, entries)
            directory_mode = stat.S_IMODE(source.parent.stat().st_mode)
            try:
                os.chmod(source.parent, directory_mode | stat.S_IWUSR)
                if previous and previous.get("temporary_path"):
                    stale = Path(previous["temporary_path"])
                    if stale != target and stale.parent == source.parent and stale.name.startswith(target.name + ".tmp-"):
                        if stale.is_symlink():
                            raise S.StorageError(f"Interrupted temporary changed into symlink: {stale}")
                        stale.unlink(missing_ok=True)
                if not target.exists():
                    with source.open("rb") as inp, temporary.open("xb") as raw:
                        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", compresslevel=6, mtime=0) as out:
                            for block in iter(lambda: inp.read(1024 * 1024), b""):
                                out.write(block)
                        raw.flush()
                        os.fsync(raw.fileno())
                    h = hashlib.sha256()
                    with gzip.open(temporary, "rb") as check:
                        for block in iter(lambda: check.read(1024 * 1024), b""):
                            h.update(block)
                    if h.hexdigest() != original["sha256"]:
                        raise S.StorageError(f"Gzip roundtrip failed: {source}")
                    os.chmod(temporary, original["mode"])
                    os.utime(temporary, ns=(original["mtime_ns"], original["mtime_ns"]))
                    os.rename(temporary, target)
                if S._logical_hash(target) != original["sha256"]:
                    raise S.StorageError(f"Existing compressed representation conflicts: {target}")
                transport_stat = target.stat()
                entry.update(transport_sha256=digest(target), compressed_bytes=transport_stat.st_size, transport_mode=stat.S_IMODE(transport_stat.st_mode), transport_mtime_ns=transport_stat.st_mtime_ns, state="verified")
                _save_compression(output, log, entries)
                verify_compressed(entry)
                if source.stat().st_mtime_ns != original["mtime_ns"] or source.stat().st_size != original["bytes"] or digest(source) != original["sha256"]:
                    raise S.StorageError(f"Writer changed source during compression: {source}")
                source.unlink()
                S._fsync_directory(source.parent)
                entry["state"] = "compressed"
                _save_compression(output, log, entries)
            finally:
                temporary.unlink(missing_ok=True)
                os.chmod(source.parent, directory_mode)
    # Verify all selected entries after recovery as well as newly compressed ones.
    for entry in log["entries"]:
        if entry["state"] in ("verified", "compressed"):
            verify_compressed(entry)
            if not Path(entry["logical_path"]).exists():
                entry["state"] = "compressed"
    _save_compression(output, log, entries)
    verify(plan_path)
    return {"manifest": str(output), "compressed_files": len(log["entries"]), "logical_bytes": sum(e["logical_bytes"] for e in log["entries"]), "compressed_bytes": sum(e.get("compressed_bytes", 0) for e in log["entries"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("inventory")
    p.add_argument("--repository", required=True)
    p.add_argument("--id")
    for name in ("migrate", "verify", "rollback"):
        p = sub.add_parser(name)
        p.add_argument("plan")
        if name != "verify":
            p.add_argument("--confirm-closed", action="store_true")
    p = sub.add_parser("complete-catalog")
    p.add_argument("plan")
    p.add_argument("--confirm-closed", action="store_true")
    p = sub.add_parser("pin-inventory")
    p.add_argument("plan")
    p = sub.add_parser("compress")
    p.add_argument("plan")
    p.add_argument("--closed-records", required=True)
    p = sub.add_parser("rebuild-index")
    p.add_argument("--repository", required=True)
    p.add_argument("--output")
    args = parser.parse_args()
    try:
        if args.command == "plan":
            result = {"plan": str(create_plan(args.inventory, args.repository, args.id))}
        elif args.command == "compress":
            result = compress(args.plan, args.closed_records)
        elif args.command == "verify":
            result = verify(args.plan)
        elif args.command == "pin-inventory":
            result = pin_inventory(args.plan)
        elif args.command == "complete-catalog":
            plan = read(args.plan)
            check_maintenance(Path(plan["root"]), args.confirm_closed)
            if plan["state"] != "complete":
                raise S.StorageError("Catalog completion requires completed migration")
            publish_planned_slots(plan, Path(args.plan))
            result = {"planned_slots_catalogued": len(read(inventory_source(plan)).get("planned_generation_slots", []))}
        elif args.command == "rebuild-index":
            rebuilt = S.rebuild_index(args.repository, args.output)
            result = {"counts": {key: len(rebuilt[key]) for key in ("records", "technical_packages", "studies")}, "output": args.output}
        else:
            plan = globals()[args.command](args.plan, args.confirm_closed)
            result = {"state": plan.get("state"), "migration_id": plan.get("migration_id")}
        print(json.dumps(result, indent=2))
    except (S.StorageError, OSError, ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
