"""One fixed six-pair reservation; default read-only, never launches."""
import argparse
import copy
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PROPOSAL = BASE / 'proposal01'
SOURCE = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/paper-blind-scalar-20261018')
COMMIT = '441b67431bd9b4a7e9b0e1ca7599f4551e5bdac7'
SCIENCE_SHA = '2bd35607d5faeaae624ab9cf8b0e4595722353abbd5c9f4315ed2107f52d5dfc'
ALLOCATION_SHA = '3bcd66a543b7abaf027f19ad2a998781f73a31f745c1c8942fd9549b2b54a28f'
ORDER_SHA = '495efbc44514a3e60c498f1a90b4671511b4dc65747a262e93154ce3f0af42c7'
OUTPUT = HERE / 'effect'
PRIOR = BASE.parent / 'paper-info-ablation-v1-20261018/reservation01/allocate_pair.py'
spec = importlib.util.spec_from_file_location('existing_information_pair_allocation', PRIOR)
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
utility = prior.utility
utility.HERE = SOURCE / 'research/jaxatari/studies/feedback-pilot-v1'
utility.SCAFFOLDS = SOURCE / 'research/jaxatari/scaffolds'
utility.ROOT = SOURCE
sys.path.insert(0, str(utility.HERE))
require, sha, encode = utility.require, utility.sha, utility.encode
safe_read, save_new = utility.safe_read, utility.save_new
atomic_replace, sync_dir = utility.atomic_replace, utility.sync_dir


def source_state():
    def git(*args):
        return subprocess.check_output(['git', '-C', str(SOURCE), *args], text=True).strip()
    return git('rev-parse', 'HEAD'), git('status', '--porcelain')


