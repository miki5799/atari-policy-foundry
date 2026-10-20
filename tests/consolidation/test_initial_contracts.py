"""Only new recipe isolation and lifecycle ordering; no model/game access."""
import unittest
from jaxatari_harness.recipes import resolve
from jaxatari_harness.execution import execute, FrozenPolicy


class InitialContracts(unittest.TestCase):
    def recipe(self, name):
        return resolve(name + '-frostbite-source-v1', model='gpt-6.1-sol', reasoning_effort='xhigh')

    def test_family_differences_survive_resolution(self):
        a, b = (self.recipe(n).as_dict()['profile'] for n in ('a2', 'v412'))
        self.assertEqual(a['sticky_probability'], .25)
        self.assertEqual(b['sticky_probability'], 0)
        self.assertIn('validation-a', a['panels'])
        self.assertEqual(b['panels']['development_pool'], list(range(24)))
        self.assertNotIn('repair', a['capabilities'])
        self.assertIn('repair', b['capabilities'])
        recipe = self.recipe('a2')
        before = recipe.sha256
        recipe.as_dict()['profile']['panels'].clear()
        self.assertEqual(recipe.sha256, before)
        with self.assertRaises(ValueError):
            resolve('../other', model='x', reasoning_effort='xhigh')

    def test_same_lifecycle_freezes_before_final_and_stops_on_failure(self):
        class Adapter:
            def __init__(self, fail=False): self.events=[]; self.fail=fail
            def prepare(self, recipe): self.events.append('prepare')
            def learn(self): self.events.append('learn')
            def freeze(self):
                self.events.append('freeze')
                if self.fail: raise ValueError('invalid policy')
                return FrozenPolicy('policy.py', '0'*64, 'single-file')
            def evaluate_final(self, policy): self.events.append('final'); return {'return': 1}
            def complete(self, policy, result): self.events.append('complete')
            def failed(self, phase, error): self.events.append('failed:'+phase)
            def close(self): self.events.append('close')
        for name in ('a2', 'v412'):
            a=Adapter(); execute(self.recipe(name), a)
            self.assertEqual(a.events, ['prepare','learn','freeze','final','complete','close'])
        a=Adapter(fail=True)
        with self.assertRaisesRegex(ValueError, 'invalid policy'): execute(self.recipe('a2'), a)
        self.assertEqual(a.events, ['prepare','learn','freeze','failed:freeze','close'])


class CatalogIdentity(unittest.TestCase):
    def test_registered_source_and_filename_cannot_be_substituted(self):
        import json
        from pathlib import Path
        import tempfile
        from jaxatari_harness.recipes import PROFILE_ROOT, catalog
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            declaration=json.loads((PROFILE_ROOT/'catalog.json').read_text())
            (root/'catalog.json').write_text(json.dumps(declaration))
            name='a2-frostbite-source-v1'
            profile=json.loads((PROFILE_ROOT/(name+'.json')).read_text())
            profile['source_commit']='0'*40
            (root/(name+'.json')).write_text(json.dumps(profile))
            with self.assertRaisesRegex(ValueError,'source commit'):
                resolve(name,model='fixture',reasoning_effort='fixture',profile_root=root)
            declaration['profiles'][name]['file']='../outside.json'
            (root/'catalog.json').write_text(json.dumps(declaration))
            with self.assertRaisesRegex(ValueError,'catalog entry'):catalog(root)

class SupportedContracts(unittest.TestCase):
    def test_unimplemented_or_inconsistent_contract_rejected_before_start(self):
        from jaxatari_harness.recipes import validate_profile
        base = resolve('a2-frostbite-source-v1', model='fixture', reasoning_effort='fixture').as_dict()['profile']
        for field, value in (('action_repeat', 2), ('startup_noops', 30),
                             ('selection', 'best-of-k'), ('backend', 'opencode'),
                             ('policy_format', 'python-bundle'),
                             ('capabilities', base['capabilities'] + ['checkpoints']),
                             ('learning_native_frames', True)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_profile({**base, field: value})

if __name__ == '__main__': unittest.main()
