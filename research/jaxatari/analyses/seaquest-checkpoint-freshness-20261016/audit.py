"""Read-only candidate audit. Writes only this branch's sanitized evidence.

No implementation imports, registry creation/update, seeds, sessions or auth.
Current-ref snapshots and finite local metadata coverage are not a reservation.
"""
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
MIRROR = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
MAIN = '5d193c7e75ff81c8bc1e4d22814aa8debe25f857'
CANDIDATES = [100001803, 100001804, 100001805]
PATTERN = re.compile(rb'(?<![0-9])100001(?:803|804|805)(?![0-9])')
NEIGHBORS = re.compile(rb'(?<![0-9])100001(?:79[0-9]|80[0-2])(?![0-9])')
SUFFIXES = {'.json', '.md', '.py', '.txt', '.csv', '.toml'}
EXCLUDED = {'.git', '.codex', '.agents', 'private', 'sessions', 'session',
            'requests', 'events', 'logs', 'auth', 'credentials', 'node_modules',
            'site-packages', 'venv', '.venv', '__pycache__', 'upstream'}
MAX_BYTES = 16 * 1024 * 1024


def sha(raw): return hashlib.sha256(raw).hexdigest()
def encode(value): return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
def git(root, *args): return subprocess.check_output(['git', '-C', str(root), *args])
def save(name, value): (HERE/name).write_bytes(json.dumps(value, indent=2, sort_keys=True).encode()+b'\n')


def allowed(name):
    p = Path(name)
    lower = [part.lower() for part in p.parts]
    return (p.suffix.lower() in SUFFIXES and not EXCLUDED.intersection(lower)
            and not any(any(word in part for word in ('session', 'auth', 'credential', 'transcript', 'conversation', 'request', 'response')) for part in lower)
            and not p.name.lower().endswith(('.jsonl', '.jsonl.gz')))


def hits(raw):
    # No raw line/body exports: only bounded context around exact numeric hits.
    return [{'number': int(m.group()), 'byte_offset': m.start(),
             'context': raw[max(0, m.start()-70):min(len(raw), m.end()+70)].decode('utf-8', 'replace')}
            for m in PATTERN.finditer(raw)]


def refs(root):
    rows = git(root, 'for-each-ref', '--format=%(refname) %(objectname)', 'refs/heads', 'refs/remotes', 'refs/tags').decode().splitlines()
    return {line.split(' ', 1)[0]: line.split(' ', 1)[1] for line in rows}


