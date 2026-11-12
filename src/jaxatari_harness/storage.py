"""Shared, worktree-independent run storage. No simulator or learner imports.

Archived metadata retains its original bytes. Relocation is a separate, segment
based map; hashes refer to logical bytes (after gzip decompression).
"""
from __future__ import annotations

import contextlib
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import stat
import tempfile


class StorageError(RuntimeError):
    pass


def _absolute(path):
    return Path(os.path.abspath(os.fspath(path)))


def install_root(repository=None):
    explicit = os.environ.get('JAXATARI_INSTALLATION_ROOT')
    if explicit is not None:
        root = Path(explicit)
        if not root.is_absolute():
            raise StorageError('JAXATARI_INSTALLATION_ROOT must be absolute')
        root = root.resolve(strict=True)
        # Bind to an existing authority; never create a registry or infer an
        # empty installation from a package's location.
        if not all((root / name).is_file() for name in (
                '.local/jaxatari/run-registry.json',)):
            raise StorageError('Explicit installation lacks its existing registry')
        if repository is not None:
            anchor = Path(repository).resolve(strict=True)
            if anchor.is_file():
                anchor = anchor.parent
            if anchor != root and (anchor / '.local/jaxatari/run-registry.json').is_file():
                raise StorageError('Explicit repository conflicts with JAXATARI_INSTALLATION_ROOT')
            if not anchor.is_relative_to(root):
                try:
                    common = subprocess.check_output(['git', '-C', str(anchor), 'rev-parse',
                        '--path-format=absolute', '--git-common-dir'], text=True, stderr=subprocess.PIPE).strip()
                except subprocess.CalledProcessError as exc:
                    raise StorageError('Explicit repository conflicts with JAXATARI_INSTALLATION_ROOT') from exc
                if Path(common).resolve() != root / '.git':
                    raise StorageError('Explicit repository conflicts with JAXATARI_INSTALLATION_ROOT')
        return root
    repository = _absolute(repository or Path.cwd())
    if repository.is_file():
        repository = repository.parent
    if (repository / '.jaxatari-package.json').is_file():
        raise StorageError('Runtime packages require an explicit JAXATARI_INSTALLATION_ROOT context')
    def git(*args):
        try:
            return subprocess.check_output(["git", "-C", str(repository), *args], text=True, stderr=subprocess.PIPE).strip()
        except subprocess.CalledProcessError as exc:
            raise StorageError(f"Cannot identify Git installation at {repository}: {exc.stderr.strip()}") from exc
    if git("rev-parse", "--is-bare-repository") == "true":
        raise StorageError("Bare repositories need an explicit checkout; no run-storage installation root is inferred.")
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
    if common.name != ".git":
        raise StorageError(f"Nonstandard Git common directory {common}; configure a conventional installation checkout explicitly.")
    return common.parent


def _segment(value, label):
    if not isinstance(value, str) or not value or value in (".", "..") or "/" in value or "\\" in value or "\x00" in value:
        raise StorageError(f"{label} must be one nonempty path segment")
    if value.startswith(".") or value.startswith("_"):
        raise StorageError(f"{label} uses a reserved storage namespace: {value}")
    return value


def run_path(game, run_id, repository=None):
    return install_root(repository) / ".runs" / _segment(game, "game") / _segment(run_id, "run_id")


