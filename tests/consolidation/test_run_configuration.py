"""New scientific interface: lossless evidence, enforced boundaries, separate lifecycle.

All writes are temporary. No learner, simulator, real registry or game frames.
"""
from copy import deepcopy
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from jaxatari_harness.configuration import (
    ROOT, compile_run, digest, split_recipe, restore_recipe, validate_run, validate_evaluation)
from jaxatari_harness.capsules import export
from jaxatari_harness import assessments, preparation, storage
from jaxatari_harness.recipes import ResolvedRecipe, canonical


def config(method='interactive'):
    return {'task': {'game': 'seaquest', 'starts': [0]},
        'learner': {'model': 'gpt-6.1-sol', 'reasoning': 'xhigh'},
        'method': {'profile': method}, 'budget': {'frames': 1000000}}


class Configuration(unittest.TestCase):
    def test_historical_profiles_roundtrip_and_changed_views_are_rejected(self):
        # Every catalogued contract, not just a template that mirrors the new compiler.
        for path in (ROOT/'configs/scaffolds').glob('*.json'):
            if path.name == 'catalog.json':
                continue
            recipe = {'schema_version': 1, 'profile': json.loads(path.read_text()),
                'model': 'fixture-model', 'reasoning_effort': 'fixture-effort'}
            with self.subTest(profile=path.name):
                parts = split_recipe(recipe)
                self.assertEqual(restore_recipe(parts).as_dict(), recipe)
                parts['run']['budget']['frames'] += 4
                with self.assertRaisesRegex(ValueError, 'view changed'):
                    restore_recipe(parts)

    def test_closed_scientific_inputs_and_distinct_evaluation_protocol(self):
        for field in ('study_id', 'source_commit', 'history_capacity', 'policy_format', 'final_panel_size'):
            value = config(); value[field] = 'obsolete'
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_run(value)
        for value in ({'starts': {'fresh': True}, 'frames': 800000},
                      {'starts': {'fresh': 20}, 'frames': 7},
                      {'starts': {'fresh': 20}, 'frames': 800000, 'timeout': 30}):
            with self.assertRaises(ValueError):
                validate_evaluation(value)
        value = config(); value['method']['validation'] = {'validation-a': [[0]], 'validation-b': [[1]]}
        with self.assertRaisesRegex(ValueError, 'disjoint'):
            compile_run(value)
        self.assertEqual(set(split_recipe(compile_run(config()))['run']), {'task','learner','method','budget'})

    def test_generated_capsules_context_and_interaction_are_consistent(self):
        from jaxatari_harness.backends.codex_context import validate_contract
        from jaxatari_harness.capabilities.interaction import InteractionBoundary
        with tempfile.TemporaryDirectory() as temp:
            for name in ('interactive', 'rollout', 'sessions', 'system-identification'):
                value = config(name)
                if name in ('sessions', 'system-identification'):
                    value['task']['game'] = 'frostbite'
                if name == 'system-identification':
                    value['method']['validation'] = {'model-validation': [[8,9,10,11]], 'promotion': [[16,17,18,19]]}
                if name == 'rollout':
                    value['method']['rollout_frames'] = 40000
                recipe = compile_run(value)
                profile = recipe.as_dict()['profile']
                if name == 'sessions':
                    self.assertEqual(profile['capsule']['assets'], 'v302-frostbite-source-v1')
                    self.assertTrue(profile['asynchronous_evaluation'])
                    self.assertEqual(profile['evaluation_protocol'], 'pool-retained')
                    self.assertEqual(profile['history_capacity'], 'fixed-512mib')
                validate_contract(profile)
                capsule = Path(temp)/name
                manifest = export(recipe, capsule)
                self.assertIn('environment.py', manifest)
                self.assertNotIn('final seeds', (capsule/'RUN.md').read_text().lower())
                spec = importlib.util.spec_from_file_location('fixture_client', capsule/'lab.py')
                module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
                self.assertEqual(module.STARTS, [0])
                (capsule/'policy.py').write_text('class Policy: pass')
                module.exchange = Mock(return_value={'ok':True, 'result':{}})
                with patch.dict(sys.modules, {'lab':module}):
                    spec = importlib.util.spec_from_file_location('fixture_environment', capsule/'environment.py')
                    environment = importlib.util.module_from_spec(spec); spec.loader.exec_module(environment)
                environment.evaluate()
                self.assertEqual(module.exchange.call_args.args[0]['seeds'], [0])
                if name == 'sessions':
                    module.exchange.return_value = {'ok': True, 'result': {'job': 'fixture', 'policy_sha256': 'a'*64}}
                    with patch.dict(sys.modules, {'lab': module}):
                        environment.submit_evaluation(seeds=[0], max_decisions=1)
                    self.assertEqual(module.exchange.call_args.args[0]['op'], 'evaluation')
                    self.assertEqual(module.exchange.call_args.args[0]['method'], 'submit')
                if name == 'rollout':
                    boundary = InteractionBoundary(profile['interaction_contract'])
                    self.assertEqual(module.ROLLOUT_DECISIONS, boundary.max_decisions)
                    broker = Mock()
                    request = {'op':'evaluate','source':'class Policy: pass','seeds':[0],'max_decisions':10000}
                    self.assertEqual(boundary.admit(broker,request,'fixture')['max_decisions'],10000)
                    with self.assertRaises(ValueError):
                        # Historical contrast still rejects a changed fixed horizon.
                        InteractionBoundary({**profile['interaction_contract'],'kind':'experiment-design-v1'})
                    with self.assertRaises(Exception):
                        boundary.admit(broker, {'op':'experiment','method':'open'}, 'fixture')

    def test_new_learning_run_never_calls_final_evaluator(self):
        from jaxatari_harness.autonomous import AutonomousRun, LearnerOutcome
        from jaxatari_harness.execution import FrozenPolicy
        evaluator = Mock()
        run = AutonomousRun(Path('/unused'), Mock(), evaluator, [])
        run.recipe = compile_run(config())
        run.outcome = LearnerOutcome(0, False)
        run.frozen = Path('/unused/frozen'); run.policy_manifest = {}
        with patch('jaxatari_harness.autonomous.verify_frozen_policy', return_value=True):
            result = run.evaluate_final(FrozenPolicy('/unused/policy.py', 'a'*64, 'single-file'))
        evaluator.evaluate.assert_not_called()
        self.assertEqual(result['scope'], 'learning-only')
        run.outcome = LearnerOutcome(1, False)
        with patch('jaxatari_harness.autonomous.verify_frozen_policy', return_value=True):
            result = run.evaluate_final(FrozenPolicy('/unused/policy.py', 'a'*64, 'single-file'))
        self.assertEqual(result['status'], 'completed_with_limitations')
        self.assertEqual(result['learner_status'], 'failed')

    def test_learning_lifecycle_closes_and_freezes_without_evaluation(self):
        from test_autonomous_assembly import Backend, SOURCE
        from test_shared_broker import ToyRuntime, Policy
        from jaxatari_harness.autonomous import AutonomousRun, LearnerOutcome
        from jaxatari_harness.execution import execute
        class RolloutBackend(Backend):
            def run(self, recipe, capsule, private, broker):
                (capsule/'policy.py').write_text(SOURCE)
                broker.public_dispatch({'op':'evaluate', 'source':SOURCE,
                    'seeds':[0], 'max_decisions':1}, 'rollout')
                return LearnerOutcome(0, False)
        with tempfile.TemporaryDirectory() as temp:
            for method in ('interactive', 'rollout', 'sessions', 'system-identification'):
                value = config(method)
                value['task']['game'] = 'frostbite'
                if method == 'rollout':
                    value['method']['rollout_frames'] = 4
                if method == 'system-identification':
                    value['method']['validation'] = {'model-validation':[[8]], 'promotion':[[16]]}
                recipe = compile_run(value)
                directory = Path(temp)/method
                evaluator = Mock()
                run = AutonomousRun(directory,
                    RolloutBackend() if method == 'rollout' else Backend(), evaluator, [],
                    runtime=ToyRuntime(), policy_factory=Policy,
                    identity_provider=lambda:{'upstream_commit':recipe.as_dict()['profile']['upstream_commit']})
                with self.subTest(method=method):
                    result = execute(recipe, run)
                    self.assertEqual(result['scope'], 'learning-only')
                    evaluator.evaluate.assert_not_called()
                    self.assertTrue(run.broker_closed)
                    self.assertTrue((run.frozen/'policy.py').is_file())
                    runtime = json.loads((directory/'runtime.json').read_text())
                    self.assertGreater(runtime['budget']['charged_native_frames'], 0)


