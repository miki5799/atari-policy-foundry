"""Pinned Pi method declarations and public exports; stdlib/source-only checks."""
import ast
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
PROFILES = ROOT / 'configs/scaffolds'
PREFIX = 'research/jaxatari/scaffolds/'
PINS = {
    'pi-v1-frostbite-source-v1': '7b4f7a75c9e62e84a32317db5c286508e3c8247f',
    'pi-events-v2-frostbite-source-v1': '87e8df5097cc5220bb3b664edbe36aadaabf78ec',
    'pi-foundation-frostbite-source-v1': 'fd486b4123f311013165729f5a72da6d80f045a0',
}


@lru_cache(None)
def source(commit, path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', commit + ':' + path])


def declared(name):
    return json.loads((PROFILES / (name + '.json')).read_text())


def source_function(commit, path, name, namespace=None):
    """Compile just a pure function or the inert export; never SDK/start code."""
    namespace = {} if namespace is None else namespace
    tree = ast.parse(source(commit, path))
    node = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), path, 'exec'), namespace)
    return namespace[name]


def defaults(commit, path, function):
    tree = ast.parse(source(commit, path))
    node = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == function)
    # Resource defaults under test are literals. The unrelated operations-only
    # history quota uses arithmetic and is deliberately outside this profile.
    return {argument.arg: ast.literal_eval(value) for argument, value in
            zip(node.args.kwonlyargs, node.args.kw_defaults) if isinstance(value, ast.Constant)}


