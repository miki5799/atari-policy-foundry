"""One reviewed six-slot allocation. No export, learner, Auth or runtime API.

Production use is Root-only after separately hashed current prerequisites.
The imported helpers have no I/O until called. Never retry a retained intent.
"""
import argparse
import copy
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

ROOT = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
STUDY = ROOT / '.local/harness-journal-study-v3-20261016'
RUNTIME = ROOT / '.local/harness-journal-contract-20261016'
DOC = ROOT / '.local/harness-open-points-audit-20261014'
PREP = ROOT / '.local/jaxatari/studies/kingkong-journal-pilot-v3-20261016/preparation01'
REGISTRY = ROOT / '.local/jaxatari/run-registry.json'
LOCK = REGISTRY.with_name('run-registry.lock')
LOCK_IDENTITY = (16777233, 256448974)
BEFORE_SHA = 'b5aa349a6e7cb6b8c3ced7307431538adddff8d18b4418a9f8735ce148f4ccf1'
SPEC = DOC / 'research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/ROOT_RESERVATION_SPEC.json'
SPEC_SHA = 'e7a7e4a875ce90e51d7cbb4c6a116795b07127b8eb3fcfb53d1c214a837ea982'
PREP_SHA = 'e4a7c85d524116744f7d4bb0aafa918353c074ffbe3583a1273c95b81b6b3660'
PROPOSAL_SHA = '5cf1ed9fec7709cf206b007520503bc5b5f2c3cfa0bc20d072dc9dd463cee5d2'
STUDY_PIN = '33f87a14622ade465a31c5c049758bb912c61026'
RUNTIME_PIN = '898ed7484edd9293fc19c03b80a0ea1d693e78fb'
LEDGER_PATH = 'consolidation/CONSUMED_PANELS.json'
ORDER = ['B1.journal_instruction', 'B1.control', 'B2.control', 'B2.journal_instruction', 'B3.journal_instruction', 'B3.control']
SEEDS = set(range(100001806, 100001818))

def require(ok, message):
    if not ok: raise ValueError(message)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def encode(value): return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + '\n').encode()
def git(path, *args): return subprocess.check_output(['git', '-C', str(path), *args])
def safe_read(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path, 'Canonical input path required')
    require(stat.S_ISREG(path.lstat().st_mode), 'Regular input file required')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        with os.fdopen(fd, 'rb', closefd=False) as stream: raw = stream.read()
        after = path.stat()
        require((before.st_dev, before.st_ino) == (after.st_dev, after.st_ino), 'Input replaced while reading')
        return raw
    finally: os.close(fd)
def save_new(path, raw):
    with Path(path).open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
def sync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)

def atomic_registry_replace(path, temporary, before_sha, after):
    """Existing owned-temp/fsync/replace/readback convention; original error kept.

    An error at or after replace is not proof that allocation did not happen.
    This helper deliberately never deletes retained temporary/effect evidence.
    """
    attempted = False
    try:
        save_new(temporary, after)
        require(sha(safe_read(path)) == before_sha, 'Registry changed before replace')
        attempted = True
        os.replace(temporary, path)
        sync_dir(Path(path).parent)
        require(safe_read(path) == after, 'Registry readback differs')
    except BaseException as original:
        original.allocation_effect_state = 'unknown_after_replace_attempt' if attempted else 'replace_not_attempted'
        original.add_note('Allocation effect: ' + original.allocation_effect_state + '; no automatic retry or unused/refund inference')
        raise

def typed_used_seeds(value):
    """Only declared seed-bearing fields; next_seed/history prose is not use."""
    result = set()
    if isinstance(value, dict):
        for key, child in value.items():
            if key in ('seed', 'exploration_seed', 'seeds', 'evaluation_seeds', 'all_reserved_seeds', 'protected_reserved_unused_seeds'):
                def collect(x):
                    if type(x) is int: result.add(x)
                    elif isinstance(x, (list, dict)):
                        for item in (x.values() if isinstance(x, dict) else x): collect(item)
                collect(child)
            result.update(typed_used_seeds(child))
    elif isinstance(value, list):
        for child in value: result.update(typed_used_seeds(child))
    return result

