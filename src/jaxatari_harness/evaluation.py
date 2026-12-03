"""Play the reserved starts of a panel in owned subprocesses and score the result."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

from .broker import write_json
from .installation import environment_python, simulator
from .scoring import CHECKPOINT_FRAMES, score_panel


def final_episode(recipe, source, seed, output, *, runtime_factory=None, policy_factory=None):
    if runtime_factory is None:
        from .environments.runtime import Runtime
        runtime_factory = Runtime
    if policy_factory is None:
        from .policies.policy_process import PolicyProcess
        policy_factory = PolicyProcess
    contract = recipe.contract
    max_decisions = contract['final_max_decisions']
    limit_outcome = ('cap_reached' if contract['evaluation_contract']['metric'] == 'episode_return'
                     else 'frame_horizon')
    result = {'seed': seed, 'environment_seed': seed, 'status': 'running', 'return': 0.0, 'decisions': 0}
    write_json(output, result)
    started = time.monotonic()
    worker = rt = None
    try:
        mods = {'mods': contract['mods']} if contract.get('mods') else {}
        rt = runtime_factory(contract['game'], training=False, max_decisions=max_decisions,
                             sticky_probability=contract['sticky_probability'], startup=contract['startup'],
                             simulator=simulator(contract), **mods)
        worker = policy_factory(source, policy_contract=contract['policy_format'])
        worker.reset()
        observation = rt.reset(seed)
        result.update(**rt.startup, native_frames=rt.total_native_frames)
        for decision in range(1, max_decisions + 1):
            transition = rt.step(worker.act(observation))
            observation = transition['observation']
            result['return'] += transition['reward']
            result.update(decisions=decision, native_frames=rt.total_native_frames)
            if transition['terminated']:
                result.update(status='completed', outcome='game_over')
                break
            if transition['truncated'] or decision == max_decisions:
                outcome = limit_outcome if decision == max_decisions else transition['termination_reason']
                result.update(status='completed', outcome=outcome)
                break
            if decision * contract['action_repeat'] in CHECKPOINT_FRAMES:
                result.setdefault('checkpoint_returns', {})[
                    str(decision * contract['action_repeat'])] = result['return']
            if decision % 1000 == 0:
                write_json(output, result)
    except Exception as exc:
        result.update(status='failed', error=type(exc).__name__ + ': ' + str(exc)[:300])
        if rt is not None:
            result.update(**rt.startup, native_frames=rt.total_native_frames)
    finally:
        if worker is not None:
            try:
                worker.close()
            except Exception:
                result['cleanup_error'] = 'policy cleanup failed'
        result['seconds'] = time.monotonic() - started
        write_json(output, result)
    return result


class SubprocessFinalEvaluator:
    def __init__(self, python=None):
        self.python=Path(python) if python else environment_python()

    def evaluate(self, recipe, frozen, seeds, output):
        output=Path(output);output.mkdir(exist_ok=False)
        contract = recipe.contract
        config = contract['evaluation_contract']
        seeds = list(seeds)
        if hashlib.sha256(Path(frozen.path).read_bytes()).hexdigest()!=frozen.sha256:
            raise ValueError('policy hash changed')
        recipe_file=output/'recipe.json';write_json(recipe_file,recipe.as_dict())
        panel={'seeds':list(seeds),'status':'consumed-before-first-episode',
               'policy_sha256':frozen.sha256,'recipe_sha256':recipe.sha256}
        panel.update(action_repeat=contract['action_repeat'], sticky_probability=contract['sticky_probability'],
                     startup=contract['startup'])
        if contract.get('mods'):
            panel['mods'] = list(contract['mods'])
        panel['evaluation'] = config
        write_json(output/'panel.json',panel)
        def terminal(seed):
            try:
                return json.loads((output/f'seed-{seed}.json').read_text()).get('status') in ('completed','failed')
            except (FileNotFoundError, ValueError):
                return False
        # One process plays the panel's episodes in turn from one compiled game, each with a
        # fresh game state and policy process. An episode over the time limit or a crashed
        # process loses only the episode at hand; a new process continues with the rest. The
        # cache spares such a restart the compilation.
        cache = tempfile.mkdtemp(prefix='jax-cache-')
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]),
                   JAX_COMPILATION_CACHE_DIR=cache, JAX_PERSISTENT_CACHE_MIN_COMPILE_TIME_SECS='0',
                   JAX_PERSISTENT_CACHE_MIN_ENTRY_SIZE_BYTES='0')
        pending, timed_out = list(seeds), set()
        try:
            while pending:
                command=[str(self.python),'-m','jaxatari_harness.evaluation',str(recipe_file),frozen.path,str(output),
                         *map(str, pending)]
                first = pending[0]
                with (output/'episodes.log').open('a') as log:
                    proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
                    try:
                        since = None
                        while True:
                            while pending and terminal(pending[0]):
                                pending.pop(0); since = None
                            if not pending or proc.poll() is not None:
                                break
                            since = since or time.monotonic()
                            if time.monotonic() - since > contract['final_timeout_seconds']:
                                timed_out.add(pending[0])
                                break
                            time.sleep(1)
                    finally:
                        if not pending:  # all episodes written; let the process end by itself
                            try:proc.wait(timeout=60)
                            except subprocess.TimeoutExpired:pass
                        # Only this owned episode group, including its policy child. macOS
                        # refuses to signal a group of exited processes (EPERM).
                        try:os.killpg(proc.pid,signal.SIGKILL)
                        except (ProcessLookupError, PermissionError):pass
                        proc.wait(timeout=5)
                # Lost is only the episode at hand: the one that timed out or that the process died
                # in. A result written by the deadline stands; a start the process never reached is
                # kept, unless it was the process's first (a process that cannot start any episode).
                at_hand = pending[0] if pending else None
                while pending and terminal(pending[0]):
                    timed_out.discard(pending.pop(0))
                if pending and pending[0] == at_hand and (
                        at_hand in timed_out or at_hand == first or (output/f'seed-{at_hand}.json').exists()):
                    pending.pop(0)
        finally:
            shutil.rmtree(cache, ignore_errors=True)
        rows = []
        for seed in seeds:
            target=output/f'seed-{seed}.json'
            row=json.loads(target.read_text()) if target.exists() else {'seed':seed}
            if seed in timed_out:row.update(status='censored',outcome='operational_timeout')
            elif row.get('status') not in ('completed','failed'):
                row.update(status='failed',error='episode process failed before a terminal result')
            write_json(target,row)
            rows.append(row)
        return score_panel(rows, seeds, metric=config['metric'], frames=config.get('frames'),
                           cap_frames=config.get('cap_frames'))


if __name__=='__main__':
    import sys
    from .environments.runtime import Runtime
    from .recipes import ResolvedRecipe, canonical
    config,policy,output,*seeds=sys.argv[1:]
    compiled = []
    def runtime(*args, **kwargs):
        if not compiled:
            compiled.append(Runtime(*args, **kwargs))
        return compiled[0].fork()
    recipe = ResolvedRecipe(canonical(json.loads(Path(config).read_text())))
    source = Path(policy).read_bytes().decode('utf-8')
    for seed in seeds:
        final_episode(recipe, source, int(seed), Path(output)/f'seed-{seed}.json', runtime_factory=runtime)
