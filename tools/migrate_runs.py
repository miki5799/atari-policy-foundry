#!/usr/bin/env python3
"""Give historical runs the current run format so the current tools can read them.

  plan                 list every historical run with a frozen policy and its derived contract
  apply [RUN ...]      write the current-format recipe.json, config.current.json (closest
                       current run config) and ATTENTION.md (differences); without
                       arguments, every run the triage gives a current configuration
  undo [RUN ...]       restore migrated runs as they were before apply (all if none named)
  reproduce RUN [N] [STICKY]
                       replay the N shortest recorded evaluation episodes under the
                       current runtime and compare returns and decision counts (default 1)

A migrated run keeps everything it had. Files the migration replaces move to
`legacy/` in the run directory. The derived contract carries what evaluation
needs (game, simulator commit, sticky actions, start protocol, development
starts); the learning conditions stay in the run's original config.json.
"""
from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from jaxatari_harness.configuration import compile_run, digest, startup_protocol  # noqa: E402
from jaxatari_harness.installation import install_root  # noqa: E402
from jaxatari_harness.recipes import ResolvedRecipe, canonical  # noqa: E402

STORE = install_root(ROOT) / '.runs'
TRIAGE = ROOT / 'research/jaxatari/coordination/framework-redesign-20261112/TRIAGE.jsonl'


def triage():
    """Triage rows by run path relative to the store (verdict, new_config, differences)."""
    rows = [json.loads(line) for line in TRIAGE.read_text().splitlines() if line.strip()]
    return {r['original_path'].split('/.runs/')[-1]: r for r in rows if r.get('original_path')}


def _triage_sticky(run):
    config = (triage().get(str(run.relative_to(STORE))) or {}).get('new_config') or {}
    return config.get('task', {}).get('sticky')


def _read(path):
    path = Path(path)
    if not path.exists() and Path(str(path) + '.gz').exists():
        return json.loads(gzip.decompress(Path(str(path) + '.gz').read_bytes()))
    return json.loads(path.read_text())


def _first(*values):
    return next((v for v in values if v is not None), None)


def historical_runs():
    for freeze in sorted(STORE.glob('*/*/private/frozen/freeze.json')):
        run = freeze.parents[2]
        recipe = run / 'recipe.json'
        if recipe.exists() and _read(recipe).get('schema_version') == 3:
            continue
        yield run


def derive(run):
    """The current-format contract of one historical run, with any open points."""
    config = _read(run / 'config.json')
    profiles = [_read(p).get('profile', {}) for p in (run / 'recipe.json', run / 'private/recipe.json')
                if p.exists() or Path(str(p) + '.gz').exists()]
    profile = profiles[0] if profiles else {}
    notes = []
    game = config['game']
    sticky = _first(config.get('sticky_probability'), profile.get('sticky_probability'))
    if sticky is None:
        # The learner's capsule (TOOLS.md) states it; the triage recorded it from there.
        sticky = _triage_sticky(run)
        notes.append('sticky probability from the learner capsule, not from config.json'
                     if sticky is not None else 'sticky probability not recorded; 0.0 assumed')
        sticky = 0.0 if sticky is None else sticky
    noops = _first(config.get('random_noop_start'), config.get('startup_noop_frames'),
                   profile.get('startup_noops'))
    if noops not in (None, 0):
        notes.append('learned with random no-op starts ' + json.dumps(noops)
                     + '; evaluation uses the current protocol unless configured otherwise')
    startup = startup_protocol(game, 'noops' if noops not in (None, 0) else 'none')
    if noops in (None, 0):
        startup['activation'] = None  # historical runs had no activation press
    folds = config.get('development_folds') or {}
    # 4.1.x runs recorded one reusable development pool instead of folds.
    train = folds.get('exploration') or folds.get('train') or config.get('development_seeds') or []
    validation = [panel for name, panels in folds.items() if name.startswith('validation')
                  for panel in panels]
    panels = {'train': list(train), **({'validation': validation} if validation else {})}
    # Start from the closest current configuration, so the contract has every field
    # the current tools read; then restore what the run actually had.
    current = (triage().get(str(run.relative_to(STORE))) or {}).get('new_config')
    if current is None:
        raise ValueError('no current configuration in the triage')
    contract = compile_run({k: v for k, v in current.items() if k != 'evaluation'}).contract
    learner = {key: value for key, value in {
        'model': _first(config.get('model'), profile.get('model')),
        'reasoning_effort': _first(config.get('reasoning_effort'), profile.get('reasoning_effort')),
        'learning_seconds': config.get('learning_seconds'),
        'learning_native_frames': config.get('native_frame_budget'),
    }.items() if value is not None}
    contract.update(learner, upstream_commit=config['upstream_commit'], sticky_probability=sticky,
                    startup=startup, panels=panels, policy_format='python-bundle',
                    migrated_from={'family': config.get('scaffold_version') or config.get('family'),
                                   'source_commit': config.get('source_commit'),
                                   'original_config': 'config.json'})
    return {'schema_version': 3, 'contract': contract}, notes


