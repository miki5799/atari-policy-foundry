#!/usr/bin/env python3
"""Preserve small finalized learning notes from actual central-run freezes.

Only results/learning-notes/** and results/learning-notes.json are written.
The five allowed note names are copied byte-for-byte, including historical
paths. No policy, game, runtime or model is imported or executed. Raw events,
conversations, development databases and non-frozen capsules are excluded.
Existing snapshots are immutable; changed evidence gets a separate snapshot.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import gzip
import json
import os
from pathlib import Path
import re
import tempfile

from export_run_artifacts import discover_runs, logical_bytes, logical_exists, source_root


ALLOWED = ("MODEL.md", "FRONTIERS.md", "MEMORY.md", "LEARNING_REPORT.md", "STOP.json")
CONFIG_KEYS = ("run_id", "game", "branch", "source_commit", "simulator", "upstream_commit", "scaffold_version",
               "model", "reasoning_effort", "run_kind", "capsule_manifest_sha256")
FREEZE_KEYS = ("frozen_at", "policy_sha256", "run_kind", "learner_exit_code",
               "stop_reason", "stop_note", "stop_certificate_required", "stop_certificate_valid")
STATUS_KEYS = ("state", "started_at", "learning_finished_at", "finished_at", "learner_exit_code")
IDENTITY_KEYS = ("commit", "dirty", "upstream_commit", "python")
LABEL = "Historical learner-authored/frozen learning notes; unvalidated and possibly retained templates. Never current rules or independent-discovery input."
SECRET = re.compile(rb"(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|glpat-[A-Za-z0-9_-]{16,}|AKIA[A-Z0-9]{16}|Bearer\s+[A-Za-z0-9._-]{16,})", re.I)
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
PERSONAL_PATH = re.compile(r"(?<![A-Za-z0-9_./-])(?:[A-Za-z]:\\|/(?:Users|home|private|var/folders)/)[^\s\"'<>]*")


def sha(content):
    return hashlib.sha256(content).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()


def selected(data, keys):
    # Context metadata is deliberately bounded; original note bytes are never
    # sanitized. Exact config/freeze source hashes identify the omitted fields.
    result = {k: data[k] for k in keys if k in data}
    for k, value in result.items():
        if isinstance(value, str):
            result[k] = PERSONAL_PATH.sub("<historical-source-path>", value)
    return result


class Sources:
    def __init__(self, root):
        self.root, self.records = source_root(root), {}

    def bytes(self, path):
        if path.is_symlink() or not path.resolve().is_relative_to(self.root):
            raise ValueError("Frozen learning-note source escapes the selected repository")
        content = logical_bytes(path, self.root)
        relative = path.relative_to(self.root).as_posix()
        self.records[relative] = {"source_path": relative, "sha256": sha(content), "bytes": len(content)}
        return content

    def json(self, path):
        return json.loads(self.bytes(path)) if logical_exists(path, self.root) else {}

    def verify(self):
        for rel, record in self.records.items():
            content = logical_bytes(self.root / rel, self.root)
            if sha(content) != record["sha256"] or len(content) != record["bytes"]:
                raise ValueError(f"Source changed during export: {rel}")


class Writer:
    def __init__(self, output):
        self.output = output.resolve()
        self.written = self.preserved = 0

    def validate(self, path):
        if not path.is_relative_to(self.output):
            raise ValueError("Learning-note output leaves the selected repository")
        relative = path.relative_to(self.output)
        if relative.as_posix() != "results/learning-notes.json" and relative.parts[:2] != ("results", "learning-notes"):
            raise ValueError("Learning-note output is outside its declared collection")
        if not path.resolve().is_relative_to(self.output) or any(p.is_symlink() for p in [path, *path.parents] if p.is_relative_to(self.output)):
            raise ValueError("Learning-note output contains a symlink or escapes the selected repository")

    def put(self, path, content, *, generated_index=False):
        self.validate(path)
        if path.exists():
            if path.read_bytes() == content:
                self.preserved += 1
                return
            if not generated_index:
                raise ValueError("Refusing to overwrite an existing immutable learning-note artifact")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        self.written += 1


def collect(source, date, run_ids=None):
    source = source_root(source)
    sources, plans, absent = Sources(source), [], []
    store = source / ".local/jaxatari/runs"
    indexed = (source / ".runs/index.json").is_file()
    if not source.is_dir() or (not indexed and (not store.is_dir() or not store.resolve().is_relative_to(source))):
        raise ValueError("Source repository must contain its local .local/jaxatari/runs store")
    if indexed and run_ids is None:
        raise ValueError("Select an explicit --run-id cohort before publishing learning notes from the shared catalog")
    paths, storage_rows = discover_runs(source, run_ids)
    if not indexed:
        paths = {p.parents[2].name: p.parents[2] for p in store.glob("*/private/frozen/freeze.json*")
                 if run_ids is None or p.parents[2].name in run_ids}
    freezes = []
    for rid, run in sorted(paths.items()):
        for relative in ("private/frozen/freeze.json", "final/freeze.json"):
            path = run / relative
            if logical_exists(path, source):
                freezes.append((rid, run, path))
                break
    if not freezes and not indexed:
        raise ValueError("No actual freezes found; refusing to replace the collection index")
    for rid, run, freeze_path in freezes:
        if not SAFE_ID.fullmatch(rid):
            raise ValueError("Unsafe central-run directory name")
        freeze = sources.json(freeze_path)
        registered = freeze.get("research_artifacts") or {}
        if not isinstance(registered, dict):
            raise ValueError(f"Unsupported research_artifacts schema: {run.name}")
        notes = []
        for name in ALLOWED:
            path = freeze_path.parent / name
            expected = registered.get(name)
            if not logical_exists(path, source):
                if expected is not None:
                    raise ValueError(f"Registered frozen note is missing: {run.name}/{name}")
                continue
            content = sources.bytes(path)
            actual = sha(content)
            if expected is not None and actual != expected:
                raise ValueError(f"Registered frozen note hash mismatch: {run.name}/{name}")
            if SECRET.search(content):
                raise ValueError(f"Credential-pattern match: {run.name}/{name}; exact content withheld; no values printed")
            notes.append({"run_id": rid, "name": name,
                          "source_path": path.relative_to(source).as_posix(), "bytes": len(content), "sha256": actual,
                          "registered_freeze_sha256": expected,
                          "registration_scope": "Original research_artifacts hash verified" if expected is not None else "Unregistered frozen file; checksum computed during preservation",
                          "content": content})
        if not notes:
            absent.append(rid)
            continue
        config = sources.json(run / "config.json")
        status = sources.json(run / "private/status.json")
        identity = sources.json(run / "private/run-identity.json")
        context_paths = [run / "config.json", freeze_path, run / "private/status.json", run / "private/run-identity.json"]
        context_records = {p.relative_to(source).as_posix(): sources.records[p.relative_to(source).as_posix()]
                           for p in context_paths if logical_exists(p, source)}
        metadata = {"schema": 1, "run_id": rid, "export_snapshot_date": date,
                    "interpretation": LABEL, "configuration_identity": selected(config, CONFIG_KEYS),
                    "freeze_identity": selected(freeze, FREEZE_KEYS), "recorded_status": selected(status, STATUS_KEYS),
                    "runtime_source_identity": selected(identity, IDENTITY_KEYS), "source_records": context_records,
                    "files": [{k: v for k, v in n.items() if k != "content"} for n in notes]}
        if storage_rows.get(rid):
            metadata["storage_identity"] = selected(storage_rows[rid], ("record_id", "catalog_id", "run_id", "kind", "study_id"))
        metadata["snapshot_sha256"] = sha(encoded(metadata))
        plans.append((metadata, notes))
    sources.verify()
    return sources, plans, absent, len(freezes)


def run_readme(metadata, folder, output):
    links = "\n".join(f"- [{f['name']}]({f['name']}) — {f['bytes']:,} bytes; SHA-256 `{f['sha256']}`; "
                      + ("original registered hash verified." if f["registered_freeze_sha256"] else "unregistered frozen file, preservation checksum.")
                      for f in metadata["files"])
    index = Path(os.path.relpath(output / "results/learning-notes.json", folder)).as_posix()
    return f"""# Frozen learning notes: {metadata['run_id']}

