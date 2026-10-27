"""Read committed recipes; no simulator, model, registry or runtime startup.

Write the bounded catalog/projection inventory next to this script. Acceptance
by a compiler is deliberately not labelled historical or behavioral parity.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

from jaxatari_harness.capabilities.evaluations import Evaluations
from jaxatari_harness.configuration import compile_run, restore_recipe, split_recipe
from jaxatari_harness.recipes import PROFILE_ROOT, catalog, resolve


def main():
    root = PROFILE_ROOT.parents[1]
    entries = catalog(PROFILE_ROOT)
    counts, changes, fields = Counter(), Counter(), Counter()
    rows = []
    compared = (
        'backend', 'controller', 'public_api', 'capabilities', 'policy_format',
        'selection', 'action_repeat', 'sticky_probability', 'startup_noops',
        'native_seed_mapping', 'learning_seconds', 'learning_native_frames',
        'panels', 'completion', 'research_artifacts_required', 'history_capacity',
        'learner_context', 'asynchronous_evaluation', 'evaluation_protocol',
        'journal_contract', 'return_aggregation', 'resource_contract',
    )
    for name in sorted(entries):
        recipe = resolve(name, model='gpt-6.1-sol', reasoning_effort='xhigh',
                         profile_root=PROFILE_ROOT)
        p = recipe.as_dict()['profile']
        fields.update(p.keys())
        parts = split_recipe(recipe)
        exact = restore_recipe(parts) == recipe
        counts['resolved'] += 1
        counts['exact_restore'] += exact
        row = {'id': name, 'recipe_sha256': recipe.sha256,
               'public_api': p['public_api'], 'backend': p['backend'],
               'controller': p['controller'], 'exact_restore': exact}
        try:
            generated = compile_run(parts['run']).as_dict()['profile']
        except (ValueError, KeyError, FileNotFoundError) as error:
            counts['rejected_projection'] += 1
            row.update(projection_accepted=False, reason=str(error))
        else:
            counts['accepted_projection'] += 1
            changed = []
            for key in compared:
                a, b = p.get(key), generated.get(key)
                if key == 'learner_context':
                    a = {k: v for k, v in (a or {}).items() if k != 'assets'}
                    b = {k: v for k, v in (b or {}).items() if k != 'assets'}
                if a != b:
                    changed.append(key)
                    changes[key] += 1
            row.update(projection_accepted=True, changed_selected_fields=changed)
        rows.append(row)

    # Constructor-only protocol check: it explicitly creates no worker pool.
    example = resolve('study-experiment-free-seaquest-fixed0-v2',
                      model='gpt-6.1-sol', reasoning_effort='xhigh')
    protocol_example = {}
    for label, recipe in [('original', example),
                          ('compiled_projection', compile_run(split_recipe(example)['run']))]:
        p = recipe.as_dict()['profile']
        evaluation = Evaluations(SimpleNamespace(profile=p, protected_folds=False), None)
        protocol_example[label] = {
            'declared_protocol': p.get('evaluation_protocol'),
            'retained_jobs': evaluation.retained_jobs,
            'horizon_request_field': evaluation.limit_key,
            'episode_count_field': evaluation.count_key,
            'worker_pool_created': evaluation.pool is not None,
        }

    source_files = [
        'configs/scaffolds/catalog.json', 'src/jaxatari_harness/recipes.py',
        'src/jaxatari_harness/configuration.py', 'src/jaxatari_harness/simple_capsule.py',
        'src/jaxatari_harness/broker.py',
        'src/jaxatari_harness/capabilities/evaluations.py',
        'src/jaxatari_harness/capabilities/interaction.py',
    ]
    uncatalogued = sorted(p.stem for p in PROFILE_ROOT.glob('*.json')
                          if p.stem != 'catalog' and p.stem not in entries)
    result = {
        'scope': 'Static recipe resolution/projection and resource-free constructor inspection; '
                 'not execution qualification or equivalence proof. Fixed model/reasoning are '
                 'audit inputs, not a claim about every historical learner.',
        'branch': subprocess.check_output(['git', 'branch', '--show-current'], cwd=root, text=True).strip(),
        'inspected_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
        'source_sha256': {path: sha256((root / path).read_bytes()).hexdigest() for path in source_files},
        'counts': dict(counts), 'profile_json_files': len(entries) + len(uncatalogued),
        'uncatalogued_profile_files': uncatalogued,
        'profile_field_occurrences': dict(sorted(fields.items())),
        'compared_fields': list(compared),
        'changed_selected_fields_among_accepted': dict(sorted(changes.items())),
        'protocol_example': protocol_example, 'profiles': rows,
    }
    target = Path(__file__).with_name('AUDIT.json')
    target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: result[k] for k in (
        'counts', 'profile_json_files', 'changed_selected_fields_among_accepted',
        'protocol_example', 'profile_field_occurrences')}, indent=2))


if __name__ == '__main__':
    main()