def preview():
    require(source_state() == (COMMIT, ''), 'clean frozen source required')
    reviewed = {}
    def read(path, expected=None):
        path = Path(path)
        raw = safe_read(path)
        require(expected is None or sha(raw) == expected, 'input SHA changed: ' + str(path))
        reviewed[path] = raw
        return raw
    science = json.loads(read(PROPOSAL / 'SCIENTIFIC_PLAN.json', SCIENCE_SHA))
    allocation = json.loads(read(PROPOSAL / 'ALLOCATION_PROPOSAL.json', ALLOCATION_SHA))
    order = json.loads(read(PROPOSAL / 'ORDER.json', ORDER_SHA))
    require(allocation['study_plan_sha256'] == SCIENCE_SHA and allocation['source_commit'] == COMMIT
            and science['source']['commit'] == COMMIT and science['order_record_sha256'] == ORDER_SHA,
            'accepted pins differ')
    sequence = order['serial_run_order']
    require(sequence == science['learning_run_order'] and len(sequence) == 12
            and order['first_arms_by_pair'] == ['scalar', 'blind', 'blind', 'blind', 'scalar', 'scalar'],
            'fixed accepted order changed')
    for name, expected in science['source']['files'].items(): read(SOURCE / name, expected)
    read(SOURCE / 'research/jaxatari/studies/feedback-pilot-v1/regime_bridge.py')
    read(PRIOR, '6c785ce758c42aadbcc9d4b2129192f5390816c55af7465702bd5f815e3b0487')
    read(Path(__file__))
    registry_path = Path(allocation['registry_file'])
    require(registry_path == utility.authoritative_registry(), 'canonical registry only')
    registry = json.loads(read(registry_path, allocation['registry_sha256_before']))
    require(len(registry['runs']) == 187 and registry['next_seed'] == 100001949,
            '187-row/cursor1949 before-state changed')
    private = list(range(100001949, 100002009))
    require(allocation['new_private_starts'] == private and allocation['cursor_after_proposed'] == 100002009
            and allocation['registry_rows_after_proposed'] == 199, 'exact60start/12row proposal required')
    prior.collision_check(registry['runs'], set(private))
    for reference in allocation['freshness_files']:
        prior.collision_check(json.loads(read(reference['path'], reference['sha256'])), set(private))
    lock = Path(allocation['lock_file'])
    require(stat.S_ISREG(lock.lstat().st_mode) and [lock.stat().st_dev, lock.stat().st_ino] == allocation['lock_identity'],
            'existing lock identity changed')
    require(OUTPUT.is_dir() and OUTPUT.resolve() == OUTPUT and OUTPUT.stat().st_mode & 0o777 == 0o700
            and not any(OUTPUT.iterdir()), 'exclusive empty effect output; never retry an intent')
    import generation_runner
    native = generation_runner.build_native_plan(str(HERE / 'identity-only-not-created'), '/NOT_READ/auth.json')
    context = native['cli']
    identity = {'cli_version': context['version_from_qualification_not_invoked'],
                'cli_path': context['path'], 'cli_sha256': context['sha256'], 'model': 'gpt-6.1-sol',
                'model_catalog_sha256': native['catalog_sha256'],
                'qualification_sha256': sha(generation_runner.native.learner_context.QUALIFICATION.read_bytes())}
    require(identity['cli_sha256'] == science['runtime']['cli_sha256']
            and identity['model_catalog_sha256'] == science['runtime']['catalog_sha256'], 'native identity changed')
    prepare = utility.selected_prepare()
    from folds import normalize_folds, all_development_seeds
    ids = [item['run_id'] for item in sequence]
    require(len(set(ids)) == 12 and all(run_id not in registry['runs'] for run_id in ids), 'run IDs already used')
    require(len(allocation['rows']) == len(science['exports']) == 12, 'exact12 rows/exports')
    rows = {row['run_id']: row for row in allocation['rows']}
    exports = {item['run_id']: item for item in science['exports']}
    require(set(rows) == set(exports) == set(ids), 'row/export assignment changed')
    after = copy.deepcopy(registry)
    configs, receipts = {}, {}
    for index, entry in enumerate(sequence):
        pair = index // 2 + 1
        expected_private = private[10*(pair-1):10*pair]
        folds = {'exploration': [0, 1], 'validation-a': [expected_private[:4]], 'validation-b': [expected_private[4:8]]}
        finals = expected_private[8:]
        pair_ids = ids[2*(pair-1):2*pair]
        require(entry['pair'] == pair and entry['position_within_pair'] == index % 2 + 1,
                'pair/position mismatch')
        require({sequence[2*(pair-1)]['arm'], sequence[2*(pair-1)+1]['arm']} == {'scalar', 'blind'},
                'each pair needs both fixed arms')
        run_id, arm = entry['run_id'], entry['arm']
        row, exported = rows[run_id], exports[run_id]
        require(all(row[key] == exported[key] == entry[key] for key in entry), 'row/export/order changed')
        require(row['config_sha256_before'] == exported['config_sha256'], 'config proposal hash differs')
        config_path = Path(row['config_file'])
        config = json.loads(read(config_path, row['config_sha256_before']))
        root, capsule = Path(row['run_root']), Path(config['capsule_dir'])
        require(root == config_path.parent and capsule == root / 'capsule'
                and set(path.name for path in root.iterdir()) == {'config.json', 'capsule-manifest.json', 'capsule'}
                and not Path(config['private_dir']).exists(), 'used run target')
        require(config['status'] == 'prepared-not-launched' and config['reservation_path'] is None
                and config['allocation_status'] == 'proposed-not-reserved', 'not unused proposal')
        require(config['development_folds'] == row['development_folds'] == folds
                and row['all_reserved_seeds'] == expected_private
                and config['evaluation_seeds'] == row['evaluation_seeds'] == finals, 'exact pair role rosters required')
        require(config['model'] == 'gpt-6.1-sol' and config['reasoning_effort'] == 'xhigh'
                and config['source_commit'] == COMMIT and config['evaluation_episode_timeout_seconds'] == 600,
                'model/source/final timeout changed')
        require(config['information_contract']['arm'] == arm
                and config['information_contract_sha256'] == row['information_contract_sha256'], 'arm binding changed')
        normalize_folds(folds)
        require(not set(finals).intersection(all_development_seeds(folds)), 'F2 outside development')
        prepare.validate_resources(config)
        manifest = json.loads(read(root / 'capsule-manifest.json', exported['capsule_manifest_sha256']))
        require(manifest == exported['capsule_files'] and set(path.name for path in capsule.iterdir()) == set(prepare.PUBLIC_FILES),
                'fresh six-file capsule required')
        for name, expected in manifest.items(): read(capsule / name, expected)
        config.update(status='reserved-ready', allocation_status='reserved-unused', learner_runtime_identity=identity,
            shared_registry_path=str(registry_path), reservation_path=str(root / 'reservation.json'),
            study_plan_sha256=SCIENCE_SHA, allocation_plan_sha256=ALLOCATION_SHA)
        config_after = encode(config)
        configs[run_id] = {'path': config_path, 'before': reviewed[config_path], 'after': config_after}
        receipt_path = OUTPUT / (run_id + '-allocation.json')
        receipt = {'schema_version': 1, 'status': 'reserved-unused',
            'reservation_id': 'blind-scalar-' + ALLOCATION_SHA,
            'pair': pair, 'arm': arm, 'run_id': run_id, 'study_plan_sha256': SCIENCE_SHA,
            'allocation_plan_sha256': ALLOCATION_SHA, 'source_commit': COMMIT,
            'model': 'gpt-6.1-sol', 'reasoning_effort': 'xhigh', 'development_folds': folds,
            'evaluation_seeds': finals, 'all_reserved_seeds': expected_private, 'shared_pair_run_ids': pair_ids,
            'config_file': str(config_path), 'config_sha256': sha(config_after),
            'native_config_reservation_file': str(root / 'reservation.json'),
            'config_before_sha256': sha(reviewed[config_path]), 'registry_before_sha256': sha(reviewed[registry_path]),
            'learning_run_order': sequence, 'scope': 'allocation only; zero learner/game starts'}
        receipts[run_id] = receipt
        after['runs'][run_id] = dict(path=str(root), game='kingkong', evaluation_seeds=finals,
            development_folds=folds, all_reserved_seeds=expected_private, **prepare.contract_metadata(config),
            source_commit=COMMIT, status='prepared', model='gpt-6.1-sol', reasoning_effort='xhigh',
            study_plan_sha256=SCIENCE_SHA, shared_information_pair=pair_ids, allocation_plan_sha256=ALLOCATION_SHA,
            reservation_file=str(receipt_path), reservation_sha256=sha(encode(receipt)), config_sha256=sha(config_after))
    after['next_seed'] = 100002009
    require(len(after['runs']) == 199 and all(encode(after['runs'][key]) == encode(value)
            for key, value in registry['runs'].items()), 'old187rows changed or wrong row increment')
    public = {'status': 'read-only-validated', 'source_commit': COMMIT, 'scientific_plan_sha256': SCIENCE_SHA,
        'allocation_plan_sha256': ALLOCATION_SHA, 'order_sha256': ORDER_SHA,
        'transaction_source_sha256': sha(reviewed[Path(__file__)]),
        'registry_before_sha256': sha(reviewed[registry_path]), 'registry_after_sha256': sha(encode(after)),
        'registry_rows_before': 187, 'registry_rows_after': 199, 'cursor_before': 100001949, 'cursor_after': 100002009,
        'distinct_new_private_starts': 60, 'all_new_private_starts': private, 'old187_rows_preserved': True,
        'learning_run_order': sequence, 'configs': {key: {'file': str(item['path']),
            'before_sha256': sha(item['before']), 'reserved_sha256': sha(item['after'])} for key, item in configs.items()},
        'receipts': {key: {'file': str(OUTPUT / (key + '-allocation.json')), 'sha256': sha(encode(value))}
            for key, value in receipts.items()}, 'qualified_identity_metadata_only': identity,
        'auth_reads': 0, 'learner_starts': 0, 'game_frames': 0}
    return public, reviewed, configs, receipts, after, lock, allocation


