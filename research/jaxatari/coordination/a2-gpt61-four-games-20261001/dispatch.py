"""Verify pinned A2 inputs and dispatch each prepared run at most once.

Scheduling belongs to the Codex heartbeat. This module owns no timer.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

RECORD = Path(__file__).resolve().parent

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def git(source, *args):
    return subprocess.check_output(['git', '-C', str(source), *args], text=True).strip()

def verify(plan, runs):
    assert sha(runs[0]['codex_executable']) == plan['codex_executable_sha256'], 'CLI changed'
    for name, expected in plan['adapters'].items():
        assert sha(RECORD / name) == expected, f'adapter changed: {name}'
    checked = set()
    ledger = json.loads((RECORD.parents[3] / 'consolidation/CONSUMED_PANELS.json').read_text())
    reserved = ledger['a2_gpt61_four_games_scheduled_20261001']['runs']
    for run in runs:
        root = Path(run['root'])
        if (root / 'dispatch.claim').exists():
            continue
        assert not (root / 'private').exists() and not (root / 'one-shot.claim').exists(), 'run already touched'
        assert sha(root / 'config.json') == run['config_sha256'], 'config changed'
        config = json.loads((root / 'config.json').read_text())
        registry = json.loads(Path(config['shared_registry_path']).read_text())
        entry = registry['runs'][run['run_id']]
        assert entry['config_sha256'] == run['config_sha256'], 'registry config mismatch'
        assert entry['evaluation_seeds'] == run['evaluation_seeds'], 'registry seeds mismatch'
        assert reserved[run['run_id']]['evaluation_seeds'] == run['evaluation_seeds'], 'main ledger mismatch'
        assert json.loads((root / 'reservation.json').read_text()) == config, 'reservation mismatch'
        assert config['model'] == 'gpt-6.1-sol' and config['reasoning_effort'] == 'xhigh'
        assert config['learning_seconds'] == 7200 and config['native_frame_budget'] == 1000000
        capsule = root / 'capsule'
        manifest = json.loads((root / 'capsule-manifest.json').read_text())
        assert sha(root / 'capsule-manifest.json') == config['capsule_manifest_sha256']
        assert sorted(p.name for p in capsule.iterdir()) == run['capsule_files']
        assert {p.name: sha(p) for p in capsule.iterdir()} == manifest, 'capsule changed'
        assert sha(run['launcher_plist']) == run['launcher_sha256'], 'launcher changed'
        source = Path(run['source'])
        assert git(source, 'rev-parse', 'HEAD') == run['source_commit'], 'source revision changed'
        assert not git(source, 'status', '--porcelain'), 'source checkout changed'
        if run['source_commit'] not in checked:
            code = "import sys,json,hashlib;sys.path.insert(0,'research/jaxatari/scaffolds/common');import supervisor;x=supervisor.runtime_identity();print(hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest())"
            actual = subprocess.check_output([plan['python'], '-B', '-c', code], cwd=source, text=True).strip()
            assert actual == run['runtime_identity']['sha256'], 'runtime changed'
            checked.add(run['source_commit'])

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    plan = json.loads((RECORD / 'plan.json').read_text())
    runs = json.loads((RECORD / 'launches.json').read_text())
    if not args.check:
        assert dt.datetime.now(dt.timezone.utc) >= dt.datetime.fromisoformat(plan['not_before_utc']), 'scheduled time has not arrived'
    verify(plan, runs)
    if args.check:
        print(json.dumps({'state': 'verified-not-launched', 'not_before_utc': plan['not_before_utc'], 'runs': [r['run_id'] for r in runs]}))
        return 0
    outcomes = []
    for run in runs:
        claim = Path(run['root']) / 'dispatch.claim'
        try:
            with claim.open('x') as handle:
                handle.write(dt.datetime.now(dt.timezone.utc).isoformat() + '\n')
        except FileExistsError:
            outcomes.append({'run_id': run['run_id'], 'state': 'already-claimed-no-retry'})
            continue
        result = subprocess.run(['/bin/launchctl', 'bootstrap', f'gui/{os.getuid()}', run['launcher_plist']], capture_output=True, text=True)
        outcome = {'run_id': run['run_id'], 'state': 'dispatched' if result.returncode == 0 else 'dispatch-failed-no-retry', 'returncode': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr, 'at': dt.datetime.now(dt.timezone.utc).isoformat()}
        outcomes.append(outcome)
        (Path(run['root']) / 'dispatch-result.json').write_text(json.dumps(outcome, indent=2) + '\n')
    report = {'at': dt.datetime.now(dt.timezone.utc).isoformat(), 'outcomes': outcomes}
    (RECORD / 'dispatch-result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))
    return int(any(o.get('returncode', 0) for o in outcomes))

if __name__ == '__main__':
    sys.exit(main())
