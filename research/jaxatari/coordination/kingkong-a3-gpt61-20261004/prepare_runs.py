"""Prepare one user-authorised fresh King Kong A3 learner; never launch or retry here."""
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
MAIN = HERE.parents[3]
REPO = Path(subprocess.check_output(['git', '-C', str(MAIN), 'rev-parse', '--git-common-dir'], text=True).strip()).resolve().parent
SOURCE = REPO / '.local/jaxatari/worktrees/jaxatari-baseline-A3'
SHARED = REPO / '.local/jaxatari'
PYTHON = SHARED / 'venv/bin/python'
OLD = HERE.parent / 'kingkong-a2-gpt61-20261002'
LEDGER_KEY = 'kingkong_a3_gpt61_20261004'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n')

def seed_values(value, inherited=False):
    if isinstance(value, dict):
        result = set()
        for key, item in value.items():
            if key == 'next_seed':
                continue  # Allocation cursor is not a reservation or consumed seed.
            result |= seed_values(item, inherited or 'seed' in key.lower())
        return result
    if isinstance(value, list):
        result = set()
        for item in value:
            result |= seed_values(item, inherited)
        return result
    return {value} if inherited and type(value) is int and value >= 100000000 else set()

def main():
    assert not (HERE / 'launches.json').exists(), 'Preparation already recorded; no retry'
    registry = json.loads((SHARED / 'run-registry.json').read_text())
    proposed = set(range(registry['next_seed'], registry['next_seed'] + 20))
    seen, checked, errors = set(), [], []
    paths = {SHARED / 'run-registry.json', MAIN / 'consolidation/CONSUMED_PANELS.json'}
    prior = json.loads((HERE.parent / 'a3-three-games-20261002/freshness.json').read_text())
    paths |= {Path(p) for p in prior['checked_paths'] if p.startswith('/')}
    names = {'config.json', 'reservation.json', 'run-config.json', 'result.json', 'panels.json', 'held_out_panel.json', 'search_panel.json'}
    for directory, folders, files in os.walk(SHARED):
        folders[:] = [f for f in folders if f not in {'.git', 'venv', 'upstream', 'sources', 'data', 'capsule', '.python-bin', 'frozen'}]
        paths |= {Path(directory) / f for f in files if f in names}
    for path in sorted(paths):
        if not path.is_file():
            errors.append({'path': str(path), 'error': 'retained path absent'})
            continue
        try:
            seen |= seed_values(json.loads(path.read_text()))
            checked.append(str(path))
        except (OSError, ValueError) as exc:
            errors.append({'path': str(path), 'error': str(exc)})
    for branch in ['main', 'jaxatari-baseline-A3', 'jaxatari-baseline-A2', 'seaquest-v4.1.2', 'frostbite-v4.1.2', 'mspacman-v4', 'kingkong-v4', 'kingkong-v4.1.2-20261002']:
        label = branch + ':consolidation/CONSUMED_PANELS.json'
        result = subprocess.run(['git', '-C', str(REPO), 'show', label], capture_output=True, text=True)
        if result.returncode == 0:
            seen |= seed_values(json.loads(result.stdout))
            checked.append(label)
        else:
            errors.append({'path': label, 'error': 'branch has no ledger'})
    overlap = sorted(seen & proposed)
    write(HERE / 'freshness.json', {'at': dt.datetime.now(dt.timezone.utc).isoformat(), 'metadata_files_checked': len(checked), 'checked_paths': checked, 'proposed_seeds': sorted(proposed), 'matching_seed_fields': overlap, 'unavailable_records': errors, 'limitation': 'Canonical main ledger, branch ledgers, retained local and source-repository metadata checked. Shared namespace reservations remain exclusive; unrecorded external use cannot be excluded.'})
    assert not overlap, 'Proposed final panel already appears in retained seed fields'
    spec = importlib.util.spec_from_file_location('fresh_a3_prepare', SOURCE / 'research/jaxatari/scaffolds/prepare.py')
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    for name in ['run_once.py', 'token_usage.py']:
        shutil.copyfile(OLD / name, HERE / name)
    dispatch = (OLD / 'dispatch.py').read_text().replace('kingkong_a2_gpt61_20261002', LEDGER_KEY).replace('pinned A2 inputs', 'pinned A3 inputs')
    (HERE / 'dispatch.py').write_text(dispatch)
    records = []
    for game in ['kingkong']:
        rid = f'jaxatari-{game}-a3-sol61-xhigh-20261004-01'
        root = SHARED / 'runs' / rid
        prepared = prepare.start(game, root, rid, launch=False)
        config = json.loads((root / 'config.json').read_text())
        assert set(config['evaluation_seeds']) <= proposed and not (set(config['evaluation_seeds']) & seen)
        # Model/effort are run configuration, not game instructions or runtime edits.
        config.update(model='gpt-6.1-sol', reasoning_effort='xhigh')
        for name in ['config.json', 'reservation.json']:
            write(root / name, config)
        with (SHARED / 'run-registry.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            register = json.loads((SHARED / 'run-registry.json').read_text())
            register['runs'][rid]['config_sha256'] = sha(root / 'config.json')
            write(SHARED / 'run-registry.json', register)
        prepared.update(model=config['model'], reasoning_effort=config['reasoning_effort'])
        write(root / 'prepared.json', prepared)
        assert config['sticky_probability'] == 0 and config['action_repeat'] == 4 and config['startup_noop_frames'] == 0
        assert config['learning_seconds'] == 7200 and config['native_frame_budget'] == 1000000
        assert sorted(p.name for p in (root / 'capsule').iterdir()) == sorted(prepare.PUBLIC_FILES)
        for name in ['run_once.py', 'token_usage.py']:
            shutil.copyfile(HERE / name, root / name)
        record = prepared | {'root': str(root), 'learning_seconds': 7200, 'native_frame_budget': 1000000, 'codex_executable': config['codex_executable'], 'scaffold_version': config['scaffold_version'], 'config_sha256': sha(root / 'config.json'), 'capsule_files': sorted(prepare.PUBLIC_FILES), 'launchd_label': 'local.jaxatari.' + rid, 'state_at_record': 'reserved-not-launched'}
        manifest = root / 'launch-manifest.json'
        write(manifest, [record])
        plist = {'Label': record['launchd_label'], 'ProgramArguments': [str(PYTHON), str(root / 'run_once.py'), '--config', str(root / 'config.json'), '--source', prepared['source'], '--tokens', str(root / 'token_usage.py'), '--manifest', str(manifest), '--report', str(root / 'token-usage.json')], 'WorkingDirectory': prepared['source'], 'EnvironmentVariables': {'PATH': '/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin', 'PYTHONDONTWRITEBYTECODE': '1'}, 'RunAtLoad': True, 'KeepAlive': False, 'AbandonProcessGroup': False, 'StandardOutPath': str(root / 'launchd.log'), 'StandardErrorPath': str(root / 'launchd.log')}
        launcher = root / 'launcher.plist'
        launcher.write_bytes(plistlib.dumps(plist))
        record.update(launcher_plist=str(launcher), launcher_sha256=sha(launcher))
        records.append(record)
        write(HERE / 'launches.json', records)
    code = "import sys,json;sys.path.insert(0,'research/jaxatari/scaffolds/common');import supervisor;print(json.dumps(supervisor.runtime_identity(),sort_keys=True))"
    identity = json.loads(subprocess.check_output([str(PYTHON), '-B', '-c', code], cwd=records[0]['source'], text=True))
    write(HERE / 'runtime-before.json', identity)
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    for record in records:
        record['runtime_identity'] = {'sha256': digest, 'files': len(identity['files']), 'manifest': str(HERE / 'runtime-before.json')}
    write(HERE / 'launches.json', records)
    write(HERE / 'plan.json', {'not_before_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'python': str(PYTHON), 'codex_executable_sha256': sha(records[0]['codex_executable']), 'adapters': {name: sha(HERE / name) for name in ['run_once.py', 'token_usage.py']}, 'run_count': 1, 'native_game_frames_during_preparation': 0})
    write(HERE / 'verification.json', {'source_commit': records[0]['source_commit'], 'synthetic_checks': 'Eight A3 boundary/export/action protocol tests passed, zero native game frames. King Kong manual/schema/sensor match existing A2. Frozen implementation unchanged; actual isolated Python denial checks are supervisor launch gates. Older inherited retention-test fixture incompatibility remains documented in the earlier A3 record.', 'runtime_files': len(identity['files']), 'native_frames': 0})
    ledger_path = MAIN / 'consolidation/CONSUMED_PANELS.json'
    ledger = json.loads(ledger_path.read_text())
    assert LEDGER_KEY not in ledger
    ledger[LEDGER_KEY] = {'status': 'reserved-unused-not-launched', 'evidence': str(HERE.relative_to(MAIN)) + '/', 'scaffold': 'jaxatari-baseline-A3', 'model': 'gpt-6.1-sol', 'reasoning_effort': 'xhigh', 'learning_seconds': 7200, 'native_frame_budget': 1000000, 'sticky_probability': 0, 'action_repeat': 4, 'startup_noop_frames': 0, 'diagnostic_native_frames': 0, 'runs': {r['run_id']: {key: r[key] for key in ['game', 'root', 'evaluation_seeds', 'config_sha256', 'source_commit']} | {'panel_status': 'reserved-unused'} for r in records}}
    write(ledger_path, ledger)
    print(json.dumps({'prepared': [r['run_id'] for r in records], 'panels': [r['evaluation_seeds'] for r in records], 'runtime_files': len(identity['files']), 'freshness_records': len(checked), 'unavailable_records': errors}))

if __name__ == '__main__':
    main()
