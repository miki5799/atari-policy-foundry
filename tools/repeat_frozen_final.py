#!/usr/bin/env python3
"""One registered, explicitly authorized repeat of a retained final panel.

Calls the original pinned evaluator. No learner, new seeds, replacement of
original outcomes, policy changes, timeout changes or automatic retries.
"""
import fcntl
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path = Path(path)
    temp = path.with_name(path.name + '.tmp')
    with temp.open('w') as handle:
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.write('\n')
        handle.flush()
        os.fsync(handle.fileno())
    temp.replace(path)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def registry(plan, updates=None):
    root = Path(plan['installation'])
    with (root / '.local/jaxatari/run-registry.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX if updates else fcntl.LOCK_SH)
        path = root / '.local/jaxatari/run-registry.json'
        data = read(path)
        row = data['runs'][plan['id']]
        require(row['reservation_sha256'] == sha(Path(plan['output']) / 'reservation.json'),
                'Reservation differs from the authoritative registry')
        if updates:
            row.update(updates)
            write(path, data)
        return row


def verify(plan):
    root, run = Path(plan['installation']), Path(plan['run'])
    source = Path(plan['source'])
    require(sha(__file__) == plan['runner_sha256'], 'Repeat runner changed')
    require(subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'],
                                    text=True).strip() == plan['source_commit'], 'Source pin differs')
    require(not subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain'],
                                        text=True).strip(), 'Installed source is dirty')
    sys.path.insert(0, str(source / 'src'))
    from jaxatari_harness import storage
    storage.require_starts_allowed(root)
    registry(plan)
    ledger = json.loads(subprocess.check_output(
        ['git', '-C', str(root), 'show', 'main:consolidation/CONSUMED_PANELS.json'], text=True))
    require(ledger[plan['ledger_key']]['reservation_sha256'] ==
            sha(Path(plan['output']) / 'reservation.json'), 'Committed reservation is absent')
    freeze = read(run / 'private/frozen/freeze.json')
    from jaxatari_harness.recipes import ResolvedRecipe, canonical
    recipe = ResolvedRecipe(canonical(read(run / 'recipe.json')))
    require(recipe.sha256 == freeze['recipe_sha256'] == plan['recipe_sha256'], 'Recipe differs')
    policy = run / 'private/frozen/policy.py'
    require(sha(policy) == freeze['policy_sha256'] == plan['policy_sha256'], 'Policy differs')
    require(sha(run / 'private/result.json') == plan['original_result_sha256'], 'Original result changed')
    original = read(run / 'reservation.json')
    require(original['evaluation_seeds'] == plan['seeds'], 'This must repeat the entire original panel')
    expected = read(run / 'private/runtime-before.json')
    require(sha(Path(sys.executable).resolve()) == expected['python_sha256'], 'Interpreter differs')
    require(dict(sorted((d.metadata['Name'], d.version) for d in importlib.metadata.distributions()))
            == expected['packages'], 'Package metadata differs')
    for path, digest in expected['files'].items():
        require(sha(path) == digest, 'Runtime file changed: ' + path)
    from jaxatari_harness.identity import snapshot
    require(snapshot() == expected, 'Runtime identity differs')
    return recipe, policy


def worker(plan_path, preflight=False):
    plan = read(plan_path)
    output = Path(plan['output'])
    recipe, policy = verify(plan)
    if preflight:
        print(json.dumps({'passed': True, 'native_frames': 0, 'policy_sha256': plan['policy_sha256']}))
        return
    require(not (output / 'started.json').exists(), 'Attempt already started; no automatic retry')
    registry(plan, {'status': 'consumed-before-first-episode', 'attempted_at': time.time()})
    write(output / 'started.json', {'pid': os.getpid(), 'at': time.time()})
    write(output / 'status.json', {'state': 'evaluating', 'pid': os.getpid(),
                                  'scope': 'Authorized repeat of consumed seeds; separate from original primary'})
    try:
        from jaxatari_harness.evaluation import SubprocessFinalEvaluator
        from jaxatari_harness.execution import FrozenPolicy
        frozen = FrozenPolicy(str(policy), plan['policy_sha256'], recipe.as_dict()['profile']['policy_format'])
        result = SubprocessFinalEvaluator().evaluate(recipe, frozen, tuple(plan['seeds']), output / 'evaluation')
        # Verify all original identities and evidence again after execution.
        verify(plan)
        result.update(scope='Explicit post hoc repeat on consumed final seeds; original attempt retained',
                      parent_run_id=plan['parent_run_id'], policy_sha256=plan['policy_sha256'],
                      runtime_and_policy_unchanged=True, original_primary_unchanged=True,
                      original_result_sha256=plan['original_result_sha256'])
        write(output / 'result.json', result)
        frames = sum(ep.get('native_frames', 0) for ep in result['episodes'])
        frames += sum(ep.get('native_frames', 0) for ep in result.get('development_seed_diagnostic', {}).get('episodes', []))
        registry(plan, {'status': result['status'], 'result_path': str(output / 'result.json'),
                        'actual_native_frames': frames, 'finished_at': time.time()})
        write(output / 'status.json', {'state': result['status'], 'finished_at': time.time(),
                                      'result_path': str(output / 'result.json'), 'actual_native_frames': frames})
    except BaseException as exc:
        error = type(exc).__name__ + ': ' + str(exc)
        write(output / 'status.json', {'state': 'failed', 'error': error, 'finished_at': time.time()})
        registry(plan, {'status': 'failed', 'error': error, 'finished_at': time.time()})
        raise


if __name__ == '__main__':
    worker(sys.argv[1], preflight='--preflight' in sys.argv[2:])
