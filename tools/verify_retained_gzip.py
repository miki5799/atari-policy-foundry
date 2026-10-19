#!/usr/bin/env python3
"""Supplement a frozen migration manifest with logical hashes of original gzip.

Only regular files already named *.gz in operation.manifest are examined, at
operation.target / entry.path. Newly compressed files are never discovered.
Original transport size, mode, mtime and SHA-256 must match before inflation.
Inflation is streamed; no decompressed file is exported. Invalid original gzip
is retained unchanged and recorded as failed evidence. Only --output is written.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import zlib

BLOCK = 1024 * 1024


def now():
    return datetime.now(timezone.utc).isoformat()


def encoded(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()


def sha(content):
    return hashlib.sha256(content).hexdigest()


def absolute(path):
    return Path(os.path.abspath(os.fspath(path)))


def original_manifest_identity(plan):
    # Mutable execution state and generated overviews are deliberately omitted.
    # Every original entry, including non-gzip entries, remains bound here.
    owners = [{k: operation[k] for k in ("operation_id", "source", "target", "owner_record_ids", "manifest")}
              for operation in plan["operations"]]
    return sha(encoded(owners))


def planned_gzip(plan):
    root = absolute(plan["root"])
    seen = set()
    result = []
    for operation in plan["operations"]:
        target = absolute(operation["target"])
        if not target.is_relative_to(root / ".runs") or target.is_relative_to(root / ".runs/_control"):
            raise ValueError(f"Operation target is outside the final data store: {target}")
        for entry in operation["manifest"]:
            if entry.get("type") != "file" or not str(entry.get("path", "")).endswith(".gz"):
                continue
            relative = Path(entry["path"])
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(f"Unsafe original manifest path: {entry['path']}")
            path = target / relative
            if path in seen:
                raise ValueError(f"Original gzip belongs to more than one operation: {path}")
            if (not isinstance(entry.get("bytes"), int) or entry["bytes"] < 0
                    or not isinstance(entry.get("mode"), int) or not isinstance(entry.get("mtime_ns"), int)
                    or not re.fullmatch(r"[a-f0-9]{64}", str(entry.get("sha256", "")))):
                raise ValueError(f"Incomplete original transport metadata: {path}")
            seen.add(path)
            result.append((operation, entry, path))
    return result


def no_symlink_ancestors(path):
    for part in [path, *path.parents]:
        if part.is_symlink():
            raise ValueError(f"Path traverses a symlink: {part}")


def metadata(st):
    return {"bytes": st.st_size, "mode": stat.S_IMODE(st.st_mode), "mtime_ns": st.st_mtime_ns}


class TransportReader:
    """Hash the compressed bytes again while gzip reads them sequentially."""
    def __init__(self, raw):
        self.raw = raw
        self.digest = hashlib.sha256()
        self.bytes = 0

    def read(self, size=-1):
        content = self.raw.read(BLOCK if size < 0 else min(size, BLOCK))
        self.digest.update(content)
        self.bytes += len(content)
        return content

    def tell(self):
        return self.raw.tell()

    def seek(self, *args):
        raise OSError("Gzip verification requires a sequential read")


def verify_file(operation, entry, path):
    record = {"operation_id": operation["operation_id"], "owner_record_ids": operation["owner_record_ids"],
              "manifest_path": entry["path"], "original_path": str(Path(operation["source"]) / entry["path"]),
              "final_path": str(path), "started_at_utc": now(),
              "expected_transport": {k: entry[k] for k in ("bytes", "mode", "mtime_ns", "sha256")},
              "transport_verified_before_inflation": False, "logical_complete": False,
              "logical_sha256": None, "logical_bytes": None}
    logical = hashlib.sha256()
    logical_bytes = 0
    reader = None
    try:
        no_symlink_ancestors(path)
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("Original gzip is not a regular file at its final target")
        record["observed_transport_before"] = metadata(before)
        if metadata(before) != {k: entry[k] for k in ("bytes", "mode", "mtime_ns")}:
            raise ValueError("Original transport size/mode/mtime differs from the frozen manifest")
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as raw:
            opened = os.fstat(raw.fileno())
            if (opened.st_dev, opened.st_ino, metadata(opened)) != (before.st_dev, before.st_ino, metadata(before)):
                raise ValueError("Original gzip changed between metadata check and open")
            transport = hashlib.sha256()
            for block in iter(lambda: raw.read(BLOCK), b""):
                transport.update(block)
            record["observed_transport_sha256_before"] = transport.hexdigest()
            if transport.hexdigest() != entry["sha256"]:
                raise ValueError("Original compressed SHA-256 differs from the frozen manifest")
            checked = os.fstat(raw.fileno())
            if metadata(checked) != metadata(before):
                raise ValueError("Original gzip metadata changed during transport hashing")
            record["transport_verified_before_inflation"] = True
            raw.seek(0)
            if entry["bytes"] == 0:
                raise gzip.BadGzipFile("Empty original file has no gzip member")
            reader = TransportReader(raw)
            with gzip.GzipFile(fileobj=reader, mode="rb") as stream:
                for block in iter(lambda: stream.read(BLOCK), b""):
                    logical.update(block)
                    logical_bytes += len(block)
            record["transport_sha256_during_inflation"] = reader.digest.hexdigest()
            record["transport_bytes_during_inflation"] = reader.bytes
            if reader.bytes != entry["bytes"] or reader.digest.hexdigest() != entry["sha256"]:
                raise ValueError("Compressed bytes changed during logical verification")
            after = os.fstat(raw.fileno())
            current = path.lstat()
            record["observed_transport_after"] = metadata(after)
            if ((after.st_dev, after.st_ino, metadata(after)) != (before.st_dev, before.st_ino, metadata(before))
                    or not stat.S_ISREG(current.st_mode)
                    or (current.st_dev, current.st_ino, metadata(current)) != (before.st_dev, before.st_ino, metadata(before))):
                raise ValueError("Original gzip changed while reading; no logical hash is certified")
        record.update(state="verified_original_gzip", logical_complete=True,
                      logical_sha256=logical.hexdigest(), logical_bytes=logical_bytes)
    except (gzip.BadGzipFile, EOFError, zlib.error) as error:
        record.update(state="invalid_original_gzip" if record["transport_verified_before_inflation"] else "transport_or_read_error",
                      error={"type": type(error).__name__, "message": str(error)})
    except Exception as error:
        record.update(state="transport_or_read_error", error={"type": type(error).__name__, "message": str(error)})
    if not record["logical_complete"]:
        # A prefix hash is evidence of partial decoding, never a logical hash of
        # the archive. Damaged retained bytes are neither repaired nor replaced.
        record.update(decoded_prefix_bytes=logical_bytes, decoded_prefix_sha256=logical.hexdigest())
        if reader is not None:
            record.update(transport_prefix_bytes_during_inflation=reader.bytes,
                          transport_prefix_sha256_during_inflation=reader.digest.hexdigest())
    record["finished_at_utc"] = now()
    return record


class Evidence:
    def __init__(self, path, plan_path, plan):
        self.path = absolute(path)
        if self.path == absolute(plan_path):
            raise ValueError("Evidence must not replace the original plan")
        root = absolute(plan["root"])
        private_roots = [root / ".runs/_control", Path("/private/tmp"), Path(tempfile.gettempdir()).resolve()]
        if not any(self.path.is_relative_to(parent) for parent in private_roots):
            raise ValueError("--output must be private control evidence or a private temporary path")
        for operation in plan["operations"]:
            if any(self.path.is_relative_to(absolute(operation[k])) for k in ("source", "target", "staging") if operation.get(k)):
                raise ValueError("Evidence must not be written inside an original data owner")
        no_symlink_ancestors(self.path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Reserve once; a rerun uses a new evidence filename rather than silently
        # replacing an earlier verification result.
        fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)

    def write(self, value):
        fd, temporary = tempfile.mkstemp(prefix="." + self.path.name + ".", dir=self.path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(encoded(value))
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        finally:
            if os.path.lexists(temporary):
                os.unlink(temporary)


def verify(plan_path, output, expected_files=None, progress_every=25):
    plan_path = absolute(plan_path)
    plan_bytes = plan_path.read_bytes()
    plan = json.loads(plan_bytes)
    if plan.get("schema") != "foundry-storage-migration-v1":
        raise ValueError("Unsupported migration plan schema")
    if plan.get("state") != "complete":
        raise ValueError(f"Final targets require a completed migration; plan state is {plan.get('state')!r}")
    files = planned_gzip(plan)
    identity = original_manifest_identity(plan)
    report = {"schema": "foundry-retained-gzip-logical-evidence-v1", "state": "running", "passed": False,
              "started_at_utc": now(), "migration_id": plan["migration_id"], "source_plan": str(plan_path),
              "source_plan_sha256_at_start": sha(plan_bytes), "original_manifest_set_sha256": identity,
              "inventory_sha256": plan.get("inventory_sha256"), "planned_original_gzip_files": len(files),
              "planned_transport_bytes": sum(entry["bytes"] for _, entry, _ in files),
              "scope": "Supplement to unchanged original owner manifests: only their already-existing regular *.gz files at final targets. New compression is excluded; logical SHA-256 describes full decoded bytes, not a new baseline.",
              "entries": [], "errors": []}
    if expected_files is not None and len(files) != expected_files:
        report["errors"].append(f"Expected {expected_files} original gzip files, manifest contains {len(files)}")
    evidence = Evidence(output, plan_path, plan)
    evidence.write(report)
    try:
        for number, (operation, entry, path) in enumerate(files, 1):
            report["current_file"] = str(path)
            evidence.write(report)
            record = verify_file(operation, entry, path)
            report["entries"].append(record)
            report["completed_files"] = number
            evidence.write(report)
            if progress_every and (number % progress_every == 0 or number == len(files)):
                print(f"Retained gzip: {number}/{len(files)} checked; {sum(r['state'] != 'verified_original_gzip' for r in report['entries'])} errors", file=sys.stderr, flush=True)
        latest_plan = json.loads(plan_path.read_bytes())
        if original_manifest_identity(latest_plan) != identity:
            report["errors"].append("Original owner manifests or operation identity changed during verification")
    except BaseException as error:
        report["errors"].append(f"Interrupted: {type(error).__name__}: {error}")
        report["state"] = "interrupted"
        report["finished_at_utc"] = now()
        evidence.write(report)
        raise
    report.pop("current_file", None)
    report["state_counts"] = dict(Counter(r["state"] for r in report["entries"]))
    report["verified_logical_bytes"] = sum(r["logical_bytes"] for r in report["entries"] if r["logical_complete"])
    report["passed"] = not report["errors"] and all(r["logical_complete"] for r in report["entries"])
    report["state"] = "complete" if report["passed"] else "complete_with_errors"
    report["finished_at_utc"] = now()
    evidence.write(report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="New private evidence JSON; existing files are never replaced")
    parser.add_argument("--expected-files", type=int)
    parser.add_argument("--progress-every", type=int, default=25)
    args = parser.parse_args()
    try:
        report = verify(args.plan, args.output, args.expected_files, args.progress_every)
    except Exception as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"output": str(absolute(args.output)), "passed": report["passed"],
                      "original_gzip_files": report["planned_original_gzip_files"],
                      "transport_bytes": report["planned_transport_bytes"], "verified_logical_bytes": report["verified_logical_bytes"],
                      "state_counts": report["state_counts"], "errors": report["errors"]}, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
