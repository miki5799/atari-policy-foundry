"""Prepare one static disabled capsule; never reserve or execute a learner."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

BASE = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
SOURCE = '5eef3127f96284290db908b9bace1c65a1573987'
FOUNDATION = '1d7cc0a46fd4dc71360074a54f5b4ebb71439ebc'
ROOT = BASE/'.local/jaxatari/sources'/SOURCE
DIAGNOSTIC = BASE/'.local/jaxatari/diagnostics/harness-kingkong-public-variation-20261015'
DESTINATION = DIAGNOSTIC/'input-export-01'
RUN_ID = 'harness-kingkong-public-variation-20261015'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def guard(event, args):
    if event == 'subprocess.Popen' and (not isinstance(args[1], list) or args[1][0] != 'git'):
        raise AssertionError('Only static Git metadata subprocesses allowed')
    if event.startswith('socket.'):
        raise AssertionError('No network in disabled export')
    if event == 'open' and isinstance(args[0], (str, bytes)):
        name = str(args[0])
        if name.endswith('/auth.json') or '/.codex/' in name or '/sessions/' in name:
            raise AssertionError('No authentication or session content reads')


def main():
    sys.addaudithook(guard)
    assert git('rev-parse', 'HEAD').decode().strip() == SOURCE
    assert not git('status', '--porcelain').strip() and not DESTINATION.exists()
    assert not (DIAGNOSTIC/'execution').exists()
    paths = git('ls-tree', '-r', '--name-only', FOUNDATION, 'research/jaxatari/scaffolds',
                'research/jaxatari/policy_process.py', 'research/jaxatari/policy_worker.py').decode().splitlines()
    assert len(paths) == 138
    closure = {}
    for relative in paths:
        expected = git('show', FOUNDATION+':'+relative)
        assert expected == git('show', SOURCE+':'+relative) == (ROOT/relative).read_bytes()
        closure[relative] = sha(expected)
    path = ROOT/'research/jaxatari/scaffolds/prepare.py'
    spec = importlib.util.spec_from_file_location('selected_disabled_prepare', path)
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    config = prepare.export('kingkong', DESTINATION, RUN_ID, learning_frames=24576,
                            safety_seconds=600, final_episode_frames=4096, final_episodes=1)
    original_config = (DESTINATION/'config.json').read_bytes()
    original_folds = json.loads(json.dumps(config['development_folds']))
    config.update(learner_auth_home=None, private_dir=str(DIAGNOSTIC/'execution/broker-private'),
                  evaluation_seeds=[], status='draft-disabled-unreserved')
    (DESTINATION/'config.json').write_text(json.dumps(config, indent=2)+'\n')
    prepare.validate_resources(config)
    expected_folds = json.loads((ROOT/'research/jaxatari/scaffolds/games/kingkong/EXPERIMENT.json').read_bytes())['development_folds']
    assert config['development_folds'] == original_folds == expected_folds
    assert config['learner_started'] is False and config['reservation_path'] is None
    assert not (DIAGNOSTIC/'execution').exists() and not (DESTINATION/'private').exists()
    names = set(p.name for p in (DESTINATION/'capsule').iterdir())
    assert names == set(prepare.PUBLIC_FILES) and len(names) == 6
    public = {name: sha((DESTINATION/'capsule'/name).read_bytes()) for name in sorted(names)}
    manifest_raw = (DESTINATION/'capsule-manifest.json').read_bytes()
    assert json.loads(manifest_raw) == public
    forbidden_modules = ('jax', 'jaxlib', 'jaxatari', 'broker', 'runtime', 'supervisor')
    assert not any(name.split('.')[0] in forbidden_modules for name in sys.modules)
    assert git('rev-parse', 'HEAD').decode().strip() == SOURCE and not git('status', '--porcelain').strip()
    assert all(sha((ROOT/relative).read_bytes()) == value for relative,value in closure.items())
    record = {
        'schema': 'kingkong-disabled-static-capsule-review-v1', 'status': 'draft-exported-not-authorized',
        'source_commit': SOURCE, 'foundation_commit': FOUNDATION, 'foundation_file_count': 138,
        'foundation_actual_git_bytehashes': closure, 'prepare_sha256': sha(path.read_bytes()),
        'probe_driver_sha256': sha(Path(__file__).read_bytes()), 'output': str(DESTINATION),
        'game': 'kingkong', 'run_id': RUN_ID, 'native_frame_budget': 24576, 'learning_seconds': 600,
        'final_episode_native_frames': 4096, 'final_panel_size': 1, 'evaluation_max_decisions': 1024,
        'public_files': public, 'capsule_manifest_sha256': sha(manifest_raw),
        'canonical_export_config_sha256_before_coordinator_draft_edits': sha(original_config),
        'draft_config_sha256': sha((DESTINATION/'config.json').read_bytes()),
        'coordinator_draft_edits': ['learner_auth_home=null', 'private_dir=absent diagnostic execution/broker-private',
                                    'evaluation_seeds=[]', 'status=draft-disabled-unreserved'],
        'default_development_folds_unchanged': True, 'default_development_folds': original_folds,
        'development_folds_scope': 'Disabled placeholders, not seed bindings or authority; Root must finalize before execution.',
        'evaluation_seeds': [], 'learner_auth_home': None, 'reservation_path': None,
        'private_dir': config['private_dir'], 'execution_root_exists': False, 'private_dir_exists': False,
        'post_source_clean': True, 'post_foundation_bytes_unchanged': True,
        'actual_export_calls': 1, 'workers': 0, 'supervisor_launches': 0, 'cli_launches': 0,
        'runtime_imports': 0, 'native_game_frames': 0, 'native_resets': 0, 'provider_requests': 0,
        'authentication_imported': False, 'reservations_created': 0, 'binding_created': False,
        'execution_authorized': False,
        'limits': ['Config/manifest remain draft inputs before Root finalization.',
                   'No independent learner, final panel, runtime qualification or performance claim.',
                   'Static six-file export is exact Foundation context; no historical policy or findings added.'],
    }
    (DESTINATION/'EXPORT_REVIEW.json').write_text(json.dumps(record, indent=2, sort_keys=True)+'\n')
    print(json.dumps({key:record[key] for key in ['status','output','capsule_manifest_sha256','draft_config_sha256']}))


if __name__ == '__main__':
    main()
