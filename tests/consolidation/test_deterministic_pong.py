"""Pong successor differences: synthetic interfaces/lifecycles, no native frames."""
from pathlib import Path
import json
import tempfile
import unittest
import importlib.util
from unittest.mock import patch
from test_autonomous_assembly import Backend as OriginalBackend, SOURCE
from test_experiment_profiles import NaturalRuntime, Policy
from jaxatari_harness.recipes import resolve, validate_profile
from jaxatari_harness.capsules import export
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.execution import execute
from jaxatari_harness.capabilities.experiments import ExperimentError
from jaxatari_harness.preparation import require_profile_route

FAMILIES=('v42','v412','v413','v414')
ROOT=Path(__file__).resolve().parents[2]

class Backend(OriginalBackend):
    def run(self, recipe, capsule, private, broker):
        assert not broker.protected_folds
        for fold in ('model-validation','promotion'):
            with unittest.TestCase().assertRaises(ExperimentError):
                broker.public_dispatch({'op':'evaluation','method':'submit','fold':fold,
                    'seeds':[0],'source':SOURCE,'max_steps':1,'max_decisions':1},fold)
        if broker.profile['public_api']=='classic-v4':
            for fold in ('model-validation','promotion'):
                with unittest.TestCase().assertRaises(ExperimentError):
                    broker.public_dispatch({'op':'evaluate','fold':fold,'source':SOURCE},fold)
            row=broker.public_dispatch({'op':'evaluate','seeds':[0],'source':SOURCE,'max_decisions':1},'development')
            assert len(row['episodes'])==1
        return super().run(recipe,capsule,private,broker)

class Evaluator:
    def evaluate(self,recipe,policy,seeds,output):
        assert len(seeds)==1
        return {'synthetic':True,'episodes':[{'seed':seeds[0],'status':'completed','outcome':'game_over','return':1.}]}

class DeterministicPong(unittest.TestCase):
    def test_four_source_specific_successors_export_and_finish_without_folds(self):
        with tempfile.TemporaryDirectory() as temp:
            for family in FAMILIES:
                name=f'{family}-pong-deterministic-v1'
                recipe=resolve(name,model='fixture',reasoning_effort='fixture');p=recipe.as_dict()['profile']
                kind='exploration' if family=='v42' else 'development_pool'
                self.assertEqual(p['panels'],{kind:[0]});self.assertEqual(p['final_panel_size'],1)
                self.assertEqual(p['completion']['required_folds'],{})
                capsule=Path(temp)/(family+'-preview');export(recipe,capsule)
                for file in ('RUN.md','TOOLS.md'):
                    self.assertIn('exactly one final episode',(capsule/file).read_text())
                self.assertNotIn('--fold model-validation',(capsule/'TOOLS.md').read_text())
                for file in ('GAME.md','environment.py','lab.py'):
                    self.assertEqual((capsule/file).read_bytes(),(ROOT/f'configs/scaffolds/assets/{family}-pong-source-v1'/file).read_bytes())
                run=AutonomousRun(Path(temp)/family,Backend(),Evaluator(),[100000000],
                    runtime=NaturalRuntime(),policy_factory=Policy,
                    identity_provider=lambda:{'synthetic':True,'upstream_commit':p['upstream_commit']})
                result=execute(recipe,run);self.assertEqual(len(result['episodes']),1);self.assertTrue(run.broker_closed)
                p['final_panel_size']=20
                with self.assertRaises(ValueError):validate_profile(p)

    def test_historical_and_randomized_pong_profiles_preserved(self):
        for family in (*FAMILIES,'v41','v5','v52'):
            p=resolve(f'{family}-pong-source-v1',model='fixture',reasoning_effort='fixture').as_dict()['profile']
            self.assertEqual(p['final_panel_size'],100 if family=='v5' else 20)
            self.assertNotIn('deterministic_pong_contract',p)

    def test_future_only_dispatch_and_separate_admission(self):
        spec=importlib.util.spec_from_file_location('pong_dispatch',ROOT/'tools/run_scaffold.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        for family in FAMILIES:
            for cmd in ('inspect','reserve','start'):
                self.assertEqual(module.future_start_route('core',[cmd,f'{family}-pong-source-v1']),
                    ('pong',[cmd,f'{family}-pong-deterministic-v1']))
        for args in (['execute','/retained/run'],['status','old-run'],['start','v41-pong-source-v1']):
            self.assertEqual(module.future_start_route('core',args),('core',args))
        with self.assertRaisesRegex(ValueError,'New deterministic Pong'):
            module.future_start_route('standard',['start','--game','pong'])
        routes={'supported_sources':{'core':{'commit':'old','admitted_profiles':['old']},
            'pong':{'commit':'new','admitted_profiles':['v42-pong-deterministic-v1']}}}
        with patch.object(Path,'read_text',return_value=json.dumps(routes)):
            require_profile_route(Path('/unused'),'old',{'id':'old'})
            require_profile_route(Path('/unused'),'new',{'id':'v42-pong-deterministic-v1'})
            with self.assertRaises(ValueError):require_profile_route(Path('/unused'),'new',{'id':'old'})
