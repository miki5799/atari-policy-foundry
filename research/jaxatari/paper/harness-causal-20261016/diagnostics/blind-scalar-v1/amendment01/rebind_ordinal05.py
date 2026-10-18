"""One authorized Ord5 replacement rebind; no new seeds or learner launches."""
import copy
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SPEC = importlib.util.spec_from_file_location('original_allocator', BASE/'reservation01/allocate_replication.py')
original = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(original)
u = original.utility
sha, encode, require, read = u.sha, u.encode, u.require, u.safe_read
PLAN_SHA = '9896e35f3564c179ba04d7794dceda800944695e3eeb0bcfb7da881940b53754'
AMEND_SHA = '69c373f381d36513109084466d546c3d4d20c296ad64c3c596d013fd73a872cb'
OUTPUT = HERE/'effect'


def preview():
    require(original.source_state() == (original.COMMIT, ''), 'frozen source changed')
    reviewed = {}
    def pin(path, expected=None):
        path = Path(path); raw = read(path)
        require(expected is None or sha(raw) == expected, 'pin changed: '+str(path))
        reviewed[path] = raw
        return raw
    plan = json.loads(pin(HERE/'REBIND_INPUT.json', PLAN_SHA))
    amendment = json.loads(pin(HERE/'AMENDMENT.json', AMEND_SHA))
    approval = json.loads(pin(HERE/'ROOT_RESERVATION_AUTHORIZATION.json'))
    require(approval['authorizes'] == 'exact one-row rebind reservation; no new seeds or learner start'
            and approval['amendment_sha256'] == AMEND_SHA and approval['rebind_input_sha256'] == PLAN_SHA
            and approval['source_commit'] == original.COMMIT, 'authorization differs')
    for name, expected in json.loads(pin(BASE/'proposal01/SCIENTIFIC_PLAN.json', original.SCIENCE_SHA))['source']['files'].items():
        pin(original.SOURCE/name, expected)
    pin(Path(__file__))
    registry_path = Path(plan['registry_file'])
    require(registry_path == u.authoritative_registry(), 'canonical registry required')
    registry = json.loads(pin(registry_path, plan['registry_before_sha256']))
    require(len(registry['runs']) == 199 and registry['next_seed'] == 100002009, 'registry before state differs')
    pin(plan['main_ledger_file'], plan['main_ledger_sha256_before'])
    oldcfg = json.loads(pin(plan['original_config_file'], plan['original_config_sha256']))
    pin(plan['original_receipt_file'], plan['original_receipt_sha256'])
    failure = json.loads(pin(plan['failure_file'], plan['failure_sha256']))
    require(failure['terminal']['total_native_frames'] == 0
            and failure['accounting']['evaluation_records'] == 0
            and failure['accounting']['checkpoint_summary']['jobs'] == []
            and not failure['terminal']['held_finish_present'], 'original zero-game failure evidence differs')
    new_id, old_id = plan['new_run_id'], plan['original_run_id']
    require(new_id not in registry['runs'] and old_id in registry['runs'], 'run identity already assigned')
    replacement = amendment['replacement']; partner = replacement['shared_pair_with']
    require(partner in registry['runs'], 'original scalar partner missing')
    seeds = list(range(100001969,100001979))
    require(plan['new_seed_ids'] == [] and plan['rebound_private_start_ids'] == seeds
            and amendment['resources']['max_native_process_starts_all_attempts'] == 13
            and amendment['resources']['total_game_frame_cap'] == 6000000, 'bounded amendment changed')
    original.prior.collision_check({k:v for k,v in registry['runs'].items() if k not in {old_id,partner}}, set(seeds))
    for run_id in [old_id,partner]:
        require(registry['runs'][run_id]['all_reserved_seeds'] == seeds, 'pair3 roster differs')
    for item in plan['other_remaining_configs_unchanged']:
        pin(item['config_file'], item['config_sha256']); pin(item['receipt_file'], item['receipt_sha256'])
        require(not (Path(item['config_file']).parent/'private').exists(), 'remaining target was started')
    cp = Path(plan['new_config_file']); root = cp.parent
    require(root == Path(plan['new_run_root']) and set(p.name for p in root.iterdir()) == {'config.json','capsule-manifest.json','capsule'}
            and not (root/'private').exists(), 'replacement is not unused')
    before = pin(cp, plan['new_config_before_sha256']); cfg = json.loads(before)
    require(cfg['run_id'] == new_id and cfg['information_contract']['arm'] == 'blind'
            and cfg['model'] == 'gpt-6.1-sol' and cfg['reasoning_effort'] == 'xhigh'
            and cfg['development_folds'] == oldcfg['development_folds']
            and cfg['evaluation_seeds'] == oldcfg['evaluation_seeds'], 'replacement contract differs')
    manifest = json.loads(pin(root/'capsule-manifest.json', plan['replacement_capsule_manifest_sha256']))
    require(manifest == plan['replacement_capsule_files'] == replacement['capsule_files'], 'public manifest differs')
    require(set(p.name for p in (root/'capsule').iterdir()) == set(manifest), 'capsule contains extra files')
    for name, expected in manifest.items(): pin(root/'capsule'/name, expected)
    cfg.update(status='reserved-ready', allocation_status='reserved-unused', learner_runtime_identity=oldcfg['learner_runtime_identity'],
        shared_registry_path=str(registry_path), reservation_path=str(root/'reservation.json'),
        allocation_plan_sha256=PLAN_SHA, study_amendment_sha256=AMEND_SHA, replaces_failed_run_id=old_id)
    prepare = u.selected_prepare(); prepare.validate_resources(cfg)
    require(prepare.contract_metadata(cfg) == prepare.contract_metadata(oldcfg), 'runtime/resource/information metadata changed')
    after_config = encode(cfg); receipt_path = OUTPUT/(new_id+'-allocation.json')
    receipt = {'schema_version':1,'status':'reserved-unused','reservation_id':'blind-scalar-rebind-'+PLAN_SHA,
        'pair':3,'arm':'blind','run_id':new_id,'study_plan_sha256':original.SCIENCE_SHA,
        'study_amendment_sha256':AMEND_SHA,'allocation_plan_sha256':PLAN_SHA,'source_commit':original.COMMIT,
        'model':'gpt-6.1-sol','reasoning_effort':'xhigh','development_folds':cfg['development_folds'],
        'evaluation_seeds':cfg['evaluation_seeds'],'all_reserved_seeds':seeds,'shared_pair_run_ids':[new_id,partner],
        'replaces_failed_run_id':old_id,'original_receipt_sha256':plan['original_receipt_sha256'],
        'original_failure_sha256':plan['failure_sha256'],'config_file':str(cp),'config_sha256':sha(after_config),
        'native_config_reservation_file':str(root/'reservation.json'),'config_before_sha256':sha(before),
        'registry_before_sha256':sha(reviewed[registry_path]),'new_seed_ids':[],'scope':'explicit reuse of unexecuted Pair3 reservation; no learner/game launch'}
    after = copy.deepcopy(registry)
    row = copy.deepcopy(registry['runs'][old_id])
    row.update(path=str(root), config_sha256=sha(after_config), reservation_file=str(receipt_path),
        reservation_sha256=sha(encode(receipt)), shared_information_pair=[new_id,partner],
        allocation_plan_sha256=PLAN_SHA, study_amendment_sha256=AMEND_SHA, replaces_failed_run_id=old_id)
    after['runs'][new_id] = row
    require(len(after['runs']) == 200 and after['next_seed'] == 100002009
            and all(encode(after['runs'][key]) == encode(value) for key,value in registry['runs'].items()), 'old rows/cursor changed')
    lock = Path(plan['lock_file'])
    require([lock.stat().st_dev, lock.stat().st_ino] == plan['lock_identity'], 'lock identity changed')
    require(OUTPUT.is_dir() and not any(OUTPUT.iterdir()), 'prior effect/intent: no retry')
    public = {'status':'read-only-validated','source_commit':original.COMMIT,'study_amendment_sha256':AMEND_SHA,
        'rebind_input_sha256':PLAN_SHA,'transaction_source_sha256':sha(reviewed[Path(__file__)]),
        'registry_before_sha256':sha(reviewed[registry_path]),'registry_after_sha256':sha(encode(after)),
        'registry_rows_before':199,'registry_rows_after':200,'cursor_before':100002009,'cursor_after':100002009,
        'all199_previous_rows_unchanged':True,'new_seed_ids':[],'rebound_private_starts':seeds,'new_run_id':new_id,
        'config_file':str(cp),'config_before_sha256':sha(before),'config_reserved_sha256':sha(after_config),
        'receipt_file':str(receipt_path),'receipt_sha256':sha(encode(receipt)),'six_public_files_byteidentical_to_original':True,
        'learner_starts':0,'game_frames':0,'auth_reads':0}
    return public, reviewed, plan, after, cp, after_config, receipt_path, receipt


