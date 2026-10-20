#!/usr/bin/env python3
"""Analyze an existing recorded replay; advances no environment or world model."""
import argparse
import ast
import builtins
import gzip
import hashlib
import json
from pathlib import Path


def analyze(directory):
    directory = Path(directory)
    plan = json.loads((directory / 'plan.json').read_text())
    verified = json.loads((directory / 'verified.json').read_text())
    source = (Path(plan['run']) / 'private/frozen/policy.py').read_bytes()
    assert hashlib.sha256(source).hexdigest() == plan['policy_sha256']
    tree = ast.parse(source)
    assert not any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(tree))
    allowed = ('__build_class__', 'object', 'abs', 'any', 'next', 'min', 'max', 'len', 'int', 'range')
    namespace = {'__name__': 'recorded_observation_policy',
                 '__builtins__': {name: getattr(builtins, name) for name in allowed}}
    exec(compile(tree, '<verified frozen policy>', 'exec'), namespace)
    policy = namespace['Policy']()
    policy.reset()
    total = 0.0
    farming_decisions = 0
    farming_reward = 0.0
    farming_intervals = []
    interval = None
    lives = []
    hits = []
    clear_counts = {'barrel': 0, 'rivet': 0}
    frequencies = {}
    milestones = {}
    screens = []
    with gzip.open(directory / 'trajectory.jsonl.gz', 'rt') as stream:
        initial = json.loads(next(stream))
        observation = initial['observation']
        before = initial['native']
        for line in stream:
            row = json.loads(line)
            action = policy.act(observation)
            assert action == row['action'], ('recorded action differs', row['index'])
            now = row['native']
            total += row['reward']
            key = str(row['reward'])
            frequencies[key] = frequencies.get(key, 0) + 1
            event = {'decision': row['index'], 'native_frame': row['episode_native_frames'], 'return': total}
            if policy.farming:
                farming_decisions += 1
                farming_reward += row['reward']
                if interval is None:
                    interval = {**event, 'start_return_before': total-row['reward']}
            elif interval is not None:
                farming_intervals.append({'start': interval, 'end': event})
                interval = None
            if before['level'] != now['level']:
                mode = 'barrel' if before['level'] == 1 else 'rivet'
                clear_counts[mode] += 1
                screens.append({**event, 'completed': mode, 'lives': now['lives']})
            if before['lives'] != now['lives']:
                lives.append({**event, 'before': before, 'after': now})
            if not before['mario_got_hit'] and now['mario_got_hit']:
                hits.append({**event, 'native': now})
            for frame in (100000, 200000, 300000, 400000):
                if row['episode_native_frames'] == frame:
                    milestones[str(frame)] = {**event, 'clears': dict(clear_counts), 'native': now}
            if total >= 261700 and 'old_best_exceeded' not in milestones:
                milestones['old_best_exceeded'] = event
            observation, before = row['observation'], now
    if interval is not None:
        farming_intervals.append({'start': interval, 'end': event})
    assert row['index'] == verified['result']['decisions']
    assert total == verified['result']['return'] == before['game_score']
    assert clear_counts['barrel'] == verified['counters']['barrel_clears']
    assert clear_counts['rivet'] == verified['counters']['rivet_clears']
    result = {'scope': 'Offline shadow-policy memory replay over recorded public observations only; no environment steps or learning.',
              'policy_sha256': plan['policy_sha256'], 'all_recorded_actions_match': True,
              'matched_decisions': row['index'], 'native_frames': row['episode_native_frames'],
              'return': total, 'clear_counts': clear_counts, 'life_changes': lives,
              'hit_flag_rises': hits, 'native_frame_milestones': milestones,
              'explicit_farming_branch': {'decisions': farming_decisions, 'reward': farming_reward,
                                         'intervals': farming_intervals},
              'reward_frequencies': frequencies,
              'reward_note': '100-point events include both enemy jumps and rivet removal; frequency alone does not identify farming.',
              'completion_bonus_points': clear_counts['barrel']*4100+clear_counts['rivet']*3500,
              'completed_screens': screens, 'last_native': before}
    (directory / 'analysis.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'completed_screens'}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    analyze(parser.parse_args().directory)