def allocate(args):
    reviewed = {}
    def bound(path, expected=None):
        raw = safe_read(path)
        if expected is not None: require(sha(raw) == expected, 'Bound input hash differs: ' + str(path))
        reviewed[Path(path)] = raw
        return json.loads(raw)
    own = Path(__file__).resolve(strict=True)
    own_raw = safe_read(own); reviewed[own] = own_raw
    requirements = bound(args.prerequisites, args.prerequisites_sha256)
    require(requirements.get('schema') == 'root-journal-v3-allocation-prerequisites-v1' and
            requirements.get('allocation_execution_authorized') is True, 'Root allocation adoption required')
    require(requirements['mutator_sha256'] == sha(own_raw), 'Mutator source not adopted')
    main = requirements['main_commit']; ledger_sha = requirements['ledger_sha256']
    require(len(main) == 40 and len(ledger_sha) == 64, 'Concrete Main/Ledger pins required')
    spec = bound(SPEC, SPEC_SHA)
    require(git(DOC, 'show', '88bad07:' + str(SPEC.relative_to(DOC))) == reviewed[SPEC], 'Root SPEC not exact committed bytes')
    preparation = bound(PREP / 'PREPARATION_RESULT.json', PREP_SHA)
    proposal = bound(PREP / 'REGISTRY_PROPOSAL.json', PROPOSAL_SHA)
    require(preparation['status'] == 'prepared-unadmitted-not-launched' and preparation['execution_authorized'] is False, 'Unexpected preparation status')
    require(spec['serial_slot_order'] == ORDER and list(preparation['slots']) == ORDER, 'Fixed slot order differs')
    require(len(spec['common_composition']) == 26, 'Expected Completion composition')
    require(spec['panels'] == {'B1': list(range(100001806, 100001810)), 'B2': list(range(100001810, 100001814)), 'B3': list(range(100001814, 100001818))}, 'Fixed panels differ')
    run_ids = spec['run_ids']; require(len(run_ids) == len(set(run_ids.values())) == 6, 'Six distinct run IDs required')
    require(set(proposal['runs']) == set(run_ids.values()), 'Proposal has different run IDs')
    configs = {}
    for slot in ORDER:
        run_id = run_ids[slot]; destination = PREP / 'runs' / run_id
        reference = preparation['slots'][slot]
        for name, item in reference['files'].items():
            require(Path(item['path']) == destination / name, 'Prepared file route differs')
            bound(destination / name, item['sha256'])
        raw = reviewed[destination / 'config.json']; config = json.loads(raw)
        require(raw == reviewed[destination / 'reservation.json'], 'Config/reservation differ')
        require(config['status'] == 'reserved-ready' and config['run_id'] == run_id, 'Prepared run state differs')
        require(config['source_commit'] == RUNTIME_PIN and config['learner_slot'] == slot and config['study_reservation_spec_sha256'] == SPEC_SHA, 'Config identity differs')
        require(config['evaluation_seeds'] == spec['panels'][slot.split('.')[0]], 'Paired panel differs')
        require(config['model'] == 'gpt-6.1-sol' and config['reasoning_effort'] == 'xhigh', 'Selected model/effort differs')
        require(config['learner_runtime_identity'] == spec['learner_runtime_identity'], 'Runtime identity differs')
        require(all(config.get(k) == v for k, v in spec['common_composition'].items()), 'Composition differs')
        require(not Path(config['private_dir']).exists(), 'Existing run private state; no retry')
        public = json.loads(reviewed[destination / 'capsule-manifest.json'])
        require(len(public) == 6 and public == reference['public_inputs'], 'Public manifest differs')
        capsule = destination / 'capsule'
        require(set(x.name for x in capsule.iterdir()) == set(public), 'Public file set differs')
        for name, expected in public.items():
            path = capsule / name
            source = safe_read(path); require(sha(source) == expected, 'Public bytes differ')
            reviewed[path] = source
        row = proposal['runs'][run_id]
        require(row['path'] == str(destination) and row['game'] == 'kingkong' and row['status'] == 'prepared', 'Registry proposal route/status differs')
        require(row['source_commit'] == RUNTIME_PIN and row['config_sha256'] == sha(raw) and row['evaluation_seeds'] == config['evaluation_seeds'], 'Proposal/config binding differs')
        require(all(row.get(k) == v for k, v in spec['common_composition'].items()), 'Proposal composition differs')
        configs[run_id] = sha(raw)
    for key in ('allocations_proposal', 'serial_launch_plan'):
        item = preparation[key]; bound(Path(item['path']), item['sha256'])

    def check_inputs():
        require(git(ROOT, 'rev-parse', 'main').decode().strip() == main, 'Current Main differs')
        ledger_raw = git(ROOT, 'show', main + ':' + LEDGER_PATH)
        require(sha(ledger_raw) == ledger_sha, 'Committed Main ledger differs')
        require(not SEEDS.intersection(typed_used_seeds(json.loads(ledger_raw))), 'Candidates already used in committed ledger')
        for path, pin in ((STUDY, STUDY_PIN), (RUNTIME, RUNTIME_PIN)):
            require(git(path, 'rev-parse', 'HEAD').decode().strip() == pin and not git(path, 'status', '--porcelain'), 'Exact clean source checkout required')
        for path, raw in reviewed.items(): require(safe_read(path) == raw, 'Reviewed input changed: ' + str(path))
        require(LOCK.resolve(strict=True) == LOCK and (LOCK.stat().st_dev, LOCK.stat().st_ino) == LOCK_IDENTITY, 'Existing lock identity differs')
        for slot in ORDER: require(not (PREP / 'runs' / run_ids[slot] / 'private').exists(), 'Private state appeared')
    check_inputs()
    intent = PREP / 'ROOT_ALLOCATION_INTENT.json'
    receipt_path = PREP / 'ROOT_REGISTRY_ALLOCATION.json'
    require(not intent.exists() and not receipt_path.exists(), 'Retained allocation attempt; no automatic retry')
    lock_fd = os.open(LOCK, os.O_RDONLY | os.O_NOFOLLOW)
    primary = None; effect = 'replace_not_attempted'
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        require(stat.S_ISREG(os.fstat(lock_fd).st_mode) and (os.fstat(lock_fd).st_dev, os.fstat(lock_fd).st_ino) == LOCK_IDENTITY, 'Opened lock differs')
        check_inputs()
        before = safe_read(REGISTRY); require(sha(before) == BEFORE_SHA, 'Registry CAS differs')
        registry = json.loads(before)
        require(len(registry['runs']) == 149 and type(registry['next_seed']) is int and registry['next_seed'] == 100001806, 'Registry count/cursor differs')
        require(not set(run_ids.values()).intersection(registry['runs']), 'Run already allocated')
        require(not SEEDS.intersection(typed_used_seeds(registry['runs'])), 'Candidates already allocated')
        after = copy.deepcopy(registry); now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        for slot in ORDER:
            run_id = run_ids[slot]; block, arm = slot.split('.')
            row = copy.deepcopy(proposal['runs'][run_id])
            row.update(learner_slot=slot, paired_panel_group=block,
                paired_run_ids=[run_ids[block + '.control'], run_ids[block + '.journal_instruction']],
                study_source_commit=STUDY_PIN, study_contract_sha256=spec['study_contract_sha256'],
                study_reservation_spec_sha256=SPEC_SHA, registry_reserved_at=now,
                allocator_sha256=sha(own_raw), allocation_prerequisites_sha256=args.prerequisites_sha256)
            after['runs'][run_id] = row
        after['next_seed'] = 100001818
        require(len(after['runs']) == 155 and all(after['runs'][key] == value for key, value in registry['runs'].items()), 'Existing records changed')
        require({key: value for key, value in registry.items() if key not in ('runs', 'next_seed')} == {key: value for key, value in after.items() if key not in ('runs', 'next_seed')}, 'Other Registry metadata changed')
        after_raw = encode(after)
        save_new(intent, encode({'schema': 'root-journal-v3-allocation-intent-v1', 'state': 'allocation-attempt-no-execution-authority',
            'at': now, 'spec_sha256': SPEC_SHA, 'prepared_sha256': PREP_SHA, 'registry_proposal_sha256': PROPOSAL_SHA,
            'before_sha256': BEFORE_SHA, 'intended_after_sha256': sha(after_raw), 'config_sha256_by_run': configs,
            'mutator_sha256': sha(own_raw), 'prerequisites_sha256': args.prerequisites_sha256, 'main_commit': main, 'ledger_sha256': ledger_sha}))
        sync_dir(PREP)
        check_inputs()
        effect = 'unknown_after_replace_attempt'
        atomic_registry_replace(REGISTRY, REGISTRY.with_name('run-registry.journal-v3-20261016.tmp'), BEFORE_SHA, after_raw)
        check_inputs()
        receipt = {'schema': 'root-journal-v3-registry-allocation-v1', 'state': 'registry-reserved-unused-main-commit-pending',
            'at': now, 'registry_before_sha256': BEFORE_SHA, 'registry_after_sha256': sha(after_raw),
            'runs_before': 149, 'runs_after': 155, 'next_seed_before': 100001806, 'next_seed_after': 100001818,
            'distinct_private_starts': 12, 'shared_within_pair_only': True, 'spec_sha256': SPEC_SHA, 'prepared_sha256': PREP_SHA,
            'config_sha256_by_run': configs, 'main_at_allocation': main, 'ledger_at_allocation_sha256': ledger_sha,
            'mutator_sha256': sha(own_raw), 'prerequisites_sha256': args.prerequisites_sha256,
            'models': 0, 'auth': 0, 'game_frames': 0, 'execution_authorized': False}
        save_new(receipt_path, encode(receipt)); sync_dir(PREP)
        require(safe_read(receipt_path) == encode(receipt), 'Allocation receipt readback differs')
        effect = 'allocation-confirmed-in-this-process'
    except BaseException as original:
        primary = original
        effect = getattr(original, 'allocation_effect_state', effect)
        original.add_note('Registry allocation state: ' + effect + '; retained intent forbids automatic retry')
        try: print(json.dumps({'allocation_effect_state': effect, 'error_class': type(original).__name__, 'automatic_retry': False}), file=sys.stderr)
        except BaseException as reporting: original.add_note('Additional failure-report error: ' + type(reporting).__name__)
        raise
    finally:
        cleanup_errors = []
        for close in (lambda: fcntl.flock(lock_fd, fcntl.LOCK_UN), lambda: os.close(lock_fd)):
            try: close()
            except BaseException as cleanup: cleanup_errors.append(cleanup)
        if cleanup_errors:
            if primary is not None:
                for error in cleanup_errors: primary.add_note('Additional lock cleanup: ' + type(error).__name__)
            else:
                error = cleanup_errors[0]
                error.allocation_effect_state = 'unknown_after_replace_attempt' if effect != 'replace_not_attempted' else effect
                error.add_note('Allocation may already be present; reconcile retained intent/receipt, no automatic retry')
                raise error
    try: print(json.dumps(receipt, sort_keys=True))
    except BaseException as reporting:
        reporting.allocation_effect_state = 'unknown_after_replace_attempt'
        reporting.add_note('Allocation may already be present; retained receipt is not an automatic retry permit')
        raise

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prerequisites', type=Path, required=True)
    parser.add_argument('--prerequisites-sha256', required=True)
    allocate(parser.parse_args())