def execute(approved_preview_sha256, approval_path):
    public, reviewed, configs, receipts, after, lock, allocation = preview()
    approval_raw = safe_read(approval_path)
    approval = json.loads(approval_raw)
    require(approval['allocation_plan_sha256'] == ALLOCATION_SHA and approval['scientific_plan_sha256'] == SCIENCE_SHA
            and approval['source_commit'] == COMMIT
            and approval['authorizes'] == 'exact sixty-start twelve-row reservation only', 'external Root authorization differs')
    preview_raw = safe_read(HERE / 'PREVIEW.json')
    require(sha(preview_raw) == approved_preview_sha256 and json.loads(preview_raw) == public,
            'read-only preview differs; stop without new assignment')
    registry_path = Path(allocation['registry_file'])
    fd = os.open(lock, os.O_RDONLY | os.O_NOFOLLOW)
    effect = 'replace_not_attempted'
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        require([os.fstat(fd).st_dev, os.fstat(fd).st_ino] == allocation['lock_identity'], 'opened lock changed')
        require(source_state() == (COMMIT, ''), 'source changed under lock')
        require(not any(OUTPUT.iterdir()), 'prior effect/intent; do not retry')
        require(safe_read(approval_path) == approval_raw, 'external authorization changed')
        for path, raw in reviewed.items(): require(safe_read(path) == raw, 'CAS input changed: ' + str(path))
        for item in configs.values():
            require(not (item['path'].parent / 'private').exists()
                    and not (item['path'].parent / 'reservation.json').exists(), 'used target under lock')
        intent = {'preview': public, 'preview_sha256': approved_preview_sha256,
            'approval_file': str(approval_path), 'approval_sha256': sha(approval_raw),
            'scope': 'allocation only; no execution authorization; preserve ambiguity without retry'}
        save_new(OUTPUT / 'INTENT.json', encode(intent)); sync_dir(OUTPUT)
        save_new(OUTPUT / 'registry-before.json', reviewed[registry_path])
        for key, item in configs.items(): save_new(OUTPUT / (key + '-config-before.json'), item['before'])
        effect = 'unknown_after_replace_attempt'
        atomic_replace(registry_path, registry_path.with_name('run-registry.blind-scalar-' + ALLOCATION_SHA + '.tmp'),
                       public['registry_before_sha256'], encode(after))
        for key, item in configs.items():
            save_new(item['path'].parent / 'reservation.json', item['after'])
            atomic_replace(item['path'], item['path'].with_name('config.information.tmp'), sha(item['before']), item['after'])
            save_new(OUTPUT / (key + '-allocation.json'), encode(receipts[key]))
        require(sha(safe_read(registry_path)) == public['registry_after_sha256']
                and json.loads(safe_read(registry_path)) == after, 'registry readback mismatch')
        for key, item in configs.items():
            require(safe_read(item['path']) == item['after']
                    and safe_read(item['path'].parent / 'reservation.json') == item['after']
                    and safe_read(OUTPUT / (key + '-allocation.json')) == encode(receipts[key]), 'config/receipt readback mismatch')
        readback = {**public, 'status': 'reserved-unused', 'effect': 'verified_registry_and_configs_and_receipts',
            'approval_file': str(approval_path), 'approval_sha256': sha(approval_raw),
            'registry_before_file': str(OUTPUT / 'registry-before.json')}
        save_new(OUTPUT / 'READBACK.json', encode(readback)); sync_dir(OUTPUT)
        return readback
    except BaseException as error:
        error.add_note('Allocation effect: ' + effect + '; preserve evidence, no retry or reassignment')
        raise
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN); os.close(fd)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--preview-sha256')
    parser.add_argument('--approval-file', type=Path)
    args = parser.parse_args()
    result = execute(args.preview_sha256, args.approval_file) if args.execute else preview()[0]
    print(encode(result).decode(), end='')
