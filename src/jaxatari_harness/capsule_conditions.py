"""Public conditions generated once; no edits to historical prose at export."""
import json


def public_values(profile):
    kind = profile['panel_contract']['reusable_kind']
    return {
        'STARTS': tuple(profile['panels'][kind]),
        'FOLDS': tuple(profile['panels']),
        'MAX_SELECTION_SEEDS': profile['panel_contract']['max_selection_seeds'],
        'ROLLOUT_DECISIONS': profile.get('interaction_contract', {}).get('rollout_max_decisions'),
    }


def client_module(profile):
    return ('"""Generated public learning starts and interface arguments."""\n'
            + ''.join(f'{key} = {value!r}\n' for key, value in public_values(profile).items()))


def document(profile, evaluation=None):
    kind = profile['panel_contract']['reusable_kind']
    completion = profile['completion']
    lines = ['# Run conditions', '', f'Game: {profile["game"]}.',
        f'Learning budget: {profile["learning_native_frames"]} native simulation frames; '
        f'{profile["learning_seconds"]} seconds wall safety.',
        'All executed simulation, including startup actions, branches and replays, '
        'consumes this learning budget. Restore never refunds work.', '',
        '## Dynamics', '',
        f'Action repeat: {profile["action_repeat"]} native frames per decision. '
        f'Sticky-action probability: {profile["sticky_probability"]}. Rewards are unclipped native sums.']
    startup = profile.get('startup_noops')
    lines.append('Startup: a uniform draw of ' + str(startup['min']) + '..' + str(startup['max'])
                 + ' initial NOOP decisions on each reset.' if startup else 'Startup: no automatic actions.')
    lines += ['No automatic restart after game-over.', '', '## Learning access', '']
    information = profile.get('information_contract')
    if information:
        lines += ['Use only the role-based access documented in TOOLS.md. '
                  'Actual frame consumption and private start identities are not additional feedback.']
    elif profile['controller'] == 'controlled-search':
        lines += ['Generation is tool-free. The external controller owns candidate tests and selection.']
    else:
        lines += [f'Reusable {kind} starts: {profile["panels"][kind]}.',
                  'Import STARTS from run_conditions for the reusable start list.']
    protected = {name: [len(fold) for fold in folds]
                 for name, folds in profile['panels'].items() if name != kind}
    if protected and not information and profile['controller'] != 'controlled-search':
        lines += ['Protected groups (starts per fold): ' + json.dumps(protected) + '.',
                  'Omit explicit seeds when requesting a protected fold. Each admitted fold is consumed once.']
        prerequisites = profile['panel_contract']['prerequisites']
        if prerequisites:
            lines += ['Prerequisites: ' + json.dumps(prerequisites) + '.']
    elif not protected:
        lines += ['No protected validation groups are offered.']
    interaction = profile.get('interaction_contract', {})
    if interaction.get('arm') == 'rollout':
        decisions = interaction['rollout_max_decisions']
        lines += [f'Only synchronous complete policy rollouts: {decisions} decisions '
                  f'({decisions * profile["action_repeat"]} native frames), or natural game-over. '
                  'No interactive sessions, checkpoints, partial histories or cancellation.']
    if not information and profile['controller'] != 'controlled-search':
        storage = profile.get('foundation_contract', profile).get('storage_contract')
        history_bytes = (storage['history_bytes'] if storage else 512 * 1024**2 *
            (max(1, (profile['learning_native_frames'] + 999999) // 1000000)
             if profile.get('history_capacity') == 'per-million-frames' else 1))
        lines += [f'Public history capacity: {history_bytes} bytes. Storage limits do not refund frames; '
                  'status/limits expose remaining resources.']
    lines += ['', '## Completion', '']
    required = dict(completion['required_folds'])
    journal = profile.get('journal_contract') == 'opencode-reimagined-v1'
    if journal:
        required.update({'model-validation': 1, 'promotion': 1})
    lines += ['Required protected folds: ' + json.dumps(required) + '.' if required
              else 'No protected fold is required for completion.']
    if journal:
        lines += ['Use research.submit with the exact candidate that completed both protected '
                  'fold types and a resolved predeclared journal record. Acceptance stops '
                  'learning. A normal final message alone is not acceptance; an eligible '
                  'saved policy at budget stop or failed exit is a descriptive contract-failure artifact.']
    artifacts = completion['required_artifacts']
    lines += ['Required research files: ' + ', '.join(artifacts) + '.' if artifacts
              else 'No model or frontier document is required.']
    if completion['stop_certificate'] == 'conditional':
        lines += ['For voluntary early exit with at least 10% of the frame budget and '
                  '600 seconds left, write STOP.json with decision="stop", a reason of '
                  'at least 80 characters, unresolved_high_value_uncertainties and '
                  'candidate_experiments. Each candidate needs experiment, '
                  'estimated_native_frames, expected_information and reason_not_run. '
                  'Validate it with python lab.py validate-stop.']
    else:
        lines += ['No validated stop certificate is required.']
    if profile.get('completion_contract', {}).get('protocol') == 'held-finish-ready-v1':
        lines += ['Save the current policy, collect outstanding evaluations, then use '
                  'python lab.py finish as the final tool call. It remains pending while '
                  'the supervisor closes learning; do not issue further calls or a final chat answer. '
                  'An ordinary CLI exit does not satisfy this submission contract.']
    lines += ['', '## Independent final evaluation', '']
    if evaluation:
        role, count = next(iter(evaluation['starts'].items()))
        lines += [f'After freeze: {count} {role} starts, at most {evaluation["frames"]} native frames per episode.',
                  'The primary score is raw return until natural game-over or that horizon, '
                  'over the complete declared panel. Technical failures do not become zero '
                  'scores or disappear from the panel. No final feedback enters learning.']
        if 'sticky' in evaluation or 'startup' in evaluation:
            lines += [f'Final sticky-action probability: {evaluation.get("sticky", profile["sticky_probability"])}; '
                      f'startup: {evaluation.get("startup", "natural" if startup else "none")}.']
    else:
        lines += ['This run learns and freezes a policy. A final evaluation can be selected '
                  'separately; no final feedback enters learning.']
    return '\n'.join(lines) + '\n'
