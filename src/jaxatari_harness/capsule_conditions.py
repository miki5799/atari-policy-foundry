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
        lines += [f'Only synchronous policy rollouts: {decisions} decisions '
                  f'({decisions * profile["action_repeat"]} native frames), or natural game-over. '
                  'Recorded trajectory prefixes remain available after interruption.']
    if not information and profile['controller'] != 'controlled-search':
        storage = profile.get('foundation_contract', profile).get('storage_contract')
        history_bytes = (storage['history_bytes'] if storage else 512 * 1024**2 *
            (max(1, (profile['learning_native_frames'] + 999999) // 1000000)
             if profile.get('history_capacity') == 'per-million-frames' else 1))
        lines += [f'Public history capacity: {history_bytes} bytes. Storage limits do not refund frames; '
                  'status/limits expose remaining resources.']
    if profile['controller'] == 'autonomous':
        lines += ['', '## Submission', '',
                  'Save the selected policy, then run `python finish.py`. The supervisor '
                  'stops learning and closes any active tests, retaining measured prefixes '
                  'and actual frame use before freezing the submitted source. '
                  'At the wall budget stop it checks the last saved policy.']
        if profile.get('journal_contract') == 'opencode-reimagined-v1':
            lines += ['The research journal also offers its own research.submit command '
                      'for a candidate with journal evidence.']
    lines += ['', '## Independent final evaluation', '']
    if evaluation:
        role, count = next(iter(evaluation['starts'].items()))
        lines += [f'After freeze: {count} {role} starts; metric {evaluation["metric"]}; '
                  f'frame horizon {evaluation.get("frames", "none (natural episode end)")}.',
                  'The primary score is raw return under that explicitly selected end rule, '
                  'over the complete declared panel. Technical failures do not become zero '
                  'scores or disappear from the panel. No final feedback enters learning.']
        if 'sticky' in evaluation or 'startup' in evaluation:
            lines += [f'Final sticky-action probability: {evaluation.get("sticky", profile["sticky_probability"])}; '
                      f'startup: {evaluation.get("startup", "natural" if startup else "none")}.']
    else:
        lines += ['This run learns and freezes a policy. A final evaluation can be selected '
                  'separately; no final feedback enters learning.']
    return '\n'.join(lines) + '\n'