**Learner-authored historical outputs, unvalidated; some files may retain startup
templates. Never current rules or independent-discovery input.**

These are the finalized files present beside an actual `freeze.json`, preserved
as exact bytes on {metadata['export_snapshot_date']}. Their wording, reported findings,
paths and self-assessments remain historical source material. A verified checksum
proves byte identity, not scientific validity or that a template was filled in.

{links}

[Run/config/freeze identity and original-source checksums](metadata.json)
· [Collection index and later snapshots]({index}).

Raw conversations, events, development databases, mutable capsule notes and
runtime installations are excluded. No learning, game or policy was executed.
""".encode()


def export(source, output, date, run_ids=None):
    source, output = source_root(source), output.resolve()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise ValueError("Snapshot date must be YYYY-MM-DD")
    previous_index = output / "results/learning-notes.json"
    previous = json.loads(previous_index.read_bytes()) if previous_index.is_file() else {}
    selection = run_ids
    if selection is None and (source / ".runs/index.json").is_file() and previous:
        selection = [r["run_id"] for r in previous["runs"]]
    sources, plans, absent, examined = collect(source, date, selection)
    writer, files, runs = Writer(output), [], []
    previous_index = output / "results/learning-notes.json"
    writer.validate(previous_index)
    writer.validate(output / "results/learning-notes/README.md")
    if previous_index.exists():
        old_run_ids = {r["run_id"] for r in previous["runs"]}
        unavailable = set()
        if (source / ".runs/index.json").is_file():
            for row in json.loads((source / ".runs/index.json").read_bytes())["records"]:
                if not row.get("available"):
                    unavailable.update(x for x in (row.get("catalog_id"), row.get("run_id"), row.get("record_id")) if x)
        if not old_run_ids.issubset({metadata["run_id"] for metadata, _ in plans} | unavailable):
            raise ValueError("Selected source omits previously indexed runs; refusing to drop their collection entries")
    for metadata, notes in plans:
        home = output / "results/learning-notes" / metadata["run_id"]
        writer.validate(home / "metadata.json")
        writer.validate(home / "README.md")
        for note in notes:
            writer.validate(home / note["name"])
    for metadata, notes in plans:
        home = output / "results/learning-notes" / metadata["run_id"]
        content = encoded(metadata)
        folder = home
        if (home / "metadata.json").is_file() and (home / "metadata.json").read_bytes() != content:
            folder = home / "snapshots" / metadata["snapshot_sha256"][:16]
        writer.put(folder / "metadata.json", content)
        writer.put(folder / "README.md", run_readme(metadata, folder, output))
        for note in notes:
            path = folder / note["name"]
            writer.put(path, note["content"])
            files.append({**{k: v for k, v in note.items() if k != "content"},
                          "path": path.relative_to(output).as_posix(),
                          "run_metadata_path": (folder / "metadata.json").relative_to(output).as_posix(),
                          "run_freeze_record_sha256": sources.records[note["source_path"].rsplit("/", 1)[0] + "/freeze.json"]["sha256"]})
        runs.append({"run_id": metadata["run_id"], "readme_path": (folder / "README.md").relative_to(output).as_posix(),
                     "metadata_path": (folder / "metadata.json").relative_to(output).as_posix(),
                     "metadata_sha256": sha(content), "snapshot_sha256": metadata["snapshot_sha256"],
                     "note_count": len(notes), "note_bytes": sum(n["bytes"] for n in notes),
                     "source_records": metadata["source_records"],
                     "retained_snapshot_paths": [p.relative_to(output).as_posix() for p in
                         [home / "metadata.json", *sorted((home / "snapshots").glob("*/metadata.json"))] if p.is_file()]})
    seen = {r["run_id"] for r in runs}
    for old in previous.get("runs", []):
        if old["run_id"] not in seen:
            runs.append({**old, "source_available_at_export": False})
            files.extend(f for f in previous.get("files", []) if f["run_id"] == old["run_id"])
    index = {"schema": 1, "export_snapshot_date": date, "interpretation": LABEL,
             "scope": "Explicit cohort of allowlisted finalized files beside actual freeze.json records. Catalog discovery does not authorize publishing additional private notes. This is not a complete development history.",
             "allowed_names": list(ALLOWED),
             "preservation": "Exact original note bytes, including historical paths, are never rewritten. Changed records create a new immutable snapshot. Generated collection index/overview may be refreshed; existing run artifacts and all other documents are untouched.",
             "credential_pattern_issue_count": 0,
             "counts": {"frozen_runs_examined": examined, "runs_with_notes": len(runs), "files": len(files),
                        "note_bytes": sum(f["bytes"] for f in files),
                        "registered_hash_verified_files": sum(f["registered_freeze_sha256"] is not None for f in files),
                        "unregistered_frozen_files": sum(f["registered_freeze_sha256"] is None for f in files),
                        "by_name": dict(Counter(f["name"] for f in files))},
             "frozen_runs_without_allowed_notes": absent, "runs": runs, "files": files}
    writer.put(output / "results/learning-notes.json", encoded(index), generated_index=True)
    rows = "\n".join(f"| [{r['run_id']}]({r['readme_path'].removeprefix('results/learning-notes/')}) | {r['note_count']} | {r['note_bytes']:,} |" for r in runs)
    readme = f"""# Frozen learning notes

