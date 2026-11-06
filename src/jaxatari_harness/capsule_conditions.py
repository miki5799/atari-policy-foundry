"""Bind optional research overrides into otherwise unchanged public templates."""
import json
import re


def bind(templates, profile, base):
    result = dict(templates)
    before = base.get('foundation_contract', base)
    after = profile.get('foundation_contract', profile)
    for name, content in result.items():
        if name.endswith('.md'):
            # Some retained information briefs were originally pre-rendered.
            content = re.sub(r'(You have |Budget: )\d+( native(?: simulation)? frames)',
                lambda m: m[1] + str(profile['learning_native_frames']) + m[2], content)
            content = content.replace('7200 seconds', str(profile['learning_seconds']) + ' seconds')
            content = content.replace('100K frame ceiling and 7200s wall safety',
                str(profile['learning_native_frames']) + ' frame ceiling and ' + str(profile['learning_seconds']) + 's wall safety')
            if profile['sticky_probability'] != base['sticky_probability']:
                probability = str(profile['sticky_probability'])
                content = content.replace('Sticky-action probability is zero.',
                    'Sticky-action probability is ' + probability + '.')
                content = content.replace('sticky probability zero', 'sticky probability ' + probability)
                content = re.sub(r'(probability )0\.25( repeats the previous executed action)',
                                 lambda m: m[1] + probability + m[2], content)
                if profile['sticky_probability']:
                    content = content.replace('executes requested controls unchanged',
                        'applies requested controls subject to sticky-action dynamics')
            if not after.get('storage_contract'):
                capacity = 512 * max(1, (profile['learning_native_frames'] + 999999) // 1000000)
                content = re.sub(r'512 MiB(?= of compressed| compressed)', str(capacity) + ' MiB', content)
            for key in ('storage_contract', 'telemetry_contract'):
                if before.get(key) and after.get(key):
                    content = content.replace(json.dumps(before[key], sort_keys=True, indent=2),
                                              json.dumps(after[key], sort_keys=True, indent=2))
        result[name] = content
    if profile['panels'] != base['panels']:
        kind = profile['panel_contract']['reusable_kind']
        starts = profile['panels'][kind]
        for name in ('lab.py', 'environment.py'):
            if name not in result: continue
            content = result[name]
            # These are configuration literals of the shared public clients,
            # never the policy or the simulator implementation.
            content = re.sub(r'range\((?:8|16)\)', repr(tuple(starts)), content)
            content = content.replace('<= 8 or any(s not in', '<= ' + str(len(starts)) + ' or any(s not in')
            content = content.replace('seeds = (0, 1)', 'seeds = ' + repr(tuple(starts)))
            content = content.replace('seeds=(0, 1)', 'seeds=' + repr(tuple(starts)))
            content = content.replace('seeds=[0]', 'seeds=' + repr(starts))
            content = content.replace('seed=0,', 'seed=' + str(starts[0]) + ',')
            content = re.sub(r'choices=\((?:"exploration"|"development_pool")[^)]*\)',
                             'choices=' + repr(tuple(profile['panels'])), content)
            result[name] = content
    if profile.get('interaction_contract') != base.get('interaction_contract'):
        old = str(base['interaction_contract']['rollout_max_decisions'])
        new = str(profile['interaction_contract']['rollout_max_decisions'])
        for name in ('lab.py', 'environment.py', 'TOOLS.md'):
            if name in result: result[name] = re.sub(r'(?<![0-9])' + re.escape(old) + r'(?![0-9])', new, result[name])
    changed = any(profile.get(k) != base.get(k) for k in ('panels', 'completion', 'sticky_probability', 'startup_noops'))
    if changed:
        kind = profile['panel_contract']['reusable_kind']
        summary = {'reusable_starts': profile['panels'][kind],
                   'protected_fold_sizes': {name:[len(fold) for fold in folds]
                       for name,folds in profile['panels'].items() if name != kind},
                   'completion': profile['completion'],
                   'sticky_probability': profile['sticky_probability'], 'startup_noops': profile['startup_noops']}
        # The authoritative effective values accompany the original methodological
        # instructions; unrelated instrument, repair and hypothesis rules survive.
        for name in ('AGENTS.md', 'RUN.md', 'TOOLS.md'):
            if name in result:
                result[name] += ('\n\n## Configured conditions\n\n'
                    'These effective distribution, dynamics and completion rules supersede '
                    'their default values in the method instructions. Protected start seeds remain private.\n'
                    + json.dumps(summary, indent=2) + '\n')
    return result
