"""Bounded, byte-exact products from Git objects; no checkout or run allocation."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile

MANIFEST = '.jaxatari-package.json'
SCHEMA = 'jaxatari-runtime-package-v2'


def _git(repository, *arguments):
    return subprocess.check_output(['git', '-C', str(repository), *arguments], stderr=subprocess.PIPE)


def _relative(value):
    if (not isinstance(value, str) or not value or '\\' in value
            or PurePosixPath(value).is_absolute()
            or any(part in ('', '.', '..') for part in value.split('/'))):
        raise ValueError('Package path must be a canonical relative path')
    return value


def _json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(directory, *, commit=None, manifest_sha256=None):
    """Reject changed, missing, extra, writable or linked package contents."""
    directory = Path(directory)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError('Runtime package must be an ordinary directory')
    path = directory / MANIFEST
    if path.is_symlink() or not path.is_file():
        raise ValueError('Runtime package manifest is missing')
    data = path.read_bytes()
    if manifest_sha256 is not None and _sha(data) != manifest_sha256:
        raise ValueError('Runtime package manifest hash differs from selected source')
    value = json.loads(data)
    if (value.get('schema') != SCHEMA
            or not re.fullmatch('[0-9a-f]{40}', value.get('source_commit', ''))
            or not isinstance(value.get('files'), dict)):
        raise ValueError('Invalid runtime package manifest')
    if commit is not None and value['source_commit'] != commit:
        raise ValueError('Runtime package has the wrong source commit')
    expected_files = {_relative(name) for name in value['files']} | {MANIFEST}
    expected_directories = {'.'}
    for name in expected_files:
        expected_directories.update(str(p) for p in PurePosixPath(name).parents)
    found = set()
    for item in [directory, *directory.rglob('*')]:
        info = item.lstat()
        relative = str(item.relative_to(directory))
        if stat.S_ISLNK(info.st_mode):
            raise ValueError('Unexpected or linked runtime package path: ' + relative)
        if info.st_mode & 0o222:
            raise ValueError('Runtime package contains a writable path: ' + relative)
        if stat.S_ISDIR(info.st_mode):
            if relative not in expected_directories:
                raise ValueError('Unexpected runtime package directory: ' + relative)
            continue
        if not stat.S_ISREG(info.st_mode) or relative not in expected_files:
            raise ValueError('Unexpected or linked runtime package path: ' + relative)
        found.add(relative)
        if relative == MANIFEST:
            continue
        record = value['files'][relative]
        if (stat.S_IMODE(info.st_mode) != record['mode']
                or info.st_size != record['bytes'] or _sha(item.read_bytes()) != record['sha256']):
            raise ValueError('Runtime package content changed: ' + relative)
    if found != expected_files:
        raise ValueError('Runtime package files are missing')
    return value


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
    roots = ('src/jaxatari_harness/', 'configs/games/', 'configs/methods/',
             'configs/learners/', 'configs/scaffolds/templates/')
    paths = {name for name in tree if name.startswith(roots) and '__pycache__' not in name}
    paths.update(('tools/run.py', 'tools/evaluate.py', 'pyproject.toml', 'uv.lock'))
    has_siwc = 'tools/siwc.py' in tree
    if has_siwc:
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
        dependencies = ['Python environment synced from the included uv.lock', 'JAXAtari sprite assets', 'selected learner executable']
        if has_siwc:
            dependencies.append('custom backend: isolated SIWC setup environment pinned in siwc-requirements.txt')
        manifest = {'schema': SCHEMA, 'source_commit': exact,
                    'files': records, 'external_dependencies': dependencies}
        manifest_data = _json_bytes(manifest)
        (staging / MANIFEST).write_bytes(manifest_data)
        (staging / MANIFEST).chmod(0o444)
        for directory in sorted((x for x in staging.rglob('*') if x.is_dir()), reverse=True):
            directory.chmod(0o555)
        staging.chmod(0o555)
        verify(staging, commit=exact, manifest_sha256=_sha(manifest_data))
        staging.rename(output)
        return {'package_path': str(output), 'commit': exact,
                'package_manifest_sha256': _sha(manifest_data), 'files': len(records),
                'logical_bytes': sum(row['bytes'] for row in records.values()),
                'manifest_bytes': len(manifest_data)}
    finally:
        if staging.exists():
            for item in [staging, *staging.rglob('*')]:
                if item.is_dir():
                    item.chmod(0o755)
            shutil.rmtree(staging)


def available(directory, *, commit=None):
    """Cheap start-time check. Full byte verification happens at publication."""
    directory = Path(directory)
    value = json.loads((directory / MANIFEST).read_bytes())
    if value.get('schema') != SCHEMA or (commit is not None and value['source_commit'] != commit):
        raise ValueError('Runtime source identity differs')
    for name in ('tools/run.py', 'tools/evaluate.py', 'src/jaxatari_harness/configuration.py'):
        if not (directory / name).is_file():
            raise ValueError('Runtime source is incomplete: ' + name)
    if not any((directory / name).is_file() for name in (
            'configs/methods/catalog.json', 'src/jaxatari_harness/tool_offers.py')):
        raise ValueError('Runtime source is missing its learning contract')
    return value


def select(root, tag=None):
    """Resolve local main automatically, or a fixed explicitly published tag."""
    import fcntl
    root = Path(root).resolve()
    home = root / '.local/jaxatari'
    if tag is not None:
        if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}', tag):
            raise ValueError('Invalid runtime tag')
        record = json.loads((home / 'packages' / (tag + '.json')).read_text())
        source = root / record['path']
        if not source.resolve().is_relative_to(home.resolve()):
            raise ValueError('Runtime package is outside this installation')
        value = available(source, commit=record['commit'])
        if _sha((source / MANIFEST).read_bytes()) != record['manifest_sha256']:
            raise ValueError('Tagged runtime identity changed')
        return source.resolve(), value
    commit = _git(root, 'rev-parse', '--verify', 'refs/heads/main^{commit}').decode().strip()
    cache = home / 'runtimes'
    cache.mkdir(parents=True, exist_ok=True)
    with (cache / '.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        source = cache / commit
        if not source.exists():
            build(root, commit, source)
        value = available(source, commit=commit)
    return source, value


def publish(root, commit, tag):
    """Explicit alternatives only. A tag can never silently move."""
    import fcntl
    from .storage import atomic_json
    root = Path(root).resolve()
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}', tag):
        raise ValueError('Invalid runtime tag')
    home = root / '.local/jaxatari/packages'
    home.mkdir(parents=True, exist_ok=True)
    with (home / '.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        record = home / (tag + '.json')
        if record.exists():
            raise ValueError('Runtime tag already exists')
        source = home / tag
        result = build(root, commit, source)
        atomic_json(record, {'path': str(source.relative_to(root)), 'commit': result['commit'],
                            'manifest_sha256': result['package_manifest_sha256']})
    return result