**Historical learner-authored outputs, unvalidated and possibly retained templates.
Never current rules or independent-discovery input.**

Preservation snapshot: **{date}**. This collection adds {len(files)} small finalized
files from {len(runs)} central runs ({index['counts']['note_bytes']:,} original bytes).
The exporter examined {examined} actual freezes; {len(absent)} contain none of the
five allowed note files. It does not copy mutable capsule notes or raw histories.

The allowed files are `MODEL.md`, `FRONTIERS.md`, `MEMORY.md`, `LEARNING_REPORT.md`
and `STOP.json`. All available allowed files beside `freeze.json` are copied as
exact bytes. {index['counts']['registered_hash_verified_files']} files match their original
`research_artifacts` freeze hashes; {index['counts']['unregistered_frozen_files']} unregistered
frozen files have preservation checksums and source run/config/freeze identities.
Original wording and any historical paths remain unchanged. A hash match verifies
identity; it does not validate findings, stop claims, template completion or model quality.

[Flat file index, hashes, sizes and source identities](../learning-notes.json)
· [Essential run artifacts](../runs/README.md).

The files document how the learner described its model, memory, stopping decision
or learning outcome at freeze. They complement final policies/results but do not
replace the local raw development history. Events, conversations, databases,
environments and runtime installations remain excluded. No experiment is run.

