"""Bounded source asset/export checks for the frozen 22 parents; no JAX/game/model/registry."""
import ast
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness.capsules import export
from jaxatari_harness.recipes import ResolvedRecipe, canonical

REPOSITORY = Path(__file__).resolve().parents[2]
PROFILES = REPOSITORY / 'configs/scaffolds'
BINDINGS = PROFILES / 'bindings'
PREFIX = 'research/jaxatari/scaffolds/'
SNAPSHOT = json.loads((BINDINGS / 'source-catalog-20261019.json').read_text())
MANIFEST = json.loads((BINDINGS / 'game-profile-bindings-20261019.json').read_text())


@lru_cache(None)
def source(commit, path):
    return subprocess.check_output(['git', '-C', str(REPOSITORY), 'show', f'{commit}:{path}'])


def literal(tree, name):
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def historical_exporter(parent_id, directory):
    parent = SNAPSHOT['parents'][parent_id]
    pin = parent['source_commit']
    data = source(pin, PREFIX + 'prepare.py')
    namespace = {'__file__': str(directory / 'prepare.py'), '__name__': 'historical_export_only'}
    directory.mkdir(parents=True)
    (directory / 'prepare.py').write_bytes(data)
    exec(compile(data, str(directory / 'prepare.py'), 'exec'), namespace)
    for name in namespace['PUBLIC_FILES']:
        if name == 'GAME.md': continue
        target = directory / 'template' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source(pin, PREFIX + 'template/' + name))
    shared = parent['source_config'] == PREFIX + 'EXPERIMENT.json'
    if shared: (directory / 'EXPERIMENT.json').write_bytes(source(pin, parent['source_config']))
    for game in namespace['GAMES']:
        game_dir = directory / 'games' / game
        game_dir.mkdir(parents=True)
        for name in (('GAME.md', 'SCHEMA.md') if shared else ('GAME.md', 'SCHEMA.md', 'EXPERIMENT.json')):
            (game_dir / name).write_bytes(source(pin, PREFIX + 'games/' + game + '/' + name))
    return namespace