def execute(expected_preview_sha):
    public, reviewed, plan, after, cp, config, receipt_path, receipt = preview()
    preview_raw = read(HERE/'PREVIEW.json')
    require(sha(preview_raw) == expected_preview_sha and json.loads(preview_raw) == public, 'approved preview changed')
    fd = os.open(plan['lock_file'],os.O_RDONLY|os.O_NOFOLLOW)
    effect = 'replace_not_attempted'
    try:
        fcntl.flock(fd,fcntl.LOCK_EX)
        require([os.fstat(fd).st_dev,os.fstat(fd).st_ino] == plan['lock_identity'], 'opened lock changed')
        require(original.source_state() == (original.COMMIT,''), 'source changed under lock')
        for path,raw in reviewed.items(): require(read(path) == raw,'CAS changed: '+str(path))
        require(not any(OUTPUT.iterdir()) and not (cp.parent/'private').exists()
                and not (cp.parent/'reservation.json').exists(), 'prior intent or used target')
        u.save_new(OUTPUT/'INTENT.json',encode({'preview':public,'preview_sha256':expected_preview_sha,
            'authorization_file':str(HERE/'ROOT_RESERVATION_AUTHORIZATION.json'),
            'authorization_sha256':sha(reviewed[HERE/'ROOT_RESERVATION_AUTHORIZATION.json']),
            'scope':'one explicit reserved-panel rebind only; ambiguous mutation is never retried'}));u.sync_dir(OUTPUT)
        registry_path = Path(plan['registry_file']);u.save_new(OUTPUT/'registry-before.json',reviewed[registry_path])
        u.save_new(OUTPUT/'config-before.json',reviewed[cp])
        effect = 'unknown_after_replace_attempt'
        u.atomic_replace(registry_path,registry_path.with_name('run-registry.ordinal05-rebind.tmp'),public['registry_before_sha256'],encode(after))
        u.save_new(cp.parent/'reservation.json',config)
        u.atomic_replace(cp,cp.with_name('config.ordinal05-rebind.tmp'),sha(reviewed[cp]),config)
        u.save_new(receipt_path,encode(receipt))
        require(read(registry_path) == encode(after) and read(cp) == config
                and read(cp.parent/'reservation.json') == config and read(receipt_path) == encode(receipt), 'readback mismatch')
        readback = {**public,'status':'reserved-unused','effect':'verified_one_row_rebind_and_config_receipt','preview_sha256':expected_preview_sha}
        u.save_new(OUTPUT/'READBACK.json',encode(readback));u.sync_dir(OUTPUT)
        return readback
    except BaseException as error:
        error.add_note('Rebind effect: '+effect+'; preserve ambiguity, no retry')
        raise
    finally:
        fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--execute',action='store_true');parser.add_argument('--preview-sha256');args=parser.parse_args()
    print(encode(execute(args.preview_sha256) if args.execute else preview()[0]).decode(),end='')