[Standard-library exporter](../../tools/export_learning_notes.py) preserves existing
snapshots and creates a separate snapshot for changed source evidence. It only
writes this collection and its index; existing run artifacts and authored result
pages remain unchanged. Credential-pattern scanning found no matches in this export.

| Run | Frozen notes | Original bytes |
| --- | ---: | ---: |
{rows}
""".encode()
    writer.put(output / "results/learning-notes/README.md", readme, generated_index=True)
    sources.verify()
    portable = [p for p in (output / "results/learning-notes").rglob("*") if p.is_file()] + [output / "results/learning-notes.json"]
    return {**index["counts"], "source_records_verified": len(sources.records),
            "portable_files": len(portable), "portable_bytes": sum(p.stat().st_size for p in portable),
            "files_written": writer.written, "identical_files_preserved": writer.preserved,
            "credential_pattern_issue_count": 0, "source_stability": "All read source bytes unchanged before and after export"}


def self_test():
    with tempfile.TemporaryDirectory(prefix="foundry-frozen-notes-") as tmp:
        root = Path(tmp).resolve()
        source, output = root / "source", root / "output"
        run = source / ".local/jaxatari/runs/fixture"
        frozen = run / "private/frozen"
        frozen.mkdir(parents=True)
        model = b"# historical note\r\nOriginal path: " + b"/" + b"Users/example/old/model.py\r\n"
        memory = b"# unfinished template\n"
        frozen.joinpath("MODEL.md").write_bytes(model)
        frozen.joinpath("MEMORY.md").write_bytes(memory)
        frozen.joinpath("freeze.json").write_bytes(encoded({"research_artifacts": {"MODEL.md": sha(model)}}))
        run.joinpath("config.json").write_bytes(encoded({"run_id": "fixture", "game": "fixture"}))
        run.joinpath("private/learner-final.txt").write_bytes(b"not allowed\n")
        report = export(source, output, "2000-01-01")
        assert report["files"] == 2 and report["registered_hash_verified_files"] == 1
        home = output / "results/learning-notes/fixture"
        original = home.joinpath("metadata.json").read_bytes()
        assert home.joinpath("MODEL.md").read_bytes() == model
        assert not home.joinpath("learner-final.txt").exists()
        assert export(source, output, "2000-01-01")["files_written"] == 0
        before = {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}
        empty = root / "empty-source"
        (empty / ".local/jaxatari/runs").mkdir(parents=True)
        for missing in [root / "missing-source", empty]:
            try:
                export(missing, output, "2000-01-01")
            except ValueError:
                pass
            else:
                raise AssertionError("Missing runstore or empty freezes were not rejected")
            assert before == {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}
        other = empty / ".local/jaxatari/runs/other/private/frozen"
        other.mkdir(parents=True)
        other.joinpath("freeze.json").write_bytes(encoded({}))
        other.joinpath("MEMORY.md").write_bytes(memory)
        try:
            export(empty, output, "2000-01-01")
        except ValueError as error:
            assert "previously indexed" in str(error)
        else:
            raise AssertionError("Previously indexed run was silently omitted")
        assert before == {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}
        outside, linked_output = root / "outside", root / "linked-output"
        outside.mkdir()
        linked_output.mkdir()
        (linked_output / "results").symlink_to(outside, target_is_directory=True)
        try:
            export(source, linked_output, "2000-01-01")
        except ValueError as error:
            assert "symlink" in str(error)
        else:
            raise AssertionError("Symlink output escape was not rejected")
        assert not list(outside.iterdir())
        frozen.joinpath("MEMORY.md").write_bytes(memory + b"later\n")
        export(source, output, "2000-01-01")
        assert home.joinpath("metadata.json").read_bytes() == original
        assert home.joinpath("MEMORY.md").read_bytes() == memory
        assert len(list(home.joinpath("snapshots").glob("*/metadata.json"))) == 1
        frozen.joinpath("MODEL.md").write_bytes(b"unexpected change\n")
        try:
            export(source, output, "2000-01-01")
        except ValueError as error:
            assert "hash mismatch" in str(error)
        else:
            raise AssertionError("Registered hash mismatch was not rejected")
        migrated, portable = root / "migrated", root / "portable"
        archived = migrated / ".runs/kingkong/catalog-run"
        archived.joinpath("private/frozen").mkdir(parents=True)
        archived.joinpath("config.json.gz").write_bytes(gzip.compress(encoded({"run_id": "authentic-run"})))
        archived.joinpath("private/frozen/freeze.json.gz").write_bytes(gzip.compress(encoded({
            "research_artifacts": {"MODEL.md": sha(model)}})))
        archived.joinpath("private/frozen/MODEL.md").write_bytes(model)
        index_path = migrated / ".runs/index.json"
        row = {"record_id": "r1", "catalog_id": "catalog-run", "run_id": "authentic-run", "kind": "research_run",
               "available": True, "current_path": str(archived)}
        index_path.write_bytes(encoded({"schema": "foundry-run-index-v1", "records": [row]}))
        try:
            export(migrated, portable, "2000-01-02")
        except ValueError as error:
            assert "explicit" in str(error)
        else:
            raise AssertionError("A catalog silently authorized publishing private learning notes")
        export(migrated, portable, "2000-01-02", ["catalog-run"])
        kept = portable / "results/learning-notes/catalog-run/MODEL.md"
        assert kept.read_bytes() == model
        index_path.write_bytes(encoded({"schema": "foundry-run-index-v1", "records": [{**row,
            "available": False, "current_path": None, "kind": "deleted"}]}))
        export(migrated, portable, "2000-01-02")
        retained = json.loads(portable.joinpath("results/learning-notes.json").read_bytes())
        assert retained["runs"][0]["source_available_at_export"] is False
        assert retained["files"][0]["sha256"] == sha(model) and kept.read_bytes() == model
    return "Integrity checks passed: exact bytes, allowlist, registered hashes, idempotence, immutable snapshots, missing/empty/partial-source refusal and symlink output boundaries."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-repo", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--snapshot-date", default="2026-10-13")
    parser.add_argument("--run-id", action="append", help="Catalog/authentic run ID (primary) or exact retained record_id; repeat for a cohort")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        print(self_test())
    elif args.source_repo is None:
        parser.error("--source-repo is required for export")
    else:
        print(json.dumps(export(args.source_repo, args.output, args.snapshot_date, args.run_id), indent=2))


if __name__ == "__main__":
    main()
