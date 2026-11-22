"""Hugging Face file archives through the already authenticated official hf CLI.

No extra SDK environment, daemon or permanent download cache.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from . import storage

CHUNK = 1024 * 1024


def config(repository=None):
    path = storage.install_root(repository) / '.local/jaxatari/hf-archive.json'
    return json.loads(path.read_text()) if path.exists() else {'enabled': False}


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(CHUNK), b''):
            value.update(block)
    return value.hexdigest()


def cli(args, *, scratch=None):
    env = os.environ.copy()
    if scratch:
        env.update(HF_XET_CACHE=str(Path(scratch) / 'xet'), HF_HUB_DISABLE_PROGRESS_BARS='1')
    result = subprocess.run(['hf', *args], capture_output=True, text=True, env=env, timeout=7200)
    if result.returncode:
        # Do not copy arbitrary auth/server diagnostics into manifests.
        raise RuntimeError('Hugging Face command failed: ' + args[0])
    # hf progress can precede the final JSON object.
    for line in reversed(result.stdout.splitlines()):
        try:
            return json.loads(line)
        except ValueError:
            pass
    return result.stdout.strip()


def _bytes(value):
    match = re.fullmatch(r'([0-9.]+)\s*(B|KB|MB|GB|TB|KiB|MiB|GiB|TiB)', value)
    if not match:
        raise ValueError('Unrecognized hf storage size; refusing upload')
    number, unit = match.groups()
    powers = {'B': 1, 'KB': 1000, 'MB': 1000**2, 'GB': 1000**3, 'TB': 1000**4,
              'KiB': 1024, 'MiB': 1024**2, 'GiB': 1024**3, 'TiB': 1024**4}
    # CLI values are rounded. Reserve an additional 1% plus 1 MiB per repo.
    return int(float(number) * powers[unit] * 1.01) + CHUNK


def admission(settings, additional_bytes):
    repos = cli(['repos', 'list', '--limit', '0', '--json'])
    target = next((r for r in repos if r['id'] == settings['repo_id'] and r['type'] == 'dataset'), None)
    if not target or target.get('visibility') != 'private':
        raise ValueError('Archive dataset must exist and be private')
    used = sum(_bytes(r['storage']) for r in repos if r.get('visibility') == 'private')
    if used + additional_bytes >= settings.get('warning_bytes', 80_000_000_000):
        print('Hugging Face private-storage warning threshold reached', file=sys.stderr)
    if used + additional_bytes > settings.get('ceiling_bytes', 90_000_000_000):
        raise ValueError('Private storage ceiling reached; retain local archive')
    return used


def download_verified(manifest, directory):
    """Download exactly the pinned object and check its compressed identity."""
    remote = manifest['remote']
    if remote.get('verified') is not True or not re.fullmatch('[0-9a-f]{40}', remote['revision']):
        raise ValueError('Missing verified pinned archive reference')
    remote_path = Path(remote['path'])
    if remote_path.is_absolute() or '..' in remote_path.parts:
        raise ValueError('Unsafe archive path')
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    cli(['download', remote['repo_id'], remote['path'], '--repo-type', 'dataset',
         '--revision', remote['revision'], '--local-dir', str(directory), '--quiet'], scratch=directory)
    path = directory / remote['path']
    if not path.is_relative_to(directory) or path.is_symlink():
        raise ValueError('Unsafe archive path')
    if path.stat().st_size != manifest['compressed_bytes'] or digest(path) != manifest['compressed_sha256']:
        raise ValueError('Remote compressed archive identity mismatch')
    return path


def upload_verified(archive, manifest, *, game, run_id, source_commit, repository=None):
    """Upload one archive; see `upload_many`."""
    results = upload_many([(archive, manifest)], game=game, run_id=run_id,
                          source_commit=source_commit, repository=repository)
    return results[0] if results else None


def upload_many(items, *, game, run_id, source_commit, repository=None):
    """Upload a run's archives in one commit, persist each pinned locator, then evict
    the local gzip files. `items` are (archive, manifest). The hf CLI checks transferred
    content hashes; readers verify the compressed SHA-256 when they download."""
    settings = config(repository)
    if not settings.get('enabled') or not items:
        return []
    if any(x in ('', '.', '..') or '/' in x or '\\' in x for x in (game, run_id)):
        raise ValueError('Unsafe archive path segment')
    base = '/'.join(('runs', game, run_id))
    staged = []
    for archive, manifest in items:
        archive = Path(archive)
        manifest = dict(manifest)
        manifest.update(compressed_sha256=digest(archive), game=game, run_id=run_id,
                        source_commit=source_commit)
        if any(x in ('', '.', '..') or '/' in x or '\\' in x for x in (manifest['sha256'], archive.name)):
            raise ValueError('Unsafe archive path segment')
        stamp = (archive.stat().st_ino, archive.stat().st_size, archive.stat().st_mtime_ns)
        staged.append((archive, manifest, stamp))
    new = [row for row in staged if not (row[1].get('remote') or {}).get('verified')
           or row[1]['remote'].get('repo_id') != settings['repo_id']]
    if new:
        admission(settings, sum(archive.stat().st_size for archive, _, _ in new))
        with tempfile.TemporaryDirectory(prefix='.hf-upload-', dir=new[0][0].parent) as folder, \
                tempfile.TemporaryDirectory(prefix='hf-transfer-') as transfer:
            folder = Path(folder)
            for archive, manifest, _ in new:
                target = folder / manifest['sha256'] / archive.name
                if target.exists():
                    continue  # identical content under the same name: one remote file serves both
                target.parent.mkdir(exist_ok=True)
                os.link(archive, target)
                public = {k: v for k, v in manifest.items() if k != 'remote'}
                Path(str(target) + '.manifest.json').write_text(json.dumps(public, indent=2) + '\n')
            result = cli(['upload', settings['repo_id'], str(folder), base, '--repo-type', 'dataset',
                          '--commit-message', 'Archive ' + run_id, '--json'], scratch=transfer)
            revision = result['url'].rstrip('/').split('/')[-1]
            if not re.fullmatch('[0-9a-f]{40}', revision):
                raise ValueError('Upload did not return an immutable commit')
        for archive, manifest, _ in new:
            manifest['remote'] = dict(repo_id=settings['repo_id'], revision=revision, verified=True,
                                      path='/'.join((base, manifest['sha256'], archive.name)))
    results = []
    for archive, manifest, stamp in staged:
        if stamp != (archive.stat().st_ino, archive.stat().st_size, archive.stat().st_mtime_ns):
            raise ValueError('Local archive changed during upload')
        storage.atomic_json(Path(str(archive) + '.manifest.json'), manifest)
        archive.unlink()
        fd = os.open(archive.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        results.append(dict(path=str(archive), remote=manifest['remote'],
                            original_bytes=manifest['original_bytes'],
                            compressed_bytes=manifest['compressed_bytes'],
                            compressed_sha256=manifest['compressed_sha256']))
    return results
