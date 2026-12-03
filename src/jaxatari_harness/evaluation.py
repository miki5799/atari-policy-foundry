"""Run one subprocess per reserved start and score the resulting panel."""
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
        def launch(seed):
            target=output/f'seed-{seed}.json'
            command=[str(self.python),'-m','jaxatari_harness.evaluation',str(recipe_file),frozen.path,str(seed),str(target)]
            env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]),
                       JAX_COMPILATION_CACHE_DIR=cache, JAX_PERSISTENT_CACHE_MIN_COMPILE_TIME_SECS='0',
                       JAX_PERSISTENT_CACHE_MIN_ENTRY_SIZE_BYTES='0')
            with (output/f'seed-{seed}.log').open('w') as log:
                proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
                timed_out=False
                try:
                    proc.wait(timeout=contract['final_timeout_seconds'])
                except subprocess.TimeoutExpired:
                    timed_out=True
                finally:
                    # Only this owned episode group, including its policy child.
                    try:os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    proc.wait(timeout=5)
            row=json.loads(target.read_text()) if target.exists() else {'seed':seed}
            if timed_out:row.update(status='censored',outcome='operational_timeout')
            elif proc.returncode or row.get('status') not in ('completed','failed'):
                row.update(status='failed',error='episode process failed before a terminal result')
            write_json(target,row)
            return row
        # Sequential owned episodes avoid multiplying JAX compilation memory. The first
        # compiles; the others load its code from a cache that lives for this panel only.
        cache = tempfile.mkdtemp(prefix='jax-cache-')
        try:
            rows = [launch(seed) for seed in seeds]
        finally:
            shutil.rmtree(cache, ignore_errors=True)
        return score_panel(rows, seeds, metric=config['metric'], frames=config.get('frames'),
                           cap_frames=config.get('cap_frames'))


if __name__=='__main__':
    import sys
    from .recipes import ResolvedRecipe, canonical
    config,policy,seed,output=sys.argv[1:]
    final_episode(ResolvedRecipe(canonical(json.loads(Path(config).read_text()))),
                  Path(policy).read_bytes().decode('utf-8'),int(seed),Path(output))