def _load(path, default=None):
    try:
        with Path(path).open(encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        return default


def atomic_json(path, value):
    """Durable atomic publication; callers hold their appropriate shared lock."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            # Full ownership manifests have tens of thousands of entries.
            # Serialize once instead of issuing millions of tiny writes;
            # the exact JSON bytes and atomic/fsync contract stay identical.
            handle.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        _fsync_directory(path.parent)
    finally:
        if os.path.lexists(temporary):
            os.unlink(temporary)


def _fsync_directory(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _within(path, prefix):
    return path == prefix or prefix in path.parents


def _prefix(item):
    if isinstance(item, str):
        return _absolute(item)
    for key in ("original_prefix", "path", "original_path"):
        if item.get(key):
            return _absolute(item[key])
    raise StorageError(f"Invalid relocation exclusion: {item!r}")


def _logical_hash(path):
    digest = hashlib.sha256()
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def resolve_path(path, repository=None, expected_sha256=None, *, allow_remote=False):
    original = _absolute(path)
    current = original
    root = install_root(repository)
    control = _load(root / ".runs/_control/relocations.json", {})
    for kind in ("tombstones", "absent"):
        matches = [item for item in control.get(kind, []) if _within(original, _prefix(item))]
        if matches:
            raise StorageError(f"Historical path is {kind}: {original}")
    seen = set()
    while True:
        if current in seen:
            raise StorageError(f"Relocation cycle while resolving {original}")
        seen.add(current)
        matches = [r for r in control.get("rules", []) if _within(current, _absolute(r["original_prefix"]))]
        if not matches:
            break
        longest = max(len(_absolute(r["original_prefix"]).parts) for r in matches)
        matches = [r for r in matches if len(_absolute(r["original_prefix"]).parts) == longest]
        destinations = {_absolute(r["target_prefix"]) for r in matches}
        if len(destinations) != 1:
            raise StorageError(f"Ambiguous relocation for {current}")
        rule = matches[0]
        target = _absolute(rule["target_prefix"]) / current.relative_to(_absolute(rule["original_prefix"]))
        if target == current:
            break
        current = target
    if not current.exists() and not current.is_symlink():
        compressed = Path(str(current) + ".gz")
        if compressed.is_file():
            current = compressed
        elif allow_remote and Path(str(compressed) + ".manifest.json").is_file():
            marker = _load(Path(str(compressed) + ".manifest.json"), {})
            if marker.get("remote", {}).get("verified") is not True:
                raise FileNotFoundError(str(current))
            current = compressed
        else:
            raise FileNotFoundError(str(current))
    if expected_sha256 is not None:
        if not current.is_file() or _logical_hash(current) != expected_sha256:
            raise StorageError(f"Logical SHA-256 mismatch for {original}")
    return current


@contextlib.contextmanager
def open_logical(path, mode="rt", repository=None, expected_sha256=None, encoding="utf-8"):
    if mode not in ("r", "rt", "rb"):
        raise StorageError("open_logical is read-only")
    resolved = resolve_path(path, repository, allow_remote=True)
    kwargs = {} if "b" in mode else {"encoding": encoding}
    with contextlib.ExitStack() as resources:
        if not resolved.is_file():
            from .hf_archive import download_verified
            marker = _load(Path(str(resolved) + '.manifest.json'))
            folder = resources.enter_context(tempfile.TemporaryDirectory(prefix='run-reader-'))
            resolved = download_verified(marker, folder)
        if expected_sha256 is not None and _logical_hash(resolved) != expected_sha256:
            raise StorageError("Logical SHA-256 mismatch for " + str(path))
        opener = gzip.open if str(resolved).endswith('.gz') else open
        stream = resources.enter_context(opener(resolved, mode if mode != 'r' else 'rt', **kwargs))
        yield stream


def read_json(path, repository=None, expected_sha256=None):
    with open_logical(path, repository=repository, expected_sha256=expected_sha256) as handle:
        return json.load(handle)


def _run_id_claims(game, run_id, repository):
    """Read both identity authorities without reconstructing or modifying them."""
    current = run_path(game, run_id, repository)
    root = install_root(repository)
    registry = _load(root / ".local/jaxatari/run-registry.json")
    catalog = _load(root / ".runs/index.json")
    if not isinstance(registry, dict) or not isinstance(registry.get("runs"), dict):
        raise StorageError("Authoritative reservation registry is absent or invalid")
    if not isinstance(catalog, dict) or catalog.get("schema") != "foundry-run-index-v1" or not isinstance(catalog.get("records"), list):
        raise StorageError("Authoritative shared run catalog is absent or invalid")
    reservations = [(key, value) for key, value in registry["runs"].items()
                    if key == run_id or isinstance(value, dict) and
                    (value.get("run_id") == run_id or value.get("search_id") == run_id)]
    records = [row for row in catalog["records"] if isinstance(row, dict) and row.get("run_id") == run_id]
    return current, reservations, records


def require_new_run_id(game, run_id, repository=None):
    """Reject every existing identity; callers hold the common allocation lock."""
    current, reservations, records = _run_id_claims(game, run_id, repository)
    if records:
        raise StorageError(f"Run ID already belongs to the shared catalog: {run_id}")
    if reservations:
        raise StorageError(f"Run ID is already reserved: {run_id}")
    return current


def require_run_identity(game, run_id, repository=None):
    """A direct runtime entry must belong to its already admitted central owner.

    Retained historical duplicates remain catalog records, but are never fresh
    runtime admission. Catalog upsert/reconstruction still use record_id.
    """
    current, reservations, records = _run_id_claims(game, run_id, repository)
    if not records or any(row.get("game") != game or row.get("current_path") != str(current)
                          or row.get("available") is not True for row in records):
        raise StorageError(f"Runtime run ID has no unique admitted central owner: {run_id}")
    if any(key != run_id or not isinstance(entry, dict) or entry.get("game") != game
           or entry.get("path") != str(current) for key, entry in reservations):
        raise StorageError(f"Runtime run ID conflicts with its reservation owner: {run_id}")
    return current


def require_starts_allowed(repository=None):
    root = install_root(repository)
    maintenance = _load(root / ".local/jaxatari/run-storage-maintenance.json", {})
    if maintenance.get("active"):
        raise StorageError("Run storage maintenance is active; new starts are closed.")


@contextlib.contextmanager
def starts_lock(repository=None):
    """Same authoritative reservation lock; do not nest with run-registry.lock."""
    root = install_root(repository)
    registry = root / ".local/jaxatari/run-registry.json"
    if not registry.is_file():
        raise StorageError("Authoritative reservation registry is absent; never initialize an empty registry.")
    lock = registry.with_suffix(".lock")
    with lock.open("a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            require_starts_allowed(root)
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def take_seeds(registry, count):
    """Advance the exclusive seed cursor while the caller holds starts_lock."""
    if type(count) is not int or count < 0:
        raise StorageError('seed claim count must be a nonnegative integer')
    first = registry['next_seed']
    if type(first) is not int or not 100_000_000 <= first <= 2**32 - count:
        raise StorageError('invalid or exhausted exclusive seed namespace')
    registry['next_seed'] = first + count
    return range(first, first + count)


def reserve_learning_starts(run, count, repository=None):
    """Claim a range for one registered learning run before any reset."""
    if not count:
        raise StorageError('fresh start claim must be nonempty')
    root = install_root(repository)
    run = Path(run).resolve()
    registry_path = root / '.local/jaxatari/run-registry.json'
    with starts_lock(root):
        registry = _load(registry_path)
        record = registry['runs'].get(run.name)
        if (not record or record.get('path') != str(run)
                or record.get('kind') == 'evaluation'):
            raise StorageError('fresh starts require a registered learning run')
        seeds = take_seeds(registry, count)
        # Keep the pinned reservation row unchanged.
        blocks = registry.setdefault('learning_seed_ranges', {}).setdefault(run.name, [])
        if blocks and blocks[-1][1] == seeds.start:
            blocks[-1][1] = seeds.stop
        else:
            blocks.append([seeds.start, seeds.stop])
        atomic_json(registry_path, registry)
    return tuple(seeds)


def overview_path(owner_path, kind="run"):
    """Do not overwrite an original run.json/study.json with generated metadata."""
    owner_path = Path(owner_path)
    candidate = owner_path / ("study.json" if kind == "study" else "run.json")
    expected = "foundry-study-overview-v1" if kind == "study" else "foundry-run-overview-v1"
    if candidate.exists():
        try:
            existing = _load(candidate, {})
        except (ValueError, OSError):
            existing = {}
        if not isinstance(existing, dict) or existing.get("schema") != expected:
            return owner_path / ".run-storage" / candidate.name
    return candidate


def write_overview(record, kind="run"):
    path = overview_path(record["current_path"], kind)
    schema = "foundry-study-overview-v1" if kind == "study" else "foundry-run-overview-v1"
    if path.exists():
        existing = _load(path, {})
        if not isinstance(existing, dict) or existing.get("schema") != schema:
            raise StorageError(f"Generated overview would overwrite original data: {path}")
    owner = Path(record["current_path"])
    owner_mode = stat.S_IMODE(owner.stat().st_mode)
    try:
        # Some closed native homes are intentionally 0500. Add only owner
        # write temporarily and always restore the original directory mode.
        os.chmod(owner, owner_mode | stat.S_IWUSR)
        atomic_json(path, {"schema": schema, "record": record})
    finally:
        os.chmod(owner, owner_mode)
    return path


def register_run(record, repository=None):
    """Add a new supported run to the reconstructible catalog, never the registry."""
    root = install_root(repository)
    record = dict(record)
    record["current_path"] = str(_absolute(record.get("current_path") or run_path(record["game"], record["run_id"], root)))
    current = Path(record["current_path"])
    if not _within(current, root / ".runs") or not current.is_dir():
        raise StorageError("Catalog registration requires an existing directory inside the shared .runs root")
    record.setdefault("path", record["current_path"])
    record.setdefault("catalog_section", "records")
    record["available"] = True
    record.setdefault("storage_state", "active_or_prepared")
    record.setdefault("current_writer_state", {"value": "not_checked"})
    record["metadata_path"] = str(overview_path(current))
    lock = root / ".runs/_control/catalog.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        index = _load(root / ".runs/index.json", {"schema": "foundry-run-index-v1", "records": []})
        key = record.get("record_id") or record["run_id"]
        matching = [r for r in index["records"] if (r.get("record_id") or r.get("run_id")) == key]
        if any(r.get("current_path") != record["current_path"] for r in matching):
            raise StorageError(f"Catalog identity already belongs to another location: {key}")
        write_overview(record)
        index["records"] = [r for r in index["records"] if (r.get("record_id") or r.get("run_id")) != key] + [record]
        atomic_json(root / ".runs/index.json", index)
    return record


def rebuild_index(repository=None, output=None):
    """Reconstruct in memory by default; never delete the existing index."""
    root = install_root(repository)
    result = {"schema": "foundry-run-index-v1", "records": [], "technical_packages": [], "studies": []}
    slots = _load(root / ".runs/_control/planned-generation-slots.json")
    if slots is not None:
        if slots.get("schema") != "foundry-planned-generation-slots-v1" or not isinstance(slots.get("slots"), list):
            raise StorageError("Invalid planned generation-slot metadata")
        result["planned_generation_slots"] = slots["slots"]
        result["planned_generation_slots_scope"] = slots.get("scope")
    found = {}
    for directory, dirs, names in os.walk(root / ".runs", followlinks=False):
        dirs[:] = [n for n in dirs if not (Path(directory) / n).is_symlink()]
        for name in names:
            path = Path(directory) / name
            is_control_record = path.parent == root / ".runs/_control/records"
            if name not in ("run.json", "study.json") and not is_control_record:
                continue
            if path.is_symlink():
                continue
            try:
                value = _load(path, {})
            except (ValueError, OSError):
                continue
            if not isinstance(value, dict) or value.get("schema") not in ("foundry-run-overview-v1", "foundry-study-overview-v1"):
                continue
            row = value.get("record", {})
            key = row.get("record_id") or row.get("run_id") or row.get("study_id")
            if not key:
                raise StorageError(f"Overview lacks identity: {path}")
            if key in found and found[key] != row:
                raise StorageError(f"Conflicting overviews for {key}")
            found[key] = row
    for key in sorted(found):
        row = found[key]
        section = row.get("catalog_section", "studies" if row.get("overview_kind") == "study" else "records")
        if section not in ("records", "technical_packages", "studies"):
            raise StorageError(f"Unknown catalog section: {section}")
        result[section].append(row)
    if output is not None:
        if _absolute(output) == root / ".runs/index.json":
            raise StorageError("Reconstruction must use a separate output; existing index remains intact")
        atomic_json(output, result)
    return result
