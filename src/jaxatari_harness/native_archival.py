"""Explicit, externally attested archival of future neutral native contexts.

This module never infers scientific success or process-tree closure from natural
exit. It neither evaluates policies nor signals processes. Original contracts,
results, process receipts, modes and symlink strings retain their identity.
"""
from __future__ import annotations

import contextlib
import ctypes
import datetime as dt
import errno
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid

from . import storage as S

OWNERSHIP = 'foundry-native-context-ownership-v1'
EXPORT = 'foundry-native-closure-export-v1'
ATTESTATION = 'foundry-native-closure-attestation-v1'
NEUTRAL = Path('/private/tmp/native-contexts')
SCOPE = 'all_writers_including_descendants_and_reparented'
METADATA = re.compile(r'(^|[-_.])(config|status|result|freeze|plan|reservation|manifest|receipt|identity|budget|ledger|index|catalog|quota|state|summary|session|run|auth|credential|stop)([-_.]|$)', re.I)


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def digest(path, logical=False):
    opener = gzip.open if logical else open
    with opener(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def manifest_sha256(entries):
    return hashlib.sha256(json.dumps(entries, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _no_symlink(path, boundary):
    path, boundary = S._absolute(path), S._absolute(boundary)
    if not S._within(path, boundary):
        raise S.StorageError(f'Path escapes archive boundary: {path}')
    for part in [path, *path.parents]:
        if part.is_symlink():
            raise S.StorageError(f'Symlink ancestor refused: {part}')
        if part == boundary:
            break


def tree_manifest(root):
    """Complete deterministic lstat manifest; special nodes are never opened."""
    root = S._absolute(root)
    if root.is_symlink() or not root.is_dir():
        raise S.StorageError(f'Native owner is not an ordinary directory: {root}')
    entries = []
    def walk(path):
        info = path.lstat()
        item = {'path': str(path.relative_to(root)), 'mode': stat.S_IMODE(info.st_mode)}
        if stat.S_ISLNK(info.st_mode):
            item.update(type='symlink', target=os.readlink(path))
        elif stat.S_ISDIR(info.st_mode):
            item['type'] = 'directory'
        elif stat.S_ISREG(info.st_mode):
            item.update(type='file', bytes=info.st_size, sha256=digest(path), mtime_ns=info.st_mtime_ns)
            after = path.lstat()
            if (after.st_ino, after.st_size, after.st_mtime_ns, after.st_mode) != (info.st_ino, info.st_size, info.st_mtime_ns, info.st_mode):
                raise S.StorageError(f'Owner changed while hashing: {path}')
        else:
            item.update(type='fifo' if stat.S_ISFIFO(info.st_mode) else 'socket' if stat.S_ISSOCK(info.st_mode) else 'character_device' if stat.S_ISCHR(info.st_mode) else 'block_device' if stat.S_ISBLK(info.st_mode) else 'special', rdev=info.st_rdev)
        entries.append(item)
        if item['type'] == 'directory':
            for child in sorted(path.iterdir(), key=lambda p: p.name):
                walk(child)
    walk(root)
    return entries


class _BSDInfo(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint32) for n in ('flags', 'status', 'xstatus', 'pid', 'parent_pid', 'uid', 'gid', 'ruid', 'rgid', 'svuid', 'svgid', 'reserved')]
    _fields_ += [('unused_names', ctypes.c_char * 48)]
    _fields_ += [(n, ctypes.c_uint32) for n in ('nfiles', 'pgid', 'pjobc', 'tdev', 'tpgid', 'nice')]
    _fields_ += [('start_seconds', ctypes.c_uint64), ('start_microseconds', ctypes.c_uint64)]


def _current_identity(pid):
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        raise S.StorageError('Invalid saved process identity')
    if sys.platform != 'darwin':
        # Conservative on unqualified platforms: a reused PID also blocks.
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return None
        except PermissionError:
            raise S.StorageError(f'Cannot inspect process {pid}') from None
        return {'pid': pid, 'unqualified_live_pid': True}
    library = ctypes.CDLL('/usr/lib/libproc.dylib', use_errno=True)
    library.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]
    library.proc_pidinfo.restype = ctypes.c_int
    info = _BSDInfo()
    count = library.proc_pidinfo(pid, 3, 0, ctypes.byref(info), ctypes.sizeof(info))
    if count != ctypes.sizeof(info):
        if count == 0 and ctypes.get_errno() == errno.ESRCH:
            return None
        raise S.StorageError(f'Cannot qualify kernel lifetime of PID {pid}')
    return {'pid': int(info.pid), 'uid': int(info.uid), 'started_at': [int(info.start_seconds), int(info.start_microseconds)]}


def _writer_snapshot(identities, roots):
    """Current evidence supplements, never replaces, the external attestation."""
    observed = []
    for saved in identities:
        if not isinstance(saved, dict) or not all(k in saved for k in ('pid', 'uid', 'started_at')):
            raise S.StorageError('Closure export contains an unqualified process identity')
        current = _current_identity(saved['pid'])
        if current and (current.get('unqualified_live_pid') or all(current.get(k) == saved[k] for k in ('pid', 'uid', 'started_at'))):
            raise S.StorageError(f'Known writer lifetime is still alive: PID {saved["pid"]}')
        observed.append({'saved': saved, 'current': current, 'original_lifetime_alive': False})
    executable = shutil.which('lsof')
    if not executable:
        raise S.StorageError('lsof is required for the current open-writer check')
    checks = []
    for root in sorted(set(map(str, roots))):
        completed = subprocess.run([executable, '-nP', '-F', 'pfa', '+D', root], text=True, capture_output=True)
        if completed.returncode not in (0, 1) or completed.stderr.strip():
            raise S.StorageError(f'Open-writer inspection was incomplete at {root}: {completed.stderr.strip()}')
        writers, pid, descriptor = [], None, None
        for line in completed.stdout.splitlines():
            if line.startswith('p'):
                pid = int(line[1:])
            elif line.startswith('f'):
                descriptor = line[1:]
                if descriptor == 'mem':
                    writers.append({'pid': pid, 'descriptor': descriptor, 'access': 'unqualified-memory-mapping'})
            elif line.startswith('a') and line[1:] in ('w', 'u'):
                writers.append({'pid': pid, 'descriptor': descriptor, 'access': line[1:]})
        if writers:
            raise S.StorageError(f'Open writers remain at {root}: {writers}')
        checks.append({'root': root, 'open_writers': []})
    return {'observed_at_utc': now(), 'processes': observed, 'open_file_checks': checks,
            'limitation': 'Current known lifetimes and open write descriptors only; external attestation covers unknown, sleeping and reparented writers.'}


def _json(path):
    if Path(path).is_symlink() or not Path(path).is_file():
        raise S.StorageError(f'Required ordinary JSON metadata is absent: {path}')
    return json.loads(Path(path).read_text())


def _native(path):
    path = S._absolute(path)
    try:
        identity = uuid.UUID(hex=path.name)
    except ValueError as exc:
        raise S.StorageError('Native context requires an opaque UUID4') from exc
    if path.parent != NEUTRAL or identity.version != 4 or identity.hex != path.name:
        raise S.StorageError(f'Native context is not a canonical neutral UUID4 child: {path}')
    _no_symlink(path, NEUTRAL)
    return path


def _mapped(path, contexts):
    path = S._absolute(path)
    for context in contexts:
        source, target = Path(context['path']), Path(context['archive_path'])
        if S._within(path, source) and not source.exists() and target.exists():
            return target / path.relative_to(source)
    return path


def _load_export(run_root, export_path, repository, expected_sha=None):
    root = S.install_root(repository)
    run_root, export_path = S._absolute(run_root), S._absolute(export_path)
    _no_symlink(run_root, root)
    export = _json(export_path)
    if expected_sha is not None and digest(export_path) != expected_sha:
        raise S.StorageError('Closure export SHA-256 differs from reviewed attestation')
    ownership = _json(run_root / 'native-contexts.json')
    plan = _json(run_root / 'plan.json')
    if ownership.get('schema') != OWNERSHIP or export.get('schema') != EXPORT:
        raise S.StorageError('Unrecognized ownership or closure export schema')
    if run_root != S.run_path(ownership['game'], ownership['run_id'], root) or ownership.get('run_root') != str(run_root):
        raise S.StorageError('Run owner differs from canonical storage path')
    if export.get('run_root') != str(run_root) or export.get('run_id') != ownership['run_id']:
        raise S.StorageError('Closure export belongs to another run')
    if (plan.get('plan_sha256') != ownership.get('plan_sha256') or export.get('plan_sha256') != ownership.get('plan_sha256')
            or export.get('ownership_sha256') != digest(run_root / 'native-contexts.json')):
        raise S.StorageError('Closure export is not bound to current ownership and original plan')
    contexts = ownership.get('contexts', [])
    if not contexts or len({row['path'] for row in contexts}) != len(contexts) or len({row['slot'] for row in contexts}) != len(contexts):
        raise S.StorageError('Ownership context/slot list is empty or ambiguous')
    if plan.get('generation_roots') != [row['path'] for row in contexts]:
        raise S.StorageError('Ownership contexts differ from original plan')
    for row in contexts:
        source = _native(row['path'])
        if row.get('archive_path') != str(run_root / 'generations' / source.name):
            raise S.StorageError('Native archive target differs from declared owner')
        _no_symlink(Path(row['archive_path']), root)
    if [{k: r.get(k) for k in ('slot', 'path', 'archive_path')} for r in export.get('contexts', [])] != contexts:
        raise S.StorageError('Export contexts differ from declared ownership')
    allowed = {str(run_root / p) for p in ('native-contexts.json', 'plan.json', 'outer-receipt.json', 'search-state.json', 'final/result.json')}
    allowed |= {str(Path(row['path']) / 'receipt.json') for row in contexts}
    present = {p for p in allowed if _mapped(p, contexts).is_file()}
    evidence = export.get('evidence', [])
    if {row.get('path') for row in evidence} != present or len(evidence) != len(present):
        raise S.StorageError('Closure export omits, duplicates or invents current standard evidence')
    identities = []
    for item in (ownership.get('parent_process_identity'),):
        if item:
            identities.append(item)
    for row in evidence:
        path = _mapped(row['path'], contexts)
        if path.is_symlink() or digest(path) != row['sha256']:
            raise S.StorageError(f'Closure evidence changed: {path}')
        value = _json(path)
        for key in ('search_child_identity', 'native_root_identity'):
            if value.get(key):
                identities.append(value[key])
        for receipt in value.get('stop_receipts', []):
            identities.extend(receipt.get('owned', []))
    canonical = lambda value: json.dumps(value, sort_keys=True)
    if set(map(canonical, identities)) != set(map(canonical, export.get('observed_processes', []))):
        raise S.StorageError('Closure export omits or changes known process lifetimes')
    trees = export.get('trees', [])
    if len(trees) != len(contexts) or {t.get('path') for t in trees} != {c['path'] for c in contexts}:
        raise S.StorageError('Closure export requires a manifest for every declared context, including absent slots')
    for tree in trees:
        entries = tree.get('manifest')
        if tree.get('manifest_sha256') != (manifest_sha256(entries) if entries is not None else None):
            raise S.StorageError('Export tree manifest hash differs from its payload')
    return root, ownership, export


def attestation_template(run_root, closure_export, repository=None):
    """Read only; stdout output must be reviewed and explicitly completed."""
    _, ownership, export = _load_export(run_root, closure_export, repository)
    for tree in export['trees']:
        path = Path(tree['path'])
        actual = tree_manifest(path) if path.exists() else None
        if actual != tree.get('manifest'):
            raise S.StorageError(f'Context differs from closure export: {path}')
    return {'schema': ATTESTATION, 'run_root': ownership['run_root'], 'run_id': ownership['run_id'],
            'ownership_sha256': export['ownership_sha256'], 'plan_sha256': ownership['plan_sha256'],
            'closure_export': {'path': str(S._absolute(closure_export)), 'sha256': digest(closure_export)},
            'observed_at_utc': now(), 'all_writers_closed': None, 'scope': SCOPE, 'attested_by': '',
            'required_review': 'Explicitly establish whole-writer closure, including unknown/reparented descendants; natural native exit is insufficient.'}


@contextlib.contextmanager
def _writable(*directories):
    saved = []
    try:
        for path in dict.fromkeys(map(Path, directories)):
            mode = stat.S_IMODE(path.stat().st_mode)
            saved.append((path, mode))
            if not mode & stat.S_IWUSR:
                path.chmod(mode | stat.S_IWUSR | stat.S_IXUSR)
        yield
    finally:
        for path, mode in reversed(saved):
            if path.exists():
                path.chmod(mode)


def _restore_modes(state, state_path):
    for entry in reversed(state.get('temporary_modes', [])):
        candidates = [Path(entry['path'])]
        if entry.get('alternative_path'):
            candidates.append(Path(entry['alternative_path']))
        found = [p for p in candidates if p.exists()]
        if len(found) != 1:
            raise S.StorageError('Cannot uniquely restore interrupted archive permissions')
        found[0].chmod(entry['mode'])
    if state.get('temporary_modes'):
        state['temporary_modes'] = []
        S.atomic_json(state_path, state)


def _rename_context(context, state, state_path):
    source, target = Path(context['path']), Path(context['archive_path'])
    ancestor = target.parent if target.parent.exists() else Path(state['run_root'])
    state['temporary_modes'] = [
        {'path': str(p), 'mode': stat.S_IMODE(p.stat().st_mode),
         'alternative_path': str(target) if p == source else None}
        for p in dict.fromkeys((source.parent, ancestor, source))]
    state['events'].append({'at_utc': now(), 'action': 'rename_intent', 'source': str(source), 'target': str(target)})
    S.atomic_json(state_path, state)
    try:
        for entry in state['temporary_modes']:
            Path(entry['path']).chmod(entry['mode'] | stat.S_IWUSR | stat.S_IXUSR)
        target.parent.mkdir(exist_ok=True)
        os.rename(source, target)
        S._fsync_directory(source.parent)
        S._fsync_directory(target.parent)
    finally:
        _restore_modes(state, state_path)
    state['events'].append({'at_utc': now(), 'action': 'renamed', 'source': str(source), 'target': str(target)})
    S.atomic_json(state_path, state)


@contextlib.contextmanager
def _journal_writable(state, state_path, *directories):
    state['temporary_modes'] = [{'path': str(p), 'mode': stat.S_IMODE(p.stat().st_mode)}
                                for p in dict.fromkeys(map(Path, directories))]
    S.atomic_json(state_path, state)
    try:
        for entry in state['temporary_modes']:
            Path(entry['path']).chmod(entry['mode'] | stat.S_IWUSR | stat.S_IXUSR)
        yield
    finally:
        _restore_modes(state, state_path)


def _register_with_journal(record, state, state_path, repository):
    record = dict(record)
    record.setdefault('catalog_section', 'records')
    record['available'] = True
    record['metadata_path'] = str(S.overview_path(record['current_path']))
    body = {'schema': 'foundry-run-overview-v1', 'record': record}
    expected_sha = hashlib.sha256((json.dumps(body, ensure_ascii=False, indent=2) + '\n').encode()).hexdigest()
    metadata = {'path': record['metadata_path'], 'sha256': expected_sha}
    state['generated_metadata'] = [m for m in state['generated_metadata'] if m['path'] != metadata['path']] + [metadata]
    S.atomic_json(state_path, state)  # publication intent survives interruption
    with _journal_writable(state, state_path, record['current_path']):
        registered = S.register_run(record, repository)
    if registered != record or digest(record['metadata_path']) != expected_sha:
        raise S.StorageError('Catalog publication differs from journaled overview')
    return registered


def _recover_compression(state, state_path):
    for entry in list(state.get('compression', [])):
        target = Path(entry['compressed_path'])
        temporary = Path(entry['temporary_path']) if entry.get('temporary_path') else None
        if temporary is not None and os.path.lexists(temporary):
            if temporary.parent != target.parent or not temporary.name.startswith('.' + target.name + '.'):
                raise S.StorageError('Unrecognized archive temporary path')
            if temporary.is_symlink() or not temporary.is_file() or digest(temporary) != entry['transport_sha256']:
                raise S.StorageError('Archive temporary transport changed')
        if not target.exists() and entry.get('state') == 'publication_intent':
            original = Path(entry['logical_path'])
            if not original.is_file() or original.is_symlink() or digest(original) != entry['logical_sha256']:
                raise S.StorageError('Interrupted transport has neither verified target nor intact original')
            if temporary is not None and temporary.exists():
                with _journal_writable(state, state_path, temporary.parent):
                    temporary.unlink()
            state['compression'].remove(entry)
        else:
            _verify_transport(entry)
            if temporary is not None and temporary.exists():
                with _journal_writable(state, state_path, temporary.parent):
                    temporary.unlink()
            entry['state'] = 'verified'
    S.atomic_json(state_path, state)


def _publish_relocations(repository, state):
    path = repository / '.runs/_control/relocations.json'
    value = S._load(path, {'schema': 'foundry-relocations-v1', 'rules': [], 'tombstones': [], 'absent': []})
    for context in state['contexts']:
        if context['manifest'] is None:
            continue
        source, target = context['path'], context['archive_path']
        for exclusion in value.get('tombstones', []) + value.get('absent', []):
            if S._within(Path(source), S._prefix(exclusion)):
                raise S.StorageError('Declared source is excluded by historical availability metadata')
        matches = [r for r in value.get('rules', []) if r['original_prefix'] == source]
        if any(r['target_prefix'] != target for r in matches):
            raise S.StorageError('Native context already has a conflicting relocation')
        if not matches:
            value['rules'].append({'original_prefix': source, 'target_prefix': target, 'owner_record_id': context['record_id']})
    S.atomic_json(path, value)


def _expected_file(path, item):
    if path.is_symlink() or not path.is_file():
        raise S.StorageError(f'Original archive input is no longer an ordinary file: {path}')
    info = path.stat()
    if (info.st_size != item['bytes'] or stat.S_IMODE(info.st_mode) != item['mode'] or info.st_mtime_ns != item['mtime_ns'] or digest(path) != item['sha256']):
        raise S.StorageError(f'Archive input differs from frozen manifest: {path}')


def _verify_transport(entry):
    target = Path(entry['compressed_path'])
    if target.is_symlink() or not target.is_file():
        raise S.StorageError('Verified gzip transport is absent or is a symlink')
    st = target.stat()
    if (digest(target) != entry['transport_sha256'] or digest(target, logical=True) != entry['logical_sha256']
            or st.st_size != entry['transport_bytes'] or stat.S_IMODE(st.st_mode) != entry['mode'] or st.st_mtime_ns != entry['mtime_ns']):
        raise S.StorageError('Verified gzip transport changed')


def _compress_one(path, item, state, state_path):
    entries = state.setdefault('compression', [])
    previous = next((e for e in entries if e['logical_path'] == str(path)), None)
    if previous:
        _verify_transport(previous)
        if path.exists():
            _expected_file(path, item)
            with _journal_writable(state, state_path, path.parent):
                path.unlink()
                S._fsync_directory(path.parent)
        return
    _expected_file(path, item)
    target = Path(str(path) + '.gz')
    if os.path.lexists(target):
        raise S.StorageError(f'Refusing unknown preexisting gzip transport: {target}')
    with _journal_writable(state, state_path, path.parent):
        fd, name = tempfile.mkstemp(prefix='.' + target.name + '.', dir=path.parent)
        temporary = Path(name)
        try:
            with os.fdopen(fd, 'wb') as raw, path.open('rb') as source:
                with gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as stream:
                    shutil.copyfileobj(source, stream)
                raw.flush()
                os.fsync(raw.fileno())
            temporary.chmod(item['mode'])
            os.utime(temporary, ns=(item['mtime_ns'], item['mtime_ns']))
            if digest(temporary, logical=True) != item['sha256']:
                raise S.StorageError('Gzip roundtrip differs from original frozen bytes')
            _expected_file(path, item)
            entry = {'logical_path': str(path), 'compressed_path': str(target), 'logical_sha256': item['sha256'],
                     'logical_bytes': item['bytes'], 'transport_sha256': digest(temporary), 'transport_bytes': temporary.stat().st_size,
                     'temporary_path': str(temporary), 'state': 'publication_intent', 'mode': item['mode'], 'mtime_ns': item['mtime_ns'], 'transport_owned': True}
            entries.append(entry)
            S.atomic_json(state_path, state)  # durable publication intent precedes exclusive link
            os.link(temporary, target)  # never overwrite an unrelated target
            S._fsync_directory(path.parent)
            entry['state'] = 'verified'
            S.atomic_json(state_path, state)  # durable proof precedes unlink
            _verify_transport(entry)
            _expected_file(path, item)
            path.unlink()
            S._fsync_directory(path.parent)
        finally:
            temporary.unlink(missing_ok=True)


def _context_success(proof, receipt, source, contexts, run_root):
    """Bind immutable generation output to its parent's later policy admission."""
    slot = receipt.get('slot_record') or {}
    consumed = receipt.get('consumed_slot') or {}
    number = consumed.get('slot')
    context = [c for c in contexts if c.get('path') == str(source.parent) and c.get('slot') == number]
    if run_root is None or len(context) != 1 or type(number) is not int or slot.get('slot') != number:
        return False
    run_root = S._absolute(run_root)
    plan = _json(run_root / 'plan.json')
    study = plan.get('study_plan_sha256')
    if (not isinstance(study, str) or not re.fullmatch('[a-f0-9]{64}', study)
            or plan.get('run_root') != str(run_root) or plan.get('search_id') != run_root.name
            or consumed.get('receipt_id') != f'{run_root.name}:slot:{number}'
            or consumed.get('run_directory') != str(source.parent) or consumed.get('consumed') is not True
            or receipt.get('study_plan_sha256') != plan.get('study_plan_sha256')
            or consumed.get('study_plan_sha256') != plan.get('study_plan_sha256')):
        return False
    def bound(name, expected):
        evidence = proof.get(name)
        if (not isinstance(evidence, dict) or evidence.get('path') != str(expected)
                or not isinstance(evidence.get('sha256'), str)
                or not re.fullmatch('[a-f0-9]{64}', evidence['sha256'])
                or expected.is_symlink() or digest(expected) != evidence['sha256']):
            raise S.StorageError('Native compression requires hash-bound evidence from its actual parent')
        return _json(expected)
    admission = bound('parent_admission', run_root / f'admission-slot-{number}.json')
    state = bound('parent_search_state', run_root / 'search-state.json')
    records = state.get('records')
    records = [row for row in records if isinstance(row, dict) and row.get('slot') == number] if isinstance(records, list) else []
    generation = receipt.get('generation') or {}
    syntax = receipt.get('syntax') or {}
    candidate = slot.get('candidate_sha')
    code = slot.get('code')
    received_source = _mapped(source.parent / 'received_source.py', contexts)
    return (isinstance(code, str) and bool(code.strip()) and hashlib.sha256(code.encode()).hexdigest() == candidate
            and received_source.is_file() and not received_source.is_symlink() and digest(received_source) == candidate
            and slot.get('attempt_status') == 'completed' and slot.get('policy_status') == 'not_checked'
            and receipt.get('suspended') is False and receipt.get('observed_tool_operation') is None
            and not any(receipt.get(k) for k in ('error_type', 'stop_error_type', 'drain_error_type'))
            and generation.get('attempt_status') == 'completed' and generation.get('submission_status') == 'source_received'
            and generation.get('candidate_sha') == candidate and generation.get('code') == code
            and generation.get('capture_complete') is True and generation.get('exit_code') == 0
            and generation.get('stop_reason') == 'natural_exit'
            and syntax.get('status') == 'syntax_valid' and syntax.get('candidate_sha') == candidate
            and admission.get('candidate_sha') == candidate and admission.get('policy_status') == 'valid'
            and admission.get('admission_status') == 'admitted' and admission.get('failure_stage') is None
            and state.get('plan_sha256') == plan.get('plan_sha256') and len(records) == 1
            and records[0] == {**slot, 'policy_status': 'valid'})


def _success(proof, allowed, contexts, parent=False, run_root=None):
    if not isinstance(proof, dict) or proof.get('accepted') is not True:
        raise S.StorageError('Compression requires explicit accepted success evidence')
    source = S._absolute(proof.get('result_path', ''))
    if source != allowed:
        raise S.StorageError('Compression success proof belongs to another owner')
    path = _mapped(source, contexts)
    if path.is_symlink() or digest(path) != proof.get('logical_sha256'):
        raise S.StorageError('Compression success evidence changed')
    value = _json(path)
    if parent:
        scoring = value.get('scoring') or {}
        okay = (value.get('gameplay_status') == 'completed' and value.get('reporting_status') == 'succeeded'
                and value.get('learner_status') == 'frozen_selected_policy' and value.get('runtime_and_policy_unchanged') is True
                and value.get('controller_phase') == 'finished' and scoring.get('status') == 'complete'
                and scoring.get('panel_identity_complete') is True and isinstance(scoring.get('valid_n'), int)
                and scoring['valid_n'] > 0 and scoring['valid_n'] == scoring.get('planned_denominator'))
        if value.get('research_contract_status') in ('not_accepted', 'rejected'):
            okay = False
    else:
        okay = _context_success(proof, value, source, contexts, run_root)
    if not okay:
        raise S.StorageError('Actual owner result does not establish accepted successful completion')


def _compression_owners(state):
    attest, run_root = state['attestation'], Path(state['run_root'])
    contexts = state['contexts']
    owners = []
    if attest.get('compression_success'):
        _success(attest['compression_success'], run_root / 'final/result.json', contexts, parent=True)
        owners.append((run_root, state['run_manifest']))
    for proof in attest.get('compression_context_success', []):
        source = _native(proof['path'])
        found = [c for c in contexts if c['path'] == str(source) and c['manifest'] is not None]
        if len(found) != 1:
            raise S.StorageError('Context compression proof has no owned physical context')
        _success(proof, source / 'receipt.json', contexts, run_root=run_root)
        owners.append((Path(found[0]['archive_path']), found[0]['manifest']))
    if not owners:
        raise S.StorageError('--compress requires owner-specific accepted success evidence')
    return owners


def _apply_compression(state, state_path):
    owners = _compression_owners(state)
    for owner, entries in owners:
        for item in entries:
            relative = Path(item['path'])
            if (item['type'] != 'file' or item['bytes'] < 1024 * 1024 or relative.suffix not in ('.json', '.jsonl')
                    or METADATA.search(relative.name) or {'native-contexts', 'generations', 'frozen', 'candidates', 'prior-candidates', 'initial-policy'}.intersection(relative.parts[:-1])):
                continue
            if not any(word in str(relative).lower() for word in ('history', 'trajectory', 'trace', 'export')):
                continue
            _compress_one(owner / relative, item, state, state_path)


def _verify_context(context, state):
    source, target = Path(context['path']), Path(context['archive_path'])
    if context['manifest'] is None:
        if os.path.lexists(source) or os.path.lexists(target):
            raise S.StorageError('Previously absent native slot unexpectedly acquired data')
        return
    locations = [p for p in (source, target) if os.path.lexists(p)]
    if len(locations) != 1:
        raise S.StorageError('Native owner location is missing or ambiguous')
    location = locations[0]
    actual = {r['path']: r for r in tree_manifest(location)}
    expected = {r['path']: r for r in context['manifest']}
    for metadata in state.get('generated_metadata', []):
        path = Path(metadata['path'])
        if S._within(path, location):
            relative = str(path.relative_to(location))
            if path.is_symlink() or (path.exists() and digest(path) != metadata['sha256']):
                raise S.StorageError('Generated archive overview changed unexpectedly')
            actual.pop(relative, None)
            for parent in Path(relative).parents:
                if str(parent) != '.' and str(parent) not in expected:
                    actual.pop(str(parent), None)
    for entry in state.get('compression', []):
        logical = Path(entry['logical_path'])
        if S._within(logical, location):
            relative = str(logical.relative_to(location))
            item = expected.get(relative)
            if not item or item.get('sha256') != entry['logical_sha256']:
                raise S.StorageError('Compressed representation is not part of original owner')
            _verify_transport(entry)
            actual.pop(str(Path(entry['compressed_path']).relative_to(location)), None)
            if relative not in actual:
                actual[relative] = item
    if actual != expected:
        raise S.StorageError(f'Native owner differs from attested original manifest: {location}')


def finalize_native_contexts(run_root, attestation_path, attestation_sha256, repository=None, compress=False):
    """Explicit administrative action; no experiment status is rewritten."""
    repository = S.install_root(repository)
    run_root, attestation_path = S._absolute(run_root), S._absolute(attestation_path)
    if not re.fullmatch('[a-f0-9]{64}', attestation_sha256 or '') or digest(attestation_path) != attestation_sha256:
        raise S.StorageError('External attestation SHA-256 must match its exact reviewed bytes')
    attest = _json(attestation_path)
    if (attest.get('schema') != ATTESTATION or attest.get('all_writers_closed') is not True or attest.get('scope') != SCOPE
            or not isinstance(attest.get('attested_by'), str) or not attest['attested_by'].strip()):
        raise S.StorageError('Explicit externally attributed whole-writer closure is required')
    for path in (attestation_path, S._absolute(attest['closure_export']['path'])):
        if S._within(path, run_root) or S._within(path, NEUTRAL):
            raise S.StorageError('Closure export and attestation must be stored outside owned data trees')
    state_path = repository / '.runs/_control/closures' / (attestation_sha256 + '.json')
    _no_symlink(state_path, repository)
    with S.starts_lock(repository):
        state = S._load(state_path)
        _, ownership, export = _load_export(run_root, attest['closure_export']['path'], repository, attest['closure_export']['sha256'])
        if any(attest.get(k) != expected for k, expected in (('run_root', str(run_root)), ('run_id', ownership['run_id']),
                ('ownership_sha256', export['ownership_sha256']), ('plan_sha256', ownership['plan_sha256']))):
            raise S.StorageError('Attestation belongs to different ownership, plan or run')
        if state is None:
            try:
                observed = dt.datetime.fromisoformat(attest['observed_at_utc'])
                exported = dt.datetime.fromisoformat(export['snapshot_utc'])
                age = (dt.datetime.now(dt.timezone.utc) - observed).total_seconds()
                if observed.tzinfo is None or exported.tzinfo is None or observed < exported or not -5 <= age <= 600:
                    raise ValueError()
            except (ValueError, KeyError, TypeError):
                raise S.StorageError('Initial closure attestation must be timezone qualified, after its export, and at most ten minutes old') from None
            index = S._load(repository / '.runs/index.json', {})
            matches = [r for r in index.get('records', []) if r.get('current_path') == str(run_root) and r.get('run_id') == ownership['run_id']]
            if len(matches) != 1:
                raise S.StorageError('Future run must have exactly one pre-existing canonical catalog owner')
            contexts = []
            for row in ownership['contexts']:
                tree = next(t for t in export['trees'] if t['path'] == row['path'])
                if os.path.lexists(row['archive_path']):
                    raise S.StorageError('Native target already exists without this archive journal')
                source = Path(row['path'])
                actual = tree_manifest(source) if source.exists() else None
                if actual != tree.get('manifest'):
                    raise S.StorageError(f'Native bytes differ from exported manifest: {source}')
                if source.exists() and source.stat().st_dev != run_root.stat().st_dev:
                    raise S.StorageError('Cross-volume native archival refused')
                if actual is not None and (source / 'run.json').is_file():
                    try:
                        old_overview = _json(source / 'run.json')
                    except (ValueError, S.StorageError):
                        old_overview = {}
                    if old_overview.get('schema') == 'foundry-run-overview-v1':
                        raise S.StorageError('Native input already contains a generated run overview; explicit ownership reconciliation is required')
                contexts.append({**row, 'record_id': 'native-context-' + source.name, 'manifest': actual})
            state = {'schema': 'foundry-native-archive-v1', 'run_root': str(run_root), 'attestation_sha256': attestation_sha256,
                     'attestation': attest, 'closure_export': export, 'created_at_utc': now(), 'contexts': contexts,
                     'run_manifest': tree_manifest(run_root), 'original_owner_record': matches[0], 'state': 'prepared',
                     'generated_metadata': [], 'compression': [], 'events': []}
        elif state.get('attestation_sha256') != attestation_sha256 or state.get('run_root') != str(run_root):
            raise S.StorageError('Archive journal belongs to another attestation')
        _restore_modes(state, state_path)
        roots = [run_root] + [_mapped(c['path'], state['contexts']) for c in state['contexts'] if c['manifest'] is not None]
        state['writer_check'] = _writer_snapshot(export.get('observed_processes', []), roots)
        _recover_compression(state, state_path)
        for context in state['contexts']:
            _verify_context(context, state)
        if compress:
            _compression_owners(state)  # Reject invalid success proofs before moving any original tree.
        S.atomic_json(state_path, state)
        for context in state['contexts']:
            source, target = Path(context['path']), Path(context['archive_path'])
            if context['manifest'] is None or target.exists():
                continue
            _no_symlink(target, repository)
            _rename_context(context, state, state_path)
        for context in state['contexts']:
            _verify_context(context, state)
        _publish_relocations(repository, state)
        if compress:
            _apply_compression(state, state_path)
        # Metadata is supplementary. Scientific status and authentic source identity
        # come from the original catalog row and immutable native receipts.
        for context in state['contexts']:
            if context['manifest'] is None:
                continue
            current = Path(context['archive_path'])
            receipt_path = current / 'receipt.json'
            receipt = _json(receipt_path) if receipt_path.is_file() else {}
            slot = receipt.get('slot_record') or {}
            record = {'record_id': context['record_id'], 'catalog_id': context['record_id'], 'run_id': None,
                      'kind': 'generation_attempt', 'game': ownership['game'], 'parent_run_id': ownership['run_id'],
                      'path': context['path'], 'current_path': str(current), 'generation_slot': context['slot'],
                      'status': {'value': slot.get('attempt_status', 'unknown'), 'source': str(receipt_path) if receipt else None},
                      'storage_state': 'verified_archived', 'current_writer_state': {'value': 'externally_attested_closed',
                          'observed_at_utc': attest['observed_at_utc'], 'attestation_sha256': attestation_sha256},
                      'archive_manifest': str(state_path), 'original_manifest_sha256': manifest_sha256(context['manifest'])}
            _register_with_journal(record, state, state_path, repository)
        owner = {**state['original_owner_record'], 'storage_state': 'verified_archived',
                 'current_writer_state': {'value': 'externally_attested_closed', 'observed_at_utc': attest['observed_at_utc'],
                                          'attestation_sha256': attestation_sha256}, 'native_context_archive': str(state_path)}
        _register_with_journal(owner, state, state_path, repository)
        state['state'] = 'verified_archived'
        state['completed_at_utc'] = state.get('completed_at_utc') or now()
        S.atomic_json(state_path, state)
        for context in state['contexts']:
            _verify_context(context, state)
        return {'schema': 'foundry-native-archive-report-v1', 'run_root': str(run_root), 'journal': str(state_path),
                'state': state['state'], 'archived_contexts': sum(c['manifest'] is not None for c in state['contexts']),
                'absent_slots': sum(c['manifest'] is None for c in state['contexts']), 'compressed_files': len(state['compression']),
                'scientific_status': state['original_owner_record'].get('status'), 'writer_check': state['writer_check']}
