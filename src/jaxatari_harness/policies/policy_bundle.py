"""Freeze a Python policy directory into self-contained sandbox input.

No policy code executes while collecting files. Local modules are loaded from
the captured source strings, never from the learner's live filesystem.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

MAX_SOURCE_BYTES = 200_000
MAX_FILES = 128

_LOADER = '''
import importlib.abc as _abc
import importlib.util as _util
import sys as _sys

class _PolicyModules(_abc.MetaPathFinder, _abc.Loader):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in _SOURCES:
            return _util.spec_from_loader(fullname, self, is_package=_SOURCES[fullname][1])
        return None
    def create_module(self, spec):
        return None
    def exec_module(self, module):
        source, package = _SOURCES[module.__name__]
        module.__file__ = '<policy-bundle/' + module.__name__.replace('.', '/') + ('/__init__.py>' if package else '.py>')
        exec(compile(source, module.__file__, 'exec'), module.__dict__)

_finder = _PolicyModules()
_sys.meta_path.insert(0, _finder)
_entry = __import__('policy')
_factory = getattr(_entry, 'make_policy', None)
if not callable(_factory):
    _factory = getattr(_entry, 'Policy', None)
if not callable(_factory):
    raise TypeError('policy.py must define make_policy() or Policy()')
Policy = _factory
'''


def _read_source(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("policy source must be a regular file")
        if before.st_size > MAX_SOURCE_BYTES:
            raise ValueError("policy source budget exceeded")
        source = stream.read(MAX_SOURCE_BYTES + 1)
        after = os.fstat(stream.fileno())
    if (before.st_size != len(source) or before.st_size != after.st_size
            or before.st_mtime_ns != after.st_mtime_ns):
        raise ValueError("policy source changed while being captured")
    return source


def capture_policy(path):
    """Accept one .py file or a directory with root policy.py and .py modules.

    Every Python file in a directory is included, including package initializers
    and modules used by dynamic imports. This deliberately avoids incomplete
    static import discovery. Standard-library modules cannot be shadowed.
    """
    path = Path(path)
    if path.is_symlink():
        raise ValueError('policy path must not be a symlink')
    if path.is_file():
        if path.suffix != '.py':
            raise ValueError('policy must be a Python file or directory')
        files = {path.name: _read_source(path).decode('utf-8')}
        source = next(iter(files.values()))
        entrypoint = path.name
    elif path.is_dir():
        files = {}
        for item in sorted(path.rglob('*')):
            if item.is_symlink():
                raise ValueError('policy directories cannot contain symlinks')
            if item.is_file() and item.suffix == '.py':
                name = item.relative_to(path).as_posix()
                files[name] = _read_source(item).decode('utf-8')
                if len(files) > MAX_FILES or sum(len(s.encode()) for s in files.values()) > MAX_SOURCE_BYTES:
                    raise ValueError('policy source budget exceeded')
        if 'policy.py' not in files:
            raise ValueError('policy directory requires root policy.py')
        modules = {}
        for name, content in files.items():
            parts = name.removesuffix('.py').split('/')
            package = parts[-1] == '__init__'
            if package:
                parts.pop()
            if not parts or any(not p.isidentifier() for p in parts):
                raise ValueError('invalid policy module path')
            if parts[0] in sys.stdlib_module_names:
                raise ValueError('policy modules cannot shadow the standard library')
            for depth in range(1, len(parts)):
                if '/'.join(parts[:depth]) + '/__init__.py' not in files:
                    raise ValueError('nested policy modules require __init__.py')
            module = '.'.join(parts)
            if module in modules:
                raise ValueError('ambiguous policy module/package')
            modules[module] = (content, package)
        # repr embeds only captured strings, not executable coordinator paths.
        source = '# Frozen policy source bundle v1\n_SOURCES = ' + repr(modules) + '\n' + _LOADER
        entrypoint = 'policy.py'
    else:
        raise ValueError('policy path does not exist')
    if not source.strip() or len(source.encode()) > MAX_SOURCE_BYTES:
        raise ValueError('packed policy must be nonempty and at most 200 KB')
    manifest = {'format': 'python-source-bundle-v1', 'entrypoint': entrypoint,
                'files': {n: hashlib.sha256(s.encode()).hexdigest() for n, s in files.items()},
                'packed_sha256': hashlib.sha256(source.encode()).hexdigest()}
    return source, files, manifest


def pack_policy(path):
    return capture_policy(path)[0]


def freeze_single_source(source, destination):
    """Freeze trusted selected bytes without rereading a mutable learner file."""
    if not isinstance(source, bytes) or not source.strip() or len(source) > MAX_SOURCE_BYTES:
        raise ValueError('policy source must be nonempty bytes of at most 200 KB')
    destination = Path(destination)
    digest = hashlib.sha256(source).hexdigest()
    manifest = {'format':'single-file', 'entrypoint':'policy.py',
                'files':{'policy.py':digest}, 'packed_sha256':digest}
    destination.mkdir(exist_ok=False)
    (destination/'policy.py').write_bytes(source)
    (destination/'policy-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest


def freeze_policy(capsule, destination, *, policy_contract="python-bundle"):
    """Freeze the selected profile's final entry without executing its code.

    A2 selects only policy.py and copies its exact bytes. The richer contract
    selects exactly one policy.py or policy/ and persists its source closure.
    """
    capsule, destination = Path(capsule), Path(destination)
    if policy_contract not in ("single-file", "python-bundle"):
        raise ValueError('invalid policy contract')
    if policy_contract == "single-file":
        policy = capsule / 'policy.py'
        if policy.is_symlink() or not policy.is_file():
            raise ValueError('leave a non-symlink policy.py')
        source = _read_source(policy)
        source.decode('utf-8')
        return freeze_single_source(source, destination)
    options = [capsule / 'policy.py', capsule / 'policy']
    selected = [p for p in options if p.exists() or p.is_symlink()]
    if len(selected) != 1:
        raise ValueError('leave exactly one final policy.py or policy/ directory')
    source, files, manifest = capture_policy(selected[0])
    return _write_bundle(source, files, manifest, destination)


def freeze_policy_source(source, destination):
    """Freeze the source returned by a tool-free search candidate."""
    packed = source.encode()
    if not packed.strip() or len(packed) > MAX_SOURCE_BYTES:
        raise ValueError('policy source must be nonempty and at most 200 KB')
    digest = hashlib.sha256(packed).hexdigest()
    manifest = {'format': 'python-source-bundle-v1', 'entrypoint': 'policy.py',
                'files': {'policy.py': digest}, 'packed_sha256': digest}
    return _write_bundle(source, {'policy.py': source}, manifest, Path(destination))


def _write_bundle(source, files, manifest, destination):
    destination.mkdir(exist_ok=False)
    (destination / 'policy.py').write_text(source, encoding='utf-8')
    for name, content in files.items():
        target = destination / 'policy-sources' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding='utf-8')
    (destination / 'policy-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def verify_frozen_policy(destination, manifest):
    """Verify both executable bundle and human-readable captured source files."""
    destination = Path(destination)
    try:
        if json.loads((destination / 'policy-manifest.json').read_text()) != manifest:
            return False
        if hashlib.sha256((destination / 'policy.py').read_bytes()).hexdigest() != manifest['packed_sha256']:
            return False
        if manifest['format'] == 'single-file':
            return (manifest['entrypoint'] == 'policy.py'
                    and manifest['files'] == {'policy.py': manifest['packed_sha256']}
                    and not (destination / 'policy.py').is_symlink())
        root = destination / 'policy-sources'
        actual = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in root.rglob('*') if p.is_file()}
        return actual == manifest['files'] and not any(p.is_symlink() for p in root.rglob('*'))
    except (OSError, ValueError, KeyError):
        return False