def installation(root):
    local = root/'.local/jaxatari'; local.mkdir(parents=True)
    (root/'.runs').mkdir()
    storage.atomic_json(root/'.runs/index.json', {'schema':'foundry-run-index-v1','records':[]})
    storage.atomic_json(local/'run-registry.json', {'next_seed':100000000,'runs':{}})
    storage.atomic_json(local/'run-storage-routing.json', {'enabled':True,'closed':False,'cutover':True,
        'supported_sources': {'run': {'commit':'a'*40}, 'evaluation': {'commit':'a'*40}}})
    binary = root/'python'; binary.write_bytes(b'fixture interpreter')
    return binary


class ReservationAndEvaluation(unittest.TestCase):
    def test_packaged_run_route_compiles_and_reserves_without_a_checkout_or_final_seeds(self):
        from jaxatari_harness import runtime_package
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp).resolve()
            objects = base/'objects'; objects.mkdir()
            shutil.copytree(ROOT/'src', objects/'src')
            spec = json.loads((ROOT/'configs/runtime-package.json').read_text())
            profile = 'a32-seaquest-source-v1'
            for name in ['configs/runtime-package.json', spec['profile_catalog'],
                         f'configs/scaffolds/{profile}.json', *spec['tools']]:
                destination = objects/name; destination.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,destination)
            shutil.copytree(ROOT/f'configs/scaffolds/assets/{profile}',
                objects/f'configs/scaffolds/assets/{profile}')
            def git(*args):
                return subprocess.check_output(['git','-C',str(objects),*args],stderr=subprocess.PIPE)
            git('init','-q'); git('add','.')
            git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid',
                'commit','-qm','Synthetic run route fixture')
            commit = git('rev-parse','HEAD').decode().strip()
            root = base/'installation'; root.mkdir(); binary = installation(root)
            package = root/'.local/jaxatari/packages/run'
            receipt = runtime_package.build(objects,commit,[profile],package)
            try:
                route = {'commit':commit,'entrypoint':'tools/run.py',
                    'package_path':str(package.relative_to(root)),
                    'package_manifest_sha256':receipt['package_manifest_sha256']}
                routing = json.loads((root/'.local/jaxatari/run-storage-routing.json').read_text())
                routing['supported_sources'] = {'run':route}
                storage.atomic_json(root/'.local/jaxatari/run-storage-routing.json',routing)
                input_file = base/'run.json'; input_file.write_text(json.dumps(config()))
                result = subprocess.run([sys.executable,'-B',str(package/'tools/run.py'),
                    'reserve',str(input_file),'--run-id','packaged-learning','--learner',str(binary),
                    '--python',sys.executable],env=dict(os.environ,
                        JAXATARI_INSTALLATION_ROOT=str(root),PYTHONDONTWRITEBYTECODE='1'),
                    capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                reserved = Path(result.stdout.strip())
                self.assertEqual(json.loads((reserved/'reservation.json').read_text())['evaluation_seeds'],[])
                self.assertEqual(json.loads((root/'.local/jaxatari/run-registry.json').read_text())['next_seed'],100000000)
            finally:
                for path in [package,*package.rglob('*')]:
                    if path.is_dir():path.chmod(0o755)

    def test_learning_claims_no_final_seeds_and_binds_generated_records(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve(); binary = installation(root)
            recipe = compile_run(config())
            with patch.object(preparation,'qualified_source',return_value=(root,'a'*40)), \
                    patch.object(storage,'install_root',return_value=root):
                directory = preparation.reserve(recipe,'fixture-learning', executable=binary,python=binary)
                actual, record = preparation.load_reserved(directory)
                self.assertEqual(actual, recipe)
                self.assertEqual(record['evaluation_seeds'], [])
                registry = json.loads((root/'.local/jaxatari/run-registry.json').read_text())
                self.assertEqual(registry['next_seed'],100000000)
                self.assertNotIn('study_id',record)
                changed = json.loads((directory/'run-config.json').read_text())
                changed['budget']['frames'] += 4
                storage.atomic_json(directory/'run-config.json',changed)
                with self.assertRaisesRegex(ValueError,'configuration changed'):
                    preparation.load_reserved(directory)

    def test_evaluation_has_own_claim_preserves_parent_and_cannot_retry(self):
        from jaxatari_harness.policies.policy_bundle import freeze_policy
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve(); binary=installation(root)
            parent=root/'.runs/seaquest/parent'; parent.mkdir(parents=True)
            recipe=compile_run(config()).as_dict()
            storage.atomic_json(parent/'recipe.json',recipe)
            capsule=parent/'capsule';capsule.mkdir()
            (capsule/'policy.py').write_text('class Policy:\n def act(self, obs): return 0\n')
            frozen=parent/'private/frozen';frozen.parent.mkdir()
            manifest=freeze_policy(capsule,frozen,policy_contract='single-file')
            policy_hash=manifest['packed_sha256']
            storage.atomic_json(frozen/'freeze.json',{'recipe_sha256':digest(recipe),
                'policy_manifest':manifest,'policy_sha256':policy_hash})
            identity={'upstream_commit':'b'*40,'python_sha256':assessments._sha(binary),
                'packages':{},'files':{'/fixture/upstream/game.py':'c'*64}}
            storage.atomic_json(parent/'private/runtime-before.json',identity)
            original={str(p.relative_to(parent)):p.read_bytes() for p in parent.rglob('*') if p.is_file()}
            with patch.object(assessments,'qualified_source',return_value=(root,'a'*40)), \
                    patch.object(storage,'install_root',return_value=root), \
                    patch('jaxatari_harness.identity.snapshot',return_value=identity):
                directory=assessments.reserve({'starts':{'fresh':2},'frames':800000},
                    parent,'fixture-evaluation',python=binary)
                registry=json.loads((root/'.local/jaxatari/run-registry.json').read_text())
                self.assertEqual(registry['next_seed'],100000002)
                self.assertEqual(registry['runs']['fixture-evaluation']['evaluation_seeds'],[100000000,100000001])
                evaluator=Mock();evaluator.evaluate.return_value={'status':'completed','episodes':[]}
                result=assessments.execute(directory,evaluator=evaluator)
                self.assertEqual(result['status'],'completed')
                with self.assertRaisesRegex(ValueError,'already attempted'):
                    assessments.execute(directory,evaluator=evaluator)
                evaluator.evaluate.assert_called_once()
                self.assertEqual(original,{str(p.relative_to(parent)):p.read_bytes() for p in parent.rglob('*') if p.is_file()})
                diagnostic=assessments.reserve({'starts':{'development':[0]},'frames':800000},
                    parent,'fixture-diagnostic',python=binary)
                self.assertEqual(json.loads((root/'.local/jaxatari/run-registry.json').read_text())['next_seed'],100000002)
                with self.assertRaisesRegex(ValueError,'reusable'):
                    assessments.reserve({'starts':{'development':[99]},'frames':800000},
                        parent,'fixture-bad-diagnostic',python=binary)
                self.assertTrue(diagnostic.is_dir())


if __name__ == '__main__':
    unittest.main()
