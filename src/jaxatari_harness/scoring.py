"""Two explicit return objectives; one complete-panel result contract.

No family names, historical IQM rules or available-case promotion to success.
"""
from collections import Counter
import math

from .installation import simulator

# Frames at which an episode's return is also recorded, so that one evaluation
# compares with methods evaluated under a shorter cap.
CHECKPOINT_FRAMES = (108_000,)


def start_conditions(contract, seeds):
    """Public pairing identity for fixed starts under the current reset protocol."""
    ordered = sorted(seeds)
    return {
        'seeds': ordered,
        'environment_seeds': ordered,
        **{key: contract.get(key) for key in (
            'game', 'action_repeat', 'sticky_probability',
            'startup',
        )},
        'simulator': simulator(contract),
        **({'mods': list(contract['mods'])} if contract.get('mods') else {}),
    }


def validate_return(metric, frames, *, label='scoring'):
    if metric not in ('horizon_return', 'episode_return'):
        raise ValueError(label + '.metric must be horizon_return or episode_return')
    if metric == 'horizon_return' and (type(frames) is not int or frames <= 0 or frames % 4):
        raise ValueError(label + '.frames must be a positive integer divisible by action repeat four')
    if metric == 'episode_return' and frames is not None:
        raise ValueError(label + '.frames is only for horizon_return')


def score_panel(rows, seeds, *, metric, frames=None, cap_frames=None):
    validate_return(metric, frames)
    limit = frames if metric == 'horizon_return' else cap_frames
    if not seeds or any(type(s) is not int or not 0 <= s < 2**32 for s in seeds) or len(set(seeds)) != len(seeds):
        raise ValueError('explicit distinct uint32 panel starts required')
    episodes = []
    for row in rows:
        end = row.get('outcome')
        natural = end == 'game_over'
        horizon = end in ('decision_guard', 'frame_horizon')
        # The episode cap truncates like the standard Atari protocol: the return
        # up to the cap is a full episode score, and the cap hit stays visible.
        capped = end == 'cap_reached'
        policy_frames = row.get('native_frames', 0) - row.get('startup_native_frames', 0)
        decisions = row.get('decisions', 0)
        accounting = (type(policy_frames) is int and type(decisions) is int and
                      ((decisions == 0 and policy_frames == 0 and natural) or
                       (decisions > 0 and (decisions - 1) * 4 < policy_frames <= decisions * 4)))
        reached = natural or (metric == 'horizon_return' and horizon and
                              policy_frames == frames and decisions * 4 == frames) or (
            metric == 'episode_return' and capped and cap_frames is not None
            and policy_frames == cap_frames and decisions * 4 == cap_frames)
        if limit is not None and policy_frames > limit:
            reached = False
        value = row.get('return')
        valid = (row.get('status') == 'completed' and not row.get('error') and not row.get('cleanup_error')
                 and row.get('reporting_status') != 'failed' and accounting and reached
                 and type(value) in (int, float) and math.isfinite(value)
                 and (decisions > 0 or value == 0))
        observed = value if valid or decisions > 0 else None
        scope = 'natural_episode' if natural else 'capped_episode' if capped else 'declared_horizon'
        episodes.append({**row, 'episode_end': ('natural' if natural else 'cap' if capped
                                                else 'horizon' if horizon else end or 'unknown'),
                         'policy_native_frames': policy_frames, 'scoring_eligible': valid,
                         'observed_prefix_return': observed, 'bounded_return': value if valid else None,
                         'return_scope': scope if valid else 'incomplete_prefix'})
    counts = Counter(row['seed'] for row in episodes if type(row.get('seed')) is int)
    expected = set(seeds)
    matching = len(episodes) == len(seeds) and all(counts[seed] == 1 for seed in expected)
    values = [row['return'] for row in episodes if row['scoring_eligible']
              and type(row.get('seed')) is int and row['seed'] in expected and counts[row['seed']] == 1]
    complete = matching and len(values) == len(seeds)
    mean = sum(values) / len(values) if values else None
    checkpoint_means = {}
    for checkpoint in CHECKPOINT_FRAMES:
        if metric != 'episode_return' or cap_frames is None or checkpoint >= cap_frames:
            continue
        key = str(checkpoint)
        for row in episodes:
            # An episode that ended before the checkpoint keeps its final return.
            if row['scoring_eligible'] and row['policy_native_frames'] <= checkpoint:
                row['checkpoint_returns'] = {**row.get('checkpoint_returns', {}), key: row['return']}
        reached = [row['checkpoint_returns'][key] for row in episodes
                   if key in row.get('checkpoint_returns', {})]
        checkpoint_means[key] = (sum(reached) / len(reached)
                                 if matching and len(reached) == len(seeds) else None)
    return {'status': 'completed' if complete else 'completed_with_limitations',
            'episodes': episodes, 'expected_episodes': len(seeds),
            'episode_end_counts': dict(Counter(row['episode_end'] for row in episodes)),
            'scoring': {'metric': metric, 'frames': frames,
                        **({'cap_frames': cap_frames} if cap_frames is not None else {}),
                        **({'checkpoint_means': checkpoint_means} if checkpoint_means else {}),
                        'status': 'complete' if complete else 'incomplete',
                        'primary_mean': mean if complete else None, 'planned_denominator': len(seeds),
                        'valid_n': len(values),
                        'available_case_mean': mean, 'available_case_scope': 'Descriptive subset only',
                        'panel_identity_complete': matching}}