def apply(run):
    run = Path(run).resolve()
    recipe, notes = derive(run)
    legacy = run / 'legacy'
    legacy.mkdir(exist_ok=True)
    record = legacy / 'MIGRATION.json'
    first = not record.exists()
    if first:
        # What existed before the first apply, so undo restores exactly that.
        record.write_text(json.dumps({'existed': [name for name in (
            'recipe.json', 'private/frozen/policy-manifest.json', 'ATTENTION.md', 'config.current.json')
            if (run / name).exists()]}, indent=2) + '\n')
    for name in ('recipe.json', 'private/frozen/freeze.json'):
        source = run / name
        target = legacy / name.replace('private/frozen/', '')
        if first and source.exists():  # only originals, never an earlier migration's output
            shutil.copy2(source, target)
    if (run / 'recipe.json').exists():
        (run / 'recipe.json').unlink()
    (run / 'recipe.json').write_text(json.dumps(recipe, indent=2, sort_keys=True) + '\n')
    freeze_path = run / 'private/frozen/freeze.json'
    freeze = _read(freeze_path)
    freeze.setdefault('original_recipe_sha256', freeze.get('recipe_sha256'))
    freeze['recipe_sha256'] = digest(recipe)
    manifest_path = run / 'private/frozen/policy-manifest.json'
    if 'policy_manifest' not in freeze:
        if not manifest_path.exists():
            # Older freezes kept only the single policy file and its hash.
            policy = hashlib.sha256((run / 'private/frozen/policy.py').read_bytes()).hexdigest()
            if policy != freeze['policy_sha256']:
                raise ValueError('frozen policy does not match its recorded hash')
            manifest_path.write_text(json.dumps({'format': 'single-file', 'entrypoint': 'policy.py',
                'files': {'policy.py': policy}, 'packed_sha256': policy}, indent=2) + '\n')
        freeze['policy_manifest'] = json.loads(manifest_path.read_text())
    freeze_path.write_text(json.dumps(freeze, indent=2) + '\n')
    row = triage().get(str(run.relative_to(STORE))) or {}
    differences = row.get('learner_differences') or []
    notes = list(notes) + list(row.get('attention_notes') or [])
    if notes or differences:
        text = '# Attention\n\nThis run was recorded before the current framework and migrated to its format.\n'
        if differences:
            text += ('\nIts learning conditions differ from the closest current configuration '
                     '(`legacy/` and `config.json` hold the originals):\n\n'
                     + ''.join('- ' + d + '\n' for d in differences))
        if notes:
            text += '\nMigration notes:\n\n' + ''.join('- ' + n + '\n' for n in notes)
        (run / 'ATTENTION.md').write_text(text)
    if row.get('new_config'):
        (run / 'config.current.json').write_text(json.dumps(row['new_config'], indent=2) + '\n')
    return recipe, notes


