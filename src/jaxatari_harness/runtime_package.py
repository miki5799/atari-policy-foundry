"""Read-only runtime snapshots exported from Git objects."""
from __future__ import annotations

import fcntl
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tarfile
import tempfile

MANIFEST = '.jaxatari-package.json'
SCHEMA = 'jaxatari-runtime-package-v2'
ROOTS = ('src/jaxatari_harness/', 'configs/games/', 'configs/methods/',
         'configs/learners/', 'configs/scaffolds/templates/')


def _git(repository, *arguments):
    return subprocess.check_output(['git', '-C', str(repository), *arguments], stderr=subprocess.PIPE)


def _relative(value):
    if (not isinstance(value, str) or not value or '\\' in value
            or PurePosixPath(value).is_absolute()
            or any(part in ('', '.', '..') for part in value.split('/'))):
        raise ValueError('Package path must be a canonical relative path')
    return value


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def build(repository, commit, output):
    """Export the executable core and shared resources directly from Git objects."""
    repository, output = Path(repository), Path(output).absolute()
    exact = _git(repository, 'rev-parse', '--verify', commit + '^{commit}').decode().strip()
    tree = {}
    for row in _git(repository, 'ls-tree', '-rz', exact).split(b'\0'):
        if row:
            metadata, name = row.split(b'\t', 1)
            mode, kind, oid = metadata.decode().split()
            tree[name.decode()] = (mode, kind, oid)
    paths = {name for name in tree if name.startswith(ROOTS) and '__pycache__' not in name}
    paths.update(('tools/run.py', 'tools/evaluate.py', 'pyproject.toml', 'uv.lock'))
    if 'tools/siwc.py' in tree:
        paths.add('tools/siwc.py')
    if not {'configs/methods/catalog.json', 'src/jaxatari_harness/tool_offers.py'} & paths:
        raise ValueError('Source does not implement the consolidated runtime contract')
    for name in paths:
        _relative(name)
        if name not in tree or tree[name][1] != 'blob' or tree[name][0] not in ('100644', '100755'):
            raise ValueError('Package requires an ordinary committed file: ' + name)
    if output.exists() or output.is_symlink():
        raise ValueError('Package destination already exists; immutable packages are never overwritten')
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.runtime-package-', dir=output.parent))
    try:
        archive = _git(repository, 'archive', '--format=tar', exact, '--', *sorted(paths))
        records = {}
        with tarfile.open(fileobj=io.BytesIO(archive), mode='r:') as contents:
            for entry in contents:
                if entry.isdir():
                    continue
                name = _relative(entry.name)
                if name not in paths or not entry.isfile():
                    raise ValueError('Unexpected Git archive entry')
                data = contents.extractfile(entry).read()
                blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
                if blob != tree[name][2]:
                    raise ValueError('Git archive changed committed bytes: ' + name)
                destination = staging / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
                mode = 0o555 if tree[name][0] == '100755' else 0o444
                destination.chmod(mode)
                records[name] = {'bytes': len(data), 'sha256': _sha(data), 'mode': mode}
        if set(records) != paths:
            raise ValueError('Git export omitted selected files')
        # Keep v2 file records so cold-cache exports of older commits remain compatible
        # with their own runtime checks, without re-scanning snapshots on every run.
        manifest = {'schema': SCHEMA, 'source_commit': exact, 'files': records}
        (staging / MANIFEST).write_bytes((json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode())
        (staging / MANIFEST).chmod(0o444)
        for directory in sorted((x for x in staging.rglob('*') if x.is_dir()), reverse=True):
            directory.chmod(0o555)
        # Read-only only after the rename: macOS on GitHub's runners refuses to rename a
        # directory without write permission on it.
        staging.rename(output)
        output.chmod(0o555)
        return {'package_path': str(output), 'commit': exact, 'files': len(records)}
    finally:
        if staging.exists():
            for item in [staging, *staging.rglob('*')]:
                if item.is_dir():
                    item.chmod(0o755)
            shutil.rmtree(staging)


def available(directory, *, commit=None):
    """Cheap start-time check that a runtime snapshot is present and matches its commit."""
    directory = Path(directory)
    manifest = directory / MANIFEST
    if not manifest.is_file():
        raise ValueError('Runtime package manifest is missing')
    value = json.loads(manifest.read_bytes())
    if (value.get('schema') != SCHEMA
            or not re.fullmatch('[0-9a-f]{40}', value.get('source_commit', ''))
            or (commit is not None and value['source_commit'] != commit)):
        raise ValueError('Runtime source identity differs')
    for name in ('tools/run.py', 'tools/evaluate.py', 'src/jaxatari_harness/configuration.py'):
        if not (directory / name).is_file():
            raise ValueError('Runtime source is incomplete: ' + name)
    if not any((directory / name).is_file() for name in (
            'configs/methods/catalog.json', 'src/jaxatari_harness/tool_offers.py')):
        raise ValueError('Runtime source is missing its learning contract')
    return value


def select(root, commit=None, *, repository=None):
    """Resolve committed local main, or an explicit Git revision, into a cached snapshot."""
    root = Path(root).resolve()
    ref = 'refs/heads/main' if commit is None else commit
    source_repo = root if commit is None or repository is None else Path(repository).resolve()
    exact = _git(source_repo, 'rev-parse', '--verify', ref + '^{commit}').decode().strip()
    cache = root / '.local/jaxatari/runtimes'
    cache.mkdir(parents=True, exist_ok=True)
    with (cache / '.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        source = cache / exact
        if not source.exists():
            build(root, exact, source)
        value = available(source, commit=exact)
    return source, value