def scan_git(root):
    mapping = refs(root); commits = {}
    for ref in mapping:
        commit = git(root, 'rev-parse', ref+'^{commit}').decode().strip()
        commits.setdefault(commit, []).append(ref)
    objects = {}; inventories = {}; excluded = 0; oversize = []
    for commit in commits:
        entries = []
        for line in git(root, 'ls-tree', '-rlz', commit).split(b'\0'):
            if not line: continue
            meta, name = line.split(b'\t', 1); mode, typ, blob, size = meta.decode().split()
            name = name.decode()
            if typ != 'blob' or not allowed(name): excluded += 1; continue
            if int(size) > MAX_BYTES: oversize.append({'commit': commit, 'path': name, 'bytes': int(size)}); continue
            entries.append([name, blob, int(size)])
            objects.setdefault(blob, []).append({'commit': commit, 'path': name})
        inventories[commit] = {'refs': commits[commit], 'eligible_files': len(entries), 'inventory_sha256': sha(encode(entries))}
    matches = []; inspected = 0
    # One batch process reads only selected metadata/source/doc blobs.
    process = subprocess.Popen(['git', '-C', str(root), 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for blob, places in objects.items():
            process.stdin.write((blob+'\n').encode()); process.stdin.flush()
            header = process.stdout.readline().decode().split(); length = int(header[2])
            raw = process.stdout.read(length)
            if len(raw) != length or process.stdout.read(1) != b'\n': raise ValueError('Incomplete Git readback')
            inspected += len(raw)
            found = hits(raw)
            if found: matches.append({'git_blob': blob, 'sha256': sha(raw), 'occurrences': found, 'locations': places})
    finally:
        process.stdin.close(); process.stdout.close(); process.wait(timeout=10)
    if process.returncode: raise ValueError('Git blob reader failed')
    return {'repository': str(root), 'head': git(root, 'rev-parse', 'HEAD').decode().strip(),
            'status_porcelain': git(root, 'status', '--porcelain').decode(),
            'refs': mapping, 'unique_current_ref_commits': len(commits), 'commit_inventories': inventories,
            'unique_eligible_blobs': len(objects), 'eligible_blob_bytes': inspected,
            'excluded_path_instances': excluded, 'oversize_files': oversize, 'matches': matches,
            'limits': 'Current refs only, not every historical commit or unreachable blob. Selected text metadata/source/docs only; raw sessions/auth/events excluded.'}


def scan_local(roots):
    inventory = []; matches = []; excluded = 0; oversize = []; absent = []; symlinks = []
    for root in roots:
        root = Path(root)
        if not root.exists(): absent.append(str(root)); continue
        for directory, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = sorted(name for name in dirs if name.lower() not in EXCLUDED
                             and 'session' not in name.lower() and 'auth' not in name.lower()
                             and not (Path(directory)/name).is_symlink())
            for name in sorted(files):
                path = Path(directory)/name
                if not allowed(str(path.relative_to(root))): excluded += 1; continue
                if path.suffix.lower() == '.json' and not any(word in name.lower() for word in
                        ('reserv', 'binding', 'config', 'status', 'result', 'summary', 'ledger', 'registry',
                         'panel', 'manifest', 'claim', 'execution', 'draft', 'freeze', 'contract', 'eval', 'meta')):
                    excluded += 1; continue
                if path.is_symlink(): symlinks.append(str(path)); continue
                if path.stat().st_size > MAX_BYTES: oversize.append(str(path)); continue
                before = path.stat(); raw = path.read_bytes(); after = path.stat()
                if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):
                    raise ValueError('Local metadata changed while reading: '+str(path))
                item = {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}
                inventory.append(item)
                found = hits(raw)
                if found: matches.append({**item, 'occurrences': found})
    return {'roots': [str(p) for p in roots], 'files': inventory, 'inspected_files': len(inventory),
            'inventory_sha256': sha(encode(inventory)), 'excluded_files': excluded,
            'oversize_files': oversize, 'symlink_files_not_followed': symlinks,
            'absent_roots': absent, 'matches': matches,
            'limits': 'Finite snapshots of selected local text metadata/docs/source; no private/auth/session/event/history streams, external symlink trees or archive decompression.'}


def registry_snapshot():
    path = (MIRROR/'.local/jaxatari/run-registry.json').resolve(strict=True)
    lock = path.with_name('run-registry.lock'); descriptor = os.open(lock, os.O_RDONLY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_SH)
        raw = path.read_bytes(); data = json.loads(raw)
        matches = [{'id': key, 'occurrences': hits(encode(item))} for key, item in data['runs'].items() if hits(encode(item))]
        return {'path': str(path), 'lock': str(lock), 'lock_mode': 'LOCK_SH on preexisting O_RDONLY descriptor',
                'sha256': sha(raw), 'bytes': len(raw), 'next_seed': data['next_seed'], 'run_records': len(data['runs']),
                'candidate_run_record_matches': matches, 'written_or_initialized': False}
    finally:
        fcntl.flock(descriptor, fcntl.LOCK_UN); os.close(descriptor)


def main():
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    imported_raw = git(MIRROR, 'show', MAIN+':consolidation/IMPORTED_REFS.json')
    imported = json.loads(imported_raw)
    originals = [Path(imported['source_repository']), *[Path(row['source_repository']) for row in imported['additional_sources']]]
    committed = {}
    for name in ('consolidation/CONSUMED_PANELS.json', 'consolidation/IMPORTED_REFS.json',
                 'coordination/local-ledger-snapshot-20261013.json', 'coordination/local-registry-snapshot-20261013.json'):
        raw = git(MIRROR, 'show', MAIN+':'+name)
        committed[name] = {'sha256': sha(raw), 'bytes': len(raw), 'candidate_occurrences': hits(raw),
                           'neighbor_numbers_present': sorted({int(m.group()) for m in NEIGHBORS.finditer(raw)})}
    before = registry_snapshot()
    git_scans = [scan_git(root) for root in [MIRROR, *originals]]
    local_roots = [MIRROR/'.local/jaxatari/runs', MIRROR/'.local/jaxatari/evaluations', MIRROR/'.local/jaxatari/diagnostics',
                   MIRROR/'.local/kingkong-root-driver-20261015/.local', MIRROR/'.local/kingkong-alias-closure-20261015/.local',
                   MIRROR/'.local/harness-open-points-audit-20261014/.local',
                   *[root/'envs' for root in originals], *[root/'artifacts' for root in originals]]
    local = scan_local(local_roots)
    after = registry_snapshot()
    result = {'schema': 'seaquest-checkpoint-candidate-freshness-review-v1', 'status': 'read_only_audit_not_reservation',
              'started_at_utc': started, 'finished_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'candidate_mapping': dict(zip(('paired-exploration','validation-a-unused','validation-b-unused'),CANDIDATES)),
              'main_commit': MAIN, 'main_end_commit': git(MIRROR,'rev-parse','main').decode().strip(),
              'committed_coordination': committed, 'registry_before': before, 'registry_after': after,
              'registry_unchanged_during_audit': before['sha256']==after['sha256'],
              'main_ledger_end_sha256': sha(git(MIRROR,'show','main:consolidation/CONSUMED_PANELS.json')),
              'git_scans': git_scans, 'local_metadata': local,
              'effects': {'reserved_seeds':0,'native_gameframes':0,'runtime_imports':0,'models':0,'provider_requests':0,'auth_or_raw_sessions_read':False},
              'limits': ['No worldwide or unknown external usage proof.', 'No freshness or execution authorization before Root atomically rechecks and reserves.',
                         'Numbers in prose/source/drafts are classified separately from seed use or reservation; snapshot may become stale after audit.',
                         'Literal numeric matches; arithmetic/generated/range-only seed declarations need separate semantic assessment.']}
    save('AUDIT.json',result)
    print(json.dumps({'status':result['status'],'main':MAIN,'registry':before,'git_counts':[{'repository':r['repository'],'refs':len(r['refs']),'commits':r['unique_current_ref_commits'],'blobs':r['unique_eligible_blobs'],'matching_blobs':len(r['matches'])} for r in git_scans], 'local_files':local['inspected_files'],'local_matching_files':len(local['matches'])},indent=2))


if __name__ == '__main__': main()