class PiProfiles(unittest.TestCase):
    def test_exact_public_templates_provenance_and_matrix_compositions(self):
        for name, commit in PINS.items():
            with self.subTest(profile=name):
                profile = declared(name)
                assets = PROFILES / 'assets' / name
                provenance = json.loads((assets / 'PROVENANCE.json').read_text())
                self.assertEqual(provenance['source_commit'], commit)
                self.assertEqual(provenance['profile_id'], profile['id'])
                self.assertEqual(profile['capsule']['public_files'], provenance['public_files'])
                records = list(provenance['files'].items()) + [(None, value) for key, value in provenance.items()
                    if key.startswith('source_') and isinstance(value, dict)]
                for filename, record in records:
                    original = source(commit, record['source_path'])
                    self.assertEqual(sha256(original).hexdigest(), record['sha256'])
                    if filename: self.assertEqual((assets / filename).read_bytes(), original)
                tree = ast.parse(source(commit, PREFIX + 'prepare.py'))
                exports = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                               and any(isinstance(target, ast.Name) and target.id == 'PUBLIC_FILES'
                                       for target in node.targets))
                self.assertEqual(profile['capsule']['public_files'], list(ast.literal_eval(exports)))
                self.assertNotIn('pi_pre_reservation_identity', profile['backend_options'])
                self.assertNotIn('pi_auth_source', profile['backend_options'])
                self.assertEqual(profile['readiness'], 'development-assembly-not-production-qualified')
                self.assertEqual(profile['backend'], 'pi')
                self.assertEqual(profile['backend_options']['broker_contract'],
                    {key: profile[key] for key in ('public_api', 'policy_format', 'capabilities')})
                self.assertNotIn('learner_context', profile)  # No Codex A32 adapter/catalog inherited.
                if 'conformance_equivalence' in provenance:
                    equivalence = provenance['conformance_equivalence']
                    for path in equivalence['paths']:
                        self.assertEqual(source(commit, path), source(equivalence['commit'], path))
        # Bounded events are a distinct private transport factor; public bytes
        # and gameplay remain unchanged between these two exact source strands.
        v1, v2 = [PROFILES / 'assets' / name for name in list(PINS)[:2]]
        for filename in declared(list(PINS)[0])['capsule']['public_files']:
            self.assertEqual((v1 / filename).read_bytes(), (v2 / filename).read_bytes())

    def test_exact_exporter_defaults_event_and_foundation_resource_contracts(self):
        for name, commit in PINS.items():
            with self.subTest(profile=name):
                profile = declared(name)
                original = json.loads(source(commit, profile['source_config']))
                foundation = name.startswith('pi-foundation')
                selected = defaults(commit, PREFIX + 'prepare.py', 'configuration' if foundation else 'export')
                self.assertEqual(profile['learning_native_frames'], selected['learning_frames'])
                self.assertEqual(profile['learning_seconds'], selected.get('safety_seconds', original['learning_seconds']))
                self.assertEqual(profile['action_repeat'], original['action_repeat'])
                self.assertEqual(profile['sticky_probability'], original['sticky_probability'])
                self.assertEqual(profile['final_timeout_seconds'], original['evaluation_episode_timeout_seconds'])
                self.assertEqual(profile['upstream_commit'], original['upstream_commit'])
                self.assertEqual(profile['native_seed_mapping'], 'v4-split-first')
                self.assertIsNone(profile['startup_noops'])
                options = profile['backend_options']
                self.assertEqual(options['provider'], 'openai-codex')
                self.assertNotIn('model', options)
                self.assertNotIn('reasoning_effort', options)
                if name.startswith('pi-v1'):
                    self.assertEqual(options['pi_adapter_revision'], 'foundry-pi-adapter-v1')
                    self.assertFalse(any(key.startswith('pi_event_') for key in options))
                else:
                    path = 'research/jaxatari/pi-adapter/event_contract.py'
                    quota = source_function(commit, path, 'profile')()
                    self.assertEqual(options['pi_event_contract'], quota)
                    self.assertEqual(options['pi_event_contract_sha256'], sha256(
                        json.dumps(quota, sort_keys=True, separators=(',', ':')).encode()).hexdigest())
                    self.assertEqual(options['pi_event_revision'], 'foundry-pi-events-v2.1')
                    self.assertEqual(options['pi_adapter_revision'], 'foundry-pi-adapter-event-v2.1')
                if foundation:
                    self.assertEqual(profile['source_exporter_contract'], 'foundation-v1')
                    storage = source_function(commit, PREFIX + 'common/storage_contract.py', 'profile',
                        {'MiB': 1024**2, 'GiB': 1024**3})(selected['learning_frames'])
                    scoring = source_function(commit, PREFIX + 'common/scoring_contract.py', 'contract',
                        {'REVISION': 'jaxatari-bounded-raw-return-v1'})(selected['final_episode_frames'],
                                                                 selected['final_episode_frames'] // 4)
                    self.assertEqual(profile['storage_contract'], storage)
                    self.assertEqual(profile['scoring_contract'], scoring)
                    self.assertEqual(profile['storage_contract_sha256'], sha256(
                        json.dumps(storage, sort_keys=True, separators=(',', ':')).encode()).hexdigest())
                    self.assertEqual(profile['public_history_bytes'], storage['history_bytes'])
                    self.assertEqual(profile['final_panel_size'], selected['final_episodes'])
                    self.assertEqual(profile['final_max_decisions'] * 4, selected['final_episode_frames'])
                    self.assertEqual(profile['panels'], original['development_folds'])
                    self.assertEqual(profile['policy_format'], 'single-file')
                    self.assertEqual(profile['public_api'], 'baseline-a2')
                    self.assertEqual(profile['completion']['required_folds'], {'validation-a': 1, 'validation-b': 1})
                    self.assertEqual(profile['pi_foundation_revision'], 'jaxatari-foundation-pi.1')
                    self.assertEqual(profile['history_capacity'], 'bounded-durable-foundation')
                    self.assertEqual(profile['return_aggregation'], 'bounded-complete-panel-primary')
                else:
                    self.assertEqual(profile['final_max_decisions'], original['evaluation_max_decisions'])
                    self.assertEqual(profile['final_panel_size'], 20)
                    self.assertEqual(profile['panels'], {'development_pool': original['development_seeds']})
                    self.assertEqual(profile['history_capacity'], 'fixed-512mib')
                    self.assertEqual(profile['policy_format'], 'python-bundle')
                    self.assertEqual(profile['completion'], {'required_artifacts': [], 'required_folds': {}, 'stop_certificate': 'none'})

    def test_declared_values_render_exact_source_public_exports_without_runtime_inspection(self):
        """Compare only public rendering; original Pi inspector/start never runs.

        Root owns shared renderer admission. Foundation's exact final/storage
        rendering requirements are independently retained here and in provenance.
        """
        with tempfile.TemporaryDirectory() as directory:
            for name, commit in PINS.items():
                with self.subTest(profile=name):
                    profile = declared(name)
                    assets = PROFILES / 'assets' / name
                    original = json.loads(source(commit, profile['source_config']))
                    historical = Path(directory) / name / 'source'
                    historical.mkdir(parents=True)
                    for filename in (*profile['capsule']['public_files'], 'SCHEMA.md'):
                        path = historical / ('games/frostbite/' + filename if filename in ('GAME.md', 'SCHEMA.md') else 'template/' + filename)
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes((assets / filename).read_bytes())
                    foundation = name.startswith('pi-foundation')
                    namespace = {'BASE': historical, 'GAMES': ('frostbite',),
                        'PUBLIC_FILES': tuple(profile['capsule']['public_files']), 'Path': Path,
                        're': re, 'json': json, 'hashlib': hashlib, 'subprocess': subprocess}
                    config = deepcopy(original)
                    if foundation:
                        config.update(native_frame_budget=profile['learning_native_frames'],
                            learning_seconds=profile['learning_seconds'],
                            final_episode_native_frames=profile['final_episode_native_frames'],
                            final_panel_size=profile['final_panel_size'],storage_contract=profile['storage_contract'],
                            public_history_bytes=profile['public_history_bytes'])
                        namespace['configuration'] = lambda game, **resources: deepcopy(config)
                    else:
                        (historical / 'EXPERIMENT.json').write_text(json.dumps(original))
                    export = source_function(commit, PREFIX + 'prepare.py', 'export', namespace)
                    destination = Path(directory) / name / 'export'
                    # Pi settings affect only the disabled private metadata; the
                    # public loop is identical. Use its no-inspection Codex path.
                    with patch.object(subprocess, 'check_output', return_value=str(ROOT / '.git') + '\n'):
                        generated = export('frostbite', destination, 'source-parity-only')
                    self.assertEqual(generated['native_frame_budget'], profile['learning_native_frames'])
                    tokens = {'GAME': 'frostbite', 'NATIVE_FRAME_BUDGET': profile['learning_native_frames'],
                        'LEARNING_SECONDS': profile['learning_seconds'],
                        'SCHEMA': (assets / 'SCHEMA.md').read_text().strip(),
                        'PUBLIC_HISTORY_BYTES': profile['public_history_bytes']}
                    if foundation:
                        tokens.update(FINAL_EPISODE_NATIVE_FRAMES=profile['final_episode_native_frames'],
                                      FINAL_PANEL_SIZE=profile['final_panel_size'])
                    else:
                        tokens['DEVELOPMENT_SEEDS'] = ', '.join(map(str, profile['panels']['development_pool']))
                    for filename in profile['capsule']['public_files']:
                        text = (assets / filename).read_text()
                        for token, value in tokens.items(): text = text.replace('{{' + token + '}}', str(value))
                        exported = (destination / 'capsule' / filename).read_text()
                        if foundation and filename == 'TOOLS.md':
                            # Exact source-generated appendix, not an invented
                            # learner document or a silently reduced quota.
                            self.assertTrue(exported.startswith(text))
                            self.assertTrue(exported.endswith(json.dumps(profile['storage_contract'], sort_keys=True, indent=2) + '\n'))
                            self.assertIn('a3.2-bounded-storage.1 / foundry-bounded-storage-v1', exported)
                        else:
                            self.assertEqual(exported, text)
                    self.assertEqual(set(path.name for path in (destination / 'capsule').iterdir()), set(profile['capsule']['public_files']))
                    self.assertNotIn('pi_pre_reservation_identity', generated)


if __name__ == '__main__':
    unittest.main()
