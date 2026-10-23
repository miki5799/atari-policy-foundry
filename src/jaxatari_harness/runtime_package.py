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
SCHEMA = 'jaxatari-runtime-package-v1'
SELECTION = 'configs/runtime-package.json'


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


def selected_profiles(directory):
    """Read selection only; execution separately verifies the routing-bound manifest."""
    manifest = Path(directory) / MANIFEST
    if not manifest.is_file():
        return None
    value = json.loads(manifest.read_bytes())
    if value.get('schema') != SCHEMA or not isinstance(value.get('profiles'), list):
        raise ValueError('Invalid runtime package selection')
    return frozenset(value['profiles'])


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
        raise ValueError('Runtime package manifest hash differs from routing')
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


def build(repository, commit, profiles, output):
    """Export explicit sources/tools and selected profile resource trees from commit."""
    repository, output = Path(repository), Path(output).absolute()
    exact = _git(repository, 'rev-parse', '--verify', commit + '^{commit}').decode().strip()
    specification = json.loads(_git(repository, 'show', exact + ':' + SELECTION))
    if specification.get('schema') != 'jaxatari-runtime-selection-v1':
        raise ValueError('Commit does not declare a supported runtime selection')
    tree = {}
    for row in _git(repository, 'ls-tree', '-rz', exact).split(b'\0'):
        if not row:
            continue
        metadata, name = row.split(b'\t', 1)
        mode, kind, oid = metadata.decode().split()
        tree[name.decode()] = (mode, kind, oid)
    catalog_path = _relative(specification['profile_catalog'])
    catalog = json.loads(_git(repository, 'show', exact + ':' + catalog_path))['profiles']
    selected = set(profiles)
    if not selected:
        raise ValueError('Select at least one explicit profile')
    profile_data = {}
    pending = list(selected)
    while pending:
        name = pending.pop()
        if not isinstance(name, str) or name not in catalog:
            raise ValueError('Unknown package profile: ' + str(name))
        if name in profile_data:
            continue
        relative = 'configs/scaffolds/' + _relative(catalog[name]['file'])
        value = json.loads(_git(repository, 'show', exact + ':' + relative))
        profile_data[name] = (relative, value)
        if value.get('parent_profile'):
            pending.append(value['parent_profile'])
    paths = {SELECTION, catalog_path, *map(_relative, specification['tools'])}
    prefix = _relative(specification['source_tree']) + '/'
    paths.update(name for name in tree if name.startswith(prefix)
                 and PurePosixPath(name).suffix in specification['source_suffixes'])
    for relative, profile in profile_data.values():
        paths.add(relative)
        asset_id = _relative(profile['capsule']['assets'])
        if '/' in asset_id:
            raise ValueError('Profile asset ID must be one segment')
        asset_root = 'configs/scaffolds/assets/' + asset_id + '/'
        paths.update(name for name in tree if name.startswith(asset_root))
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
        manifest = {'schema': SCHEMA, 'source_commit': exact,
                    'requested_profiles': sorted(selected), 'profiles': sorted(profile_data),
                    'selection': SELECTION, 'files': records,
                    'external_dependencies': specification['external_dependencies']}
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
                'manifest_bytes': len(manifest_data), 'profiles': manifest['profiles']}
    finally:
        if staging.exists():
            for item in [staging, *staging.rglob('*')]:
                if item.is_dir():
                    item.chmod(0o755)
            shutil.rmtree(staging)
