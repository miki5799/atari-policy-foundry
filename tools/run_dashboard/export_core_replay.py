#!/usr/bin/env python3
"""One explicitly reserved viewing replay of an existing common-core final.

Runs the original installed final_episode with post-transition observer hooks.
Never trains, alters the policy, allocates new seeds, or overwrites a run.
"""
from __future__ import annotations
import argparse
import fcntl
import gzip
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    path = Path(path)
    if not path.exists():
        path = path.with_name(path.name + '.gz')
    with (gzip.open if path.suffix == '.gz' else open)(path, 'rt') as stream:
        return json.load(stream)


def write(path, value):
    path = Path(path)
    temp = path.with_name(path.name + '.tmp')
    with temp.open('w') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    temp.replace(path)


def verify(plan):
    root = Path(plan['installation'])
    run = Path(plan['run'])
    private = run / 'private'
    config = read(run / 'config.json')
    freeze = read(private / 'frozen/freeze.json')
    recipe = read(run / 'recipe.json')
    canonical = json.dumps(recipe, sort_keys=True, separators=(',', ':'), allow_nan=False)
    if hashlib.sha256(canonical.encode()).hexdigest() != freeze['recipe_sha256']:
        raise ValueError('Recipe identity changed')
    policy = private / 'frozen/policy.py'
    if sha(policy) != freeze['policy_sha256'] or sha(policy) != plan['policy_sha256']:
        raise ValueError('Frozen policy identity changed')
    source = root / '.local/jaxatari/sources' / config['source_commit']
    if str(source) != plan['source']:
        raise ValueError('Installed source selection changed')
    identity = read(private / 'runtime-before.json')
    changed = [path for path, expected in identity['files'].items() if sha(path) != expected]
    if changed:
        raise ValueError('Recorded runtime input changed: ' + changed[0])
    if sha(Path(sys.executable).resolve()) != identity['python_sha256']:
        raise ValueError('Interpreter identity changed')
    actual = dict(sorted((d.metadata['Name'], d.version) for d in importlib.metadata.distributions()))
    if actual != identity['packages']:
        raise ValueError('Dependency package metadata changed')
    expected = next(row for row in read(private / 'result.json')['episodes']
                    if row['seed'] == plan['seed'])
    if expected != plan['expected']:
        raise ValueError('Recorded final episode changed')
    reservation = read(Path(plan['output']) / 'reservation.json')
    ledger = json.loads(subprocess.check_output(
        ['git', '-C', str(root), 'show', 'main:consolidation/CONSUMED_PANELS.json'], text=True))
    if ledger[plan['ledger_key']]['reservation_sha256'] != sha(Path(plan['output']) / 'reservation.json'):
        raise ValueError('Committed consumed-seed reuse reservation missing')
    if reservation['seed'] != plan['seed'] or reservation['policy_sha256'] != sha(policy):
        raise ValueError('Viewing reservation differs')
    with (root / '.local/jaxatari/run-registry.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_SH)
        row = read(root / '.local/jaxatari/run-registry.json')['runs'][plan['replay_id']]
        if row['reservation_sha256'] != sha(Path(plan['output']) / 'reservation.json'):
            raise ValueError('Authoritative viewing reservation missing')
    return source, recipe, policy


def worker(plan_path):
    plan = read(plan_path)
    out = Path(plan['output'])
    if sha(__file__) != plan['observer_sha256']:
        raise ValueError('Observer source changed')
    if (out / 'started.json').exists():
        raise ValueError('A viewing attempt already started; no implicit retry')
    source, raw_recipe, policy = verify(plan)
    write(out / 'started.json', {'at': time.time(), 'pid': os.getpid(), 'kind': 'viewing_replay'})
    sys.path.insert(0, str(source / 'src'))
    from jaxatari_harness.recipes import ResolvedRecipe, canonical
    from jaxatari_harness.evaluation import final_episode
    from jaxatari_harness.environments.runtime import Runtime
    import jax
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    recipe = ResolvedRecipe(canonical(raw_recipe))
    original_reset, original_step = Runtime.reset, Runtime.step
    encoders = {}
    counters = {'decisions': 0, 'return': 0.0, 'native_frames': 0,
                'barrel_clears': 0, 'rivet_clears': 0}
    changes = []
    fields = ('level', 'game_round', 'game_score', 'lives', 'game_remaining_time',
              'mario_got_hit', 'mario_reached_goal', 'mario_x', 'mario_y')
    font = ImageFont.load_default()
    last = None
    started = time.time()
    trace = gzip.open(out / 'trajectory.jsonl.gz', 'wt', compresslevel=3)

    def native(rt):
        state = rt._state.native
        values = jax.device_get(tuple(getattr(state, key) for key in fields))
        return {key: np.asarray(value).item() for key, value in zip(fields, values)}

    def capture(rt, state, *, terminal=False):
        if not hasattr(rt, '_viewing_render'):
            rt._viewing_render = jax.jit(rt._env.render)
        frame = np.asarray(rt._viewing_render(rt._state.native), dtype=np.uint8)
        h, w = frame.shape[:2]
        image = Image.new('RGB', (w, h + 34), 'black')
        image.paste(Image.fromarray(frame), (0, 34))
        draw = ImageDraw.Draw(image)
        draw.text((2, 0), f"Return {int(counters['return'])}  Lives {state['lives']}", fill='white', font=font)
        draw.text((2, 11), f"Frames {counters['native_frames']} / 800000", fill='white', font=font)
        draw.text((2, 22), f"Clears B{counters['barrel_clears']} R{counters['rivet_clears']}", fill='white', font=font)
        payload = np.asarray(image).tobytes()
        for speed in (1, 8):
            if counters['decisions'] % speed and not terminal:
                continue
            if speed not in encoders:
                encoders[speed] = subprocess.Popen([
                    plan['ffmpeg'], '-nostdin', '-loglevel', 'error', '-y', '-f', 'rawvideo',
                    '-pixel_format', 'rgb24', '-video_size', f'{w}x{h+34}', '-framerate', '15',
                    '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-threads', '1', '-preset', 'veryfast',
                    '-crf', '20', '-vf', 'scale=iw*3:ih*3:flags=neighbor,pad=ceil(iw/2)*2:ceil(ih/2)*2',
                    '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                    str(out / f'pending-{speed}x.mp4')], stdin=subprocess.PIPE)
            encoders[speed].stdin.write(payload)

    def reset(rt, *args, **kwargs):
        nonlocal last
        observation = original_reset(rt, *args, **kwargs)
        last = native(rt)
        trace.write(json.dumps({'index': 0, 'observation': observation, 'native': last}) + '\n')
        capture(rt, last)
        return observation

    def step(rt, action):
        nonlocal last
        before = last
        result = original_step(rt, action)
        now = native(rt)
        counters['decisions'] += 1
        counters['return'] += result['reward']
        counters['native_frames'] = rt.total_native_frames
        if before['level'] != now['level']:
            counters['barrel_clears' if before['level'] == 1 else 'rivet_clears'] += 1
        event = (before['lives'] != now['lives'] or before['level'] != now['level']
                 or before['mario_got_hit'] != now['mario_got_hit']
                 or before['mario_reached_goal'] != now['mario_reached_goal'])
        if event:
            changes.append({**counters, 'before': before, 'after': now})
        trace.write(json.dumps({'index': counters['decisions'], 'action': action,
                               **result, 'native': now}, separators=(',', ':')) + '\n')
        capture(rt, now, terminal=result['terminated'] or result['truncated'])
        last = now
        if counters['decisions'] % 1000 == 0 or result['terminated'] or result['truncated']:
            trace.flush()
            write(out / 'progress.json', {**counters, 'native': now, 'elapsed_seconds': time.time()-started})
            if sum(p.stat().st_size for p in out.glob('pending*.mp4')) > 1024**3:
                raise ValueError('Declared1GiBmedia cap reached')
        return result

    Runtime.reset, Runtime.step = reset, step
    try:
        result = final_episode(recipe, policy.read_text(), plan['seed'], out / 'replay-result.json')
    finally:
        Runtime.reset, Runtime.step = original_reset, original_step
        trace.close()
        for encoder in encoders.values():
            encoder.stdin.close()
            if encoder.wait(timeout=60):
                raise ValueError('Video encoder failed')
        write(out / 'events.json', changes)
    parity = {key: result.get(key) == plan['expected'].get(key)
              for key in ('seed', 'status', 'return', 'decisions', 'native_frames', 'outcome')}
    write(out / 'parity.json', parity)
    if not all(parity.values()):
        raise ValueError('Viewing replay differs from recorded final episode')
    verify(plan)
    for speed in (1, 8):
        (out / f'pending-{speed}x.mp4').rename(out / f'replay-{speed}x.mp4')
    write(out / 'verified.json', {'kind': 'viewing_replay', 'parity': parity, 'result': result,
          'counters': counters, 'last_native': last, 'elapsed_seconds': time.time()-started,
          'sampling': 'Initial RGB and one frame per repeat-four decision at15fps;8xversion samples every8decisions. No intermediate native RGB frames.',
          'original_run_evidence_unchanged': True,
          'files': {p.name: {'bytes': p.stat().st_size, 'sha256': sha(p)}
                    for p in (out/'replay-1x.mp4', out/'replay-8x.mp4', out/'trajectory.jsonl.gz')}})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', required=True, type=Path)
    args = parser.parse_args()
    try:
        worker(args.worker)
    except BaseException as exc:
        plan = read(args.worker)
        write(Path(plan['output']) / 'failure.json', {'at': time.time(), 'error': repr(exc)})
        raise
