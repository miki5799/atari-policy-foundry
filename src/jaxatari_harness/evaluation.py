"""Play the reserved starts of a panel in owned subprocesses and score the result."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from .broker import write_json
from .installation import simulator
from .scoring import CHECKPOINT_FRAMES, score_panel


def _setup(contract, runtime_factory, policy_factory):
    if runtime_factory is None:
        from .environments.runtime import Runtime
        runtime_factory = Runtime
    if policy_factory is None:
        from .policies.policy_process import PolicyProcess
        policy_factory = PolicyProcess
    mods = {'mods': contract['mods']} if contract.get('mods') else {}
    runtime = lambda: runtime_factory(contract['game'], training=False, max_decisions=contract['final_max_decisions'],
                                      sticky_probability=contract['sticky_probability'], startup=contract['startup'],
                                      simulator=simulator(contract), **mods)
    return runtime, lambda source: policy_factory(source, policy_contract=contract['policy_format'])


_STOP_REQUESTED = False


def _request_stop(signum, frame):
    global _STOP_REQUESTED
    _STOP_REQUESTED = True


def _record(result, contract, decision, transition, native_frames):
    """Count one decision; True once the episode is over."""
    result['return'] += transition['reward']
    result.update(decisions=decision, native_frames=native_frames)
    if transition['terminated']:
        result.update(status='completed', outcome='game_over')
        return True
    if transition['truncated'] or decision == contract['final_max_decisions']:
        limit = 'cap_reached' if contract['evaluation_contract']['metric'] == 'episode_return' else 'frame_horizon'
        outcome = limit if decision == contract['final_max_decisions'] else transition['termination_reason']
        result.update(status='completed', outcome=outcome)
        return True
    if decision * contract['action_repeat'] in CHECKPOINT_FRAMES:
        result.setdefault('checkpoint_returns', {})[str(decision * contract['action_repeat'])] = result['return']
    return False


def _close(result, worker, started, output):
    if worker is not None:
        try:
            worker.close()
        except Exception:
            result['cleanup_error'] = 'policy cleanup failed'
    result['seconds'] = time.monotonic() - started
    write_json(output, result)


def final_episode(recipe, source, seed, output, *, runtime_factory=None, policy_factory=None):
    contract = recipe.contract
    make_runtime, make_policy = _setup(contract, runtime_factory, policy_factory)
    result = {'seed': seed, 'environment_seed': seed, 'status': 'running', 'return': 0.0, 'decisions': 0}
    write_json(output, result)
    started = time.monotonic()
    worker = rt = None
    try:
        rt = make_runtime()
        worker = make_policy(source)
        worker.reset()
        observation = rt.reset(seed)
        result.update(**rt.startup, native_frames=rt.total_native_frames)
        for decision in range(1, contract['final_max_decisions'] + 1):
            if _STOP_REQUESTED:
                break
            transition = rt.step(worker.act(observation))
            observation = transition['observation']
            if _record(result, contract, decision, transition, rt.total_native_frames):
                break
            if decision % 1000 == 0 or decision * contract['action_repeat'] in CHECKPOINT_FRAMES:
                write_json(output, result)
    except Exception as exc:
        result.update(status='failed', error=type(exc).__name__ + ': ' + str(exc)[:300])
        if rt is not None:
            result.update(**rt.startup, native_frames=rt.total_native_frames)
    finally:
        _close(result, worker, started, output)
    return result


def final_episodes(recipe, source, seeds, output, runtime, *, policy_workers=1):
    """The episodes of these starts at once, each with its own policy process, on one
    compiled game (`Runtime.batch`); the same results as `final_episode` per start."""
    from .policies.policy_process import act_batch
    contract = recipe.contract
    _, make_policy = _setup(contract, None, None)
    targets = [Path(output) / f'seed-{seed}.json' for seed in seeds]
    results = [{'seed': seed, 'environment_seed': seed, 'status': 'running', 'return': 0.0, 'decisions': 0}
               for seed in seeds]
    for target, result in zip(targets, results):
        write_json(target, result)
    started = time.monotonic()
    workers = [None] * len(seeds)
    batch = runtime.batch(seeds)
    lanes, observations = batch.lanes, list(batch.observations)

    def fail(i, exc):
        batch.stop(i)
        results[i].update(status='failed', error=type(exc).__name__ + ': ' + str(exc)[:300])
        _close(results[i], workers[i], started, targets[i])
        workers[i] = None

    for i, lane in enumerate(lanes):
        results[i].update(**lane.startup, native_frames=lane.total_native_frames)
        try:
            workers[i] = make_policy(source)
            workers[i].reset()
        except Exception as exc:
            fail(i, exc)
    try:
        for decision in range(1, contract['final_max_decisions'] + 1):
            if _STOP_REQUESTED:
                break
            actions = [None] * len(seeds)
            step_actions, step_errors = act_batch(
                ((i, workers[i], observations[i]) for i, lane in enumerate(lanes) if not lane._done),
                max_workers=policy_workers,
            )
            for i, action in step_actions.items():
                actions[i] = action
            for i, exc in step_errors.items():
                fail(i, exc)
            if all(lane._done for lane in lanes):
                break
            for i, transition in enumerate(batch.step(actions)):
                if transition is None:
                    continue
                observations[i] = transition['observation']
                if _record(results[i], contract, decision, transition, lanes[i].total_native_frames):
                    batch.stop(i)
                    _close(results[i], workers[i], started, targets[i])
                    workers[i] = None
                elif decision % 1000 == 0 or decision * contract['action_repeat'] in CHECKPOINT_FRAMES:
                    write_json(targets[i], results[i])
    finally:
        for i, result in enumerate(results):
            if result.get('status') == 'running' or workers[i] is not None:
                _close(result, workers[i], started, targets[i])
                workers[i] = None
    return results


DEFAULT_BATCH = 20
DEFAULT_LOCAL_POLICY_WORKERS = 2
STOP_GRACE_SECONDS = 15


def finalize_episodes(seeds, output, *, config, timeout_seconds, elapsed_seconds, timed_out=(), execution=None):
    """Score episode files in `output`, preserving checkpoints and writing a timeout note if any seed timed out."""
    output = Path(output)
    timed_out_set = set(timed_out)
    rows = []
    for seed in seeds:
        target = output / f'seed-{seed}.json'
        row = json.loads(target.read_text()) if target.exists() else {'seed': seed, 'environment_seed': seed}
        if seed in timed_out_set:
            row.update(status='censored', outcome='operational_timeout')
        elif row.get('status') not in ('completed', 'failed'):
            row.update(status='failed', error='episode process failed before a terminal result')
        write_json(target, row)
        rows.append(row)
    result = score_panel(rows, seeds, metric=config['metric'], frames=config.get('frames'),
                         cap_frames=config.get('cap_frames'))
    if timed_out_set:
        timed_out_seeds = []
        for ep in result['episodes']:
            if ep['seed'] not in timed_out_set:
                continue
            started = ep.get('decisions', 0) > 0 or ep.get('startup_native_frames') is not None
            checkpoints = dict(ep.get('checkpoint_returns') or {})
            timed_out_seeds.append({
                'seed': ep['seed'],
                'state': 'running_at_timeout' if started else 'not_started',
                'decisions': ep.get('decisions', 0),
                'native_frames': ep.get('native_frames', 0),
                'policy_native_frames': ep.get('policy_native_frames', 0),
                'observed_prefix_return': ep.get('observed_prefix_return'),
                'checkpoint_returns': checkpoints,
            })
        checkpoint_means = dict(result['scoring'].get('checkpoint_means') or {})
        note = (
            f"Evaluation timed out after {timeout_seconds}s ({elapsed_seconds:.0f}s elapsed); "
            f"{len(timed_out_seeds)}/{len(seeds)} seeds timed out before reaching the episode limit. "
            f"Available checkpoints and per-seed states were preserved."
        )
        result['timeout'] = {
            'timeout_seconds': timeout_seconds,
            'elapsed_seconds': round(elapsed_seconds, 1),
            'timed_out_count': len(timed_out_seeds),
            'panel_size': len(seeds),
            'completed_count': result['scoring']['valid_n'],
            'checkpoint_means': checkpoint_means,
            'note': note,
            'seeds': timed_out_seeds,
        }
        lines = [
            '# Evaluation Timeout Note',
            '',
            note,
            '',
            f"- Completed before timeout: {result['scoring']['valid_n']}/{len(seeds)}",
            f"- Timed out: {len(timed_out_seeds)}/{len(seeds)}",
        ]
        if checkpoint_means:
            cp_text = ', '.join(
                f"{k} frames: {v:,.1f}" if v is not None else f"{k} frames: incomplete"
                for k, v in checkpoint_means.items()
            )
            lines.append(f"- Checkpoint means: {cp_text}")
        lines += [
            '',
            '| Seed | State | Decisions | Policy Frames | Prefix Return | Checkpoints |',
            '| --- | --- | ---: | ---: | ---: | --- |',
        ]
        for entry in timed_out_seeds:
            prefix = f"{entry['observed_prefix_return']:,.1f}" if entry['observed_prefix_return'] is not None else '—'
            cps = ', '.join(f"{k}:{v:,.1f}" for k, v in entry['checkpoint_returns'].items()) or 'none'
            lines.append(
                f"| {entry['seed']} | {entry['state']} | {entry['decisions']} | "
                f"{entry['policy_native_frames']} | {prefix} | {cps} |"
            )
        (output / 'timeout-note.md').write_text('\n'.join(lines) + '\n')
    if execution is not None:
        result['execution'] = execution
    return result


class SubprocessFinalEvaluator:
    def __init__(self, python=None, batch=DEFAULT_BATCH, policy_workers=DEFAULT_LOCAL_POLICY_WORKERS):
        """batch: starts played side by side (`final_episodes`); pass 1 for one at a time.
        policy_workers: maximum policy worker processes running `act` concurrently (local
        default is capped at 2 to keep host cores free; remote passes `os.cpu_count()`)."""
        self.python=Path(python) if python else Path(sys.executable)
        self.batch=batch
        self.policy_workers=max(1, int(policy_workers))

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
        timeout = contract['final_timeout_seconds']
        started = time.monotonic()
        deadline = started + timeout
        # One process plays the panel's episodes from one compiled game, each with a fresh game
        # state and policy process. The cache spares a restarted process the compilation.
        cache = tempfile.mkdtemp(prefix='jax-cache-')
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]),
                   APF_POLICY_WORKERS=str(self.policy_workers),
                   JAX_COMPILATION_CACHE_DIR=cache, JAX_PERSISTENT_CACHE_MIN_COMPILE_TIME_SECS='0',
                   JAX_PERSISTENT_CACHE_MIN_ENTRY_SIZE_BYTES='0')

        def play(width, starts):
            """A process plays `starts`, `width` at a time, until done, dead or past the panel deadline."""
            command=[str(self.python),'-m','jaxatari_harness.evaluation',str(recipe_file),frozen.path,str(output),
                     str(width),*map(str, starts)]
            with (output/'episodes.log').open('a') as log:
                proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
                hit_deadline = False
                try:
                    while True:
                        left = [seed for seed in starts if not terminal(seed)]
                        if not left or proc.poll() is not None:
                            return False
                        if time.monotonic() >= deadline:
                            hit_deadline = True
                            return True
                        time.sleep(1)
                finally:
                    if all(map(terminal, starts)):  # all episodes written; let the process end by itself
                        try:proc.wait(timeout=60)
                        except subprocess.TimeoutExpired:pass
                    elif hit_deadline and proc.poll() is None:
                        # Ask the episode process to flush its latest per-seed checkpoint state before killing it.
                        try:
                            proc.terminate()
                            proc.wait(timeout=STOP_GRACE_SECONDS)
                        except (ProcessLookupError, PermissionError, subprocess.TimeoutExpired):
                            pass
                    # Only this owned episode group, including its policy children. macOS
                    # refuses to signal a group of exited processes (EPERM).
                    try:os.killpg(proc.pid,signal.SIGKILL)
                    except (ProcessLookupError, PermissionError):pass
                    proc.wait(timeout=5)

        timed_out, alone = set(), []
        pending = list(seeds)
        try:
            if (self.batch or 1) > 1:
                over = play(self.batch, pending)
                pending = [seed for seed in pending if not terminal(seed)]
                if over or time.monotonic() >= deadline:
                    # Keep every per-seed checkpoint written so far; do not delete or restart after timeout.
                    timed_out.update(pending)
                    pending = []
                elif pending:
                    # The batch process died before the deadline; retry only unfinished starts within remaining time.
                    alone = list(pending)
                    for seed in alone:
                        (output/f'seed-{seed}.json').unlink(missing_ok=True)
            while pending:
                if time.monotonic() >= deadline:
                    timed_out.update(pending)
                    break
                first = pending[0]
                over = play(1, pending)
                pending = [seed for seed in pending if not terminal(seed)]
                if over or time.monotonic() >= deadline:
                    timed_out.update(pending)
                    break
                if pending and (pending[0] == first or (output/f'seed-{pending[0]}.json').exists()):
                    # Its process died in it, or could not start any episode. A start the process
                    # never reached is kept for the next one.
                    pending.pop(0)
        finally:
            shutil.rmtree(cache, ignore_errors=True)
        return finalize_episodes(
            seeds, output, config=config, timeout_seconds=timeout,
            elapsed_seconds=time.monotonic() - started, timed_out=timed_out,
            execution={'batch': self.batch or 1, 'policy_workers': self.policy_workers,
                       'restarted_alone': alone},
        )


if __name__=='__main__':
    import sys
    from .environments.runtime import Runtime
    from .recipes import ResolvedRecipe, canonical
    signal.signal(signal.SIGTERM, _request_stop)
    config,policy,output,batch,*seeds=sys.argv[1:]
    recipe = ResolvedRecipe(canonical(json.loads(Path(config).read_text())))
    source = Path(policy).read_bytes().decode('utf-8')
    compiled = []
    def runtime(*args, **kwargs):
        if not compiled:
            compiled.append(Runtime(*args, **kwargs))
        return compiled[0].fork()
    if int(batch) == 1:
        for seed in seeds:
            if _STOP_REQUESTED:
                break
            final_episode(recipe, source, int(seed), Path(output)/f'seed-{seed}.json', runtime_factory=runtime)
    else:
        make_runtime = _setup(recipe.contract, runtime, None)[0]
        policy_workers = max(1, int(os.environ.get('APF_POLICY_WORKERS', '1')))
        for start in range(0, len(seeds), int(batch)):
            if _STOP_REQUESTED:
                break
            final_episodes(recipe, source, [int(seed) for seed in seeds[start:start + int(batch)]], output,
                           make_runtime(), policy_workers=policy_workers)