def undo(run):
    """Restore a migrated run exactly as it was before the first apply."""
    run = Path(run).resolve()
    legacy = run / 'legacy'
    existed = set(json.loads((legacy / 'MIGRATION.json').read_text())['existed'])
    for name in ('recipe.json', 'private/frozen/freeze.json'):
        saved = legacy / Path(name).name
        if saved.exists():
            shutil.copy2(saved, run / name)
        elif name not in existed and (run / name).exists():
            (run / name).unlink()
    for name in ('private/frozen/policy-manifest.json', 'ATTENTION.md', 'config.current.json'):
        if name not in existed and (run / name).exists():
            (run / name).unlink()
    shutil.rmtree(legacy)


def migrated_runs():
    return sorted(p.parents[1] for p in STORE.glob('*/*/legacy/MIGRATION.json'))


def recorded_episodes(run):
    for path in (run / 'private/result.json', run / 'result.json'):
        try:
            episodes = _read(path).get('episodes')
        except (OSError, ValueError):
            continue
        if episodes:
            return [e for e in episodes if e.get('status') == 'completed']
    return []


def reproduce(run, count=1, sticky=None):
    """Replay recorded evaluation episodes; equal returns show equal observations and dynamics.

    sticky overrides the contract's value: a few historical final evaluations used
    a different sticky probability than learning.
    """
    from jaxatari_harness.evaluation import final_episode
    run = Path(run).resolve()
    recipe = _read(run / 'recipe.json') if (run / 'recipe.json').exists() else {}
    if recipe.get('schema_version') != 3:
        recipe, _ = derive(run)
    config = _read(run / 'config.json')
    frames = config.get('final_episode_native_frames', 800_000)
    contract = deepcopy(recipe['contract'])
    if sticky is not None:
        contract['sticky_probability'] = sticky
    contract.update(final_max_decisions=frames // contract['action_repeat'],
                    evaluation_contract={'metric': 'horizon_return', 'frames': frames})
    resolved = ResolvedRecipe(canonical({'schema_version': 3, 'contract': contract}))
    source = (run / 'private/frozen/policy.py').read_text()
    rows = []
    with tempfile.TemporaryDirectory() as scratch:
        episodes = sorted(recorded_episodes(run), key=lambda e: e.get('decisions') or 10**12)
        for episode in episodes[:count]:
            result = final_episode(resolved, source, episode['seed'], Path(scratch) / 'episode.json')
            rows.append({'seed': episode['seed'], 'recorded': episode['return'], 'replayed': result['return'],
                         'recorded_decisions': episode.get('decisions'), 'replayed_decisions': result['decisions'],
                         'match': result['return'] == episode['return']
                         and result['decisions'] == episode.get('decisions'),
                         **({'error': result['error']} if 'error' in result else {})})
    return rows


def main(argv):
    command, *args = argv or ['plan']
    if command == 'plan':
        for run in historical_runs():
            try:
                recipe, notes = derive(run)
                c = recipe['contract']
                print(run.relative_to(STORE), c['game'], c['sticky_probability'],
                      'noops' if c['startup']['noop_native_frames'] else 'none',
                      len(recorded_episodes(run)), '; '.join(notes))
            except Exception as error:
                print(run.relative_to(STORE), 'NOT MIGRATABLE', type(error).__name__, error)
    elif command == 'apply':
        kept = triage()
        # Every run with a current configuration, including those the triage would drop:
        # deleting runs is a separate decision.
        default = [r for r in historical_runs() if (kept.get(str(r.relative_to(STORE))) or {}).get('new_config')]
        for run in ([Path(a) for a in args] or default):
            print(run, json.dumps(apply(run)[1]))
    elif command == 'undo':
        for run in ([Path(a) for a in args] or migrated_runs()):
            undo(run)
            print(run, 'restored')
    elif command == 'reproduce':
        print(json.dumps(reproduce(Path(args[0]), int(args[1]) if len(args) > 1 else 1,
                                   float(args[2]) if len(args) > 2 else None), indent=2))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