class GameProfileBindings(unittest.TestCase):
    def test_every_exporter_allowed_binding_and_capsule_matches_exact_source(self):
        """Original export() is the oracle, including shared-config families."""
        generated = {item['profile_id']: item for item in MANIFEST['generated']}
        expected = set()
        self.assertEqual(len(SNAPSHOT['catalog']['profiles']), 22)
        self.assertEqual(len(generated), 84)
        self.assertEqual(MANIFEST['blocked'], [])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for parent_id, entry in SNAPSHOT['catalog']['profiles'].items():
                namespace = historical_exporter(parent_id, root / parent_id / 'source')
                pin = entry['source_commit']
                self.assertEqual(list(namespace['GAMES']), MANIFEST['parents'][parent_id]['games'])
                for game in namespace['GAMES']:
                    if game == 'frostbite': continue
                    name = parent_id.replace('-frostbite-', '-' + game + '-')
                    expected.add(name)
                    with self.subTest(profile=name):
                        item = generated[name]
                        profile_path = PROFILES / item['profile']
                        declared = json.loads(profile_path.read_text())
                        assets = PROFILES / 'assets' / name
                        provenance = json.loads((assets / 'PROVENANCE.json').read_text())
                        self.assertEqual((declared['id'], declared['source_commit']), (name, pin))
                        self.assertEqual(sha256(profile_path.read_bytes()).hexdigest(), item['profile_sha256'])
                        self.assertEqual((provenance['profile_id'], provenance['source_commit']), (name, pin))
                        self.assertEqual(declared['capsule']['public_files'], list(namespace['PUBLIC_FILES']))
                        for filename, record in {**provenance['files'], **provenance.get('trusted_files', {})}.items():
                            content = source(pin, record['source_path'])
                            self.assertEqual((assets / filename).read_bytes(), content)
                            self.assertEqual(sha256(content).hexdigest(), record['sha256'])
                        for field, record in provenance.items():
                            if field.startswith('source_') and isinstance(record, dict) and 'source_path' in record:
                                content = source(pin, record['source_path'])
                                self.assertEqual(sha256(content).hexdigest(), record['sha256'])
                                if 'asset' in record: self.assertEqual((assets / record['asset']).read_bytes(), content)
                        original = root / name / 'original'
                        # Only substitutes a path written into private config.
                        if 'subprocess' in namespace:
                            with patch.object(namespace['subprocess'], 'check_output', return_value=str(REPOSITORY / '.git') + '\n'):
                                effective = namespace['export'](game, original, 'binding-parity')
                        else:
                            effective = namespace['export'](game, original, 'binding-parity')
                        ignored = {'run_id', 'capsule_dir', 'private_dir', 'reservation_path',
                                   'codex_executable', 'learner_python', 'learner_auth_home'}
                        self.assertEqual({k: v for k, v in effective.items() if k not in ignored}, item['effective_source_config'])
                        recipe = ResolvedRecipe(canonical({'schema_version': 1, 'profile': declared,
                            'model': 'not-exported', 'reasoning_effort': 'not-exported'}))
                        # Root owns registration; this test isolates asset export.
                        with patch('jaxatari_harness.capsules.catalog', return_value={name: {
                                'file': name + '.json', 'source_commit': pin}}):
                            capsule = root / name / 'common-capsule'
                            actual = export(recipe, capsule)
                        self.assertEqual(actual, item['capsule_manifest'])
                        self.assertEqual(actual, json.loads((original / 'capsule-manifest.json').read_text()))
                        self.assertEqual(set(actual), set(namespace['PUBLIC_FILES']))
                        self.assertNotIn('SOURCE_CONFIG.json', actual)
                        for filename in actual:
                            self.assertEqual((capsule / filename).read_bytes(), (original / 'capsule' / filename).read_bytes())
        self.assertEqual(set(generated), expected)
        for excluded in MANIFEST['excluded']:
            name = excluded['parent_profile'].replace('-frostbite-', '-' + excluded['game'] + '-')
            self.assertNotIn(name, generated)

    def test_game_defaults_and_distinct_final_contracts_preserve_parent_method(self):
        variable = {'id', 'source_config', 'game', 'capsule', 'learning_seconds', 'learning_native_frames',
                    'final_max_decisions', 'final_timeout_seconds', 'upstream_commit', 'panels',
                    'action_repeat', 'sticky_probability', 'startup_noops', 'native_seed_mapping',
                    'final_panel_contract', 'final_panel_size', 'hns_reference'}
        fixed = set()
        for item in MANIFEST['generated']:
            name, pin = item['profile_id'], item['source_commit']
            with self.subTest(profile=name):
                declared = json.loads((PROFILES / item['profile']).read_text())
                parent = SNAPSHOT['parents'][item['parent_profile']]
                config = item['effective_source_config']
                self.assertEqual({k: v for k, v in declared.items() if k not in variable},
                                 {k: v for k, v in parent.items() if k not in variable})
                expected_capsule = deepcopy(parent['capsule'])
                expected_capsule['assets'] = name
                self.assertEqual(declared['capsule'], expected_capsule)
                for field, old in (('learning_seconds', 'learning_seconds'), ('learning_native_frames', 'native_frame_budget'),
                                   ('final_max_decisions', 'evaluation_max_decisions'),
                                   ('final_timeout_seconds', 'evaluation_episode_timeout_seconds'), ('upstream_commit', 'upstream_commit')):
                    self.assertEqual(declared[field], config[old])
                for field in ('action_repeat', 'sticky_probability', 'native_seed_mapping'):
                    self.assertEqual(declared[field], config.get(field, parent[field]))
                if 'development_folds' in config:
                    self.assertEqual(declared['panels'], config['development_folds'])
                else:
                    reusable = 'development_pool' if 'development_pool' in parent['panels'] else 'exploration'
                    self.assertEqual(declared['panels'], {reusable: config['development_seeds']})
                if config['evaluation_seeds'] == [0]:
                    fixed.add(name)
                    self.assertEqual((declared['game'], declared['sticky_probability'], declared['final_panel_size']), ('kangaroo', 0, 1))
                    self.assertEqual(declared['final_panel_contract'], {
                        'kind': 'historical-fixed', 'seeds': [0], 'allow_development_overlap': True})
                    self.assertEqual(item['admission'], 'pending-historical-fixed-final-support')
                else:
                    self.assertIsNone(config['evaluation_seeds'])
                    self.assertEqual(declared['final_panel_size'], parent['final_panel_size'])
                    self.assertEqual(declared['final_panel_contract'], {'kind': 'fresh'})
                    self.assertEqual(item['admission'], 'candidate-pending-root-review')
                if 'hns_reference' in declared:
                    supervisor = ast.parse(source(pin, PREFIX + 'common/supervisor.py'))
                    random, human = literal(supervisor, 'HNS_REFERENCES')[declared['game']]
                    self.assertEqual(declared['hns_reference'], {'random': random, 'human': human,
                        'source': literal(supervisor, 'HNS_REFERENCE_SOURCE')})
                    self.assertEqual(declared['startup_noops'], {**config['random_noop_start'], 'seed_xor': 0xA57A2026})
        self.assertEqual(fixed, {v + '-kangaroo-source-v1' for v in ('v412', 'v413', 'v414', 'v42', 'a3', 'a31', 'a32')})
        for variant in ('v5', 'v512', 'v52'):
            profile = json.loads((PROFILES / (variant + '-kangaroo-source-v1.json')).read_text())
            self.assertEqual(profile['final_panel_contract'], {'kind': 'fresh'})
        # These source exporters do not admit Asterix. Its later source pin is separate.
        self.assertFalse(any(item['game'] == 'asterix' for item in MANIFEST['generated']))


if __name__ == '__main__':
    unittest.main()
