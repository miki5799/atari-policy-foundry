"""Only new factorial contracts and seed/API differences; no model/native calls."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_experiment_profiles import NaturalRuntime, Policy, Evaluator, SOURCE
from jaxatari_harness.recipes import resolve, validate_profile
from jaxatari_harness.capsules import export
from jaxatari_harness.autonomous import AutonomousRun, LearnerOutcome
from jaxatari_harness.execution import execute
from jaxatari_harness.capabilities.experiments import ExperimentError
from jaxatari_harness.preparation import require_profile_route
ROOT=Path(__file__).resolve().parents[2]
NAMES=tuple(f'study-experiment-{arm}-{game}-{condition}-v2'
            for game in ('seaquest','frostbite','donkeykong')
            for condition in ('fixed0','broad8') for arm in ('free','rollout'))

class Backend:
    def prepare(self,*args):pass
    def run(self,recipe,capsule,private,broker):
        p=recipe.as_dict()['profile'];broad=p['seedbreadth_contract']['condition']=='broad8'
        source=Path(capsule)/'policy.py';source.write_text(SOURCE)
        assert not broker.protected_folds
        for request in ({'op':'evaluate','source':SOURCE,'seeds':[8],'max_decisions':25000},
                        {'op':'evaluate','source':SOURCE,'fold':'validation-a','max_decisions':25000}):
            before=broker.charged_frames
            try:broker.public_dispatch(request,'bad')
            except ExperimentError:pass
            else:raise AssertionError('unavailable seed or fold accepted')
            assert broker.charged_frames==before
        seed=7 if broad else 0
        if p['interaction_contract']['arm']=='free':
            sid=broker.public_dispatch({'op':'experiment','method':'open'},'open')['session']
            broker.public_dispatch({'op':'experiment','method':'reset','session':sid,'seed':seed},'reset')
            for request in ({'op':'experiment','method':'reset','session':sid,'seed':8},
                {'op':'evaluation','method':'submit','source':SOURCE,'seeds':[8]},
                {'op':'evaluation','method':'submit','source':SOURCE,'fold':'validation-a'}):
                try:broker.public_dispatch(request,'bad-async-or-reset')
                except ExperimentError:pass
                else:raise AssertionError('async/reset accepted unavailable seed or fold')
            job=broker.public_dispatch({'op':'evaluation','method':'submit','source':SOURCE,'seeds':[seed],'max_decisions':17},'ok-async')
            assert job['max_decisions']==17
        else:
            for request in ({'op':'experiment','method':'open'},
                    {'op':'evaluate','source':SOURCE,'seeds':[seed],'max_decisions':1}):
                try:broker.public_dispatch(request,'bad-rollout-capability')
                except ExperimentError:pass
                else:raise AssertionError('rollout interaction limit escaped')
        if not broad:
            try:broker.public_dispatch({'op':'evaluate','source':SOURCE,'seeds':[1],'max_decisions':25000},'bad-fixed')
            except ExperimentError:pass
            else:raise AssertionError('fixed condition accepted nonzero seed')
        broker.public_dispatch({'op':'evaluate','source':SOURCE,'seeds':[seed],'max_decisions':25000},'ok-sync')
        return LearnerOutcome(0,False)

class Finals(Evaluator):
    def evaluate(self,recipe,*args):
        d=super().evaluate(recipe,*args)
        if recipe.as_dict()['profile'].get('supplemental_final_development_seeds'):
            d['development_seed_diagnostic']={'expected_seeds':[0],'episodes':[{'seed':0,'return':99999.}]}
        return d

class SeedBreadth(unittest.TestCase):
    def test_twelve_exported_contracts_match_public_game_and_shared_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in NAMES:
                r=resolve(name,model='gpt-6.1-sol',reasoning_effort='xhigh');p=r.as_dict()['profile']
                capsule=Path(tmp)/name;export(r,capsule)
                self.assertEqual((p['learning_native_frames'],p['learning_seconds']),(1000000,7200))
                self.assertEqual(p['completion']['required_folds'],{})
                self.assertEqual(p['final_panel_size'],1 if p['game']=='donkeykong' else 20)
                for f in ('GAME.md','AGENTS.md'):
                    self.assertEqual((capsule/f).read_bytes(),(ROOT/f"configs/scaffolds/assets/a32-{p['game']}-source-v1"/f).read_bytes())
                for f in ('RUN.md','TOOLS.md'):
                    self.assertNotIn('King Kong',(capsule/f).read_text())
                    self.assertNotIn('validation-a',(capsule/f).read_text())
                modified=r.as_dict()['profile'];modified['panels']['exploration']=[99]
                with self.assertRaises(ValueError):validate_profile(modified)
                with self.assertRaises(ValueError):resolve(name,model='gpt-6-sol',reasoning_effort='xhigh')

    def test_twelve_contracts_enforce_seed_breadth_and_access_through_full_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in NAMES:
                recipe=resolve(name,model='gpt-6.1-sol',reasoning_effort='xhigh');p=recipe.as_dict()['profile']
                seeds=range(100000000,100000000+p['final_panel_size'])
                run=AutonomousRun(Path(tmp)/name,Backend(),Finals(),seeds,runtime=NaturalRuntime(),policy_factory=Policy,
                    identity_provider=lambda:{'upstream_commit':p['upstream_commit']})
                result=execute(recipe,run)
                self.assertEqual(result['scoring']['primary_mean'],5.)
                self.assertEqual(len(result['episodes']),p['final_panel_size'])
                self.assertEqual('development_seed_diagnostic' in result,p['game']!='donkeykong')
                self.assertTrue(run.broker_closed)

    def test_route_admits_only_new_profiles_and_original_contracts_unchanged(self):
        routes={'supported_sources':{'seedbreadth-access':{'commit':'new','admitted_profiles':list(NAMES)},
                                    'core':{'commit':'old','admitted_profiles':['old']}}}
        with patch.object(Path,'read_text',return_value=json.dumps(routes)):
            require_profile_route(Path('/unused'),'new',{'id':NAMES[0]})
            with self.assertRaises(ValueError):require_profile_route(Path('/unused'),'new',{'id':'old'})
        for game in ('seaquest','frostbite'):
            p=resolve(f'a32-{game}-source-v1',model='gpt-6.1-sol',reasoning_effort='xhigh').as_dict()['profile']
            self.assertEqual(p['panels']['exploration'],list(range(8)))
            self.assertEqual(p['completion']['required_folds'],{'validation-a':1,'validation-b':1})
