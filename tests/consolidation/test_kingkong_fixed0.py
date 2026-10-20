"""Fixed development access and separate final estimands; no native/model calls."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_experiment_profiles import NaturalRuntime, Policy, Evaluator, SOURCE
from jaxatari_harness.recipes import resolve, validate_profile
from jaxatari_harness.capsules import export
from jaxatari_harness.autonomous import AutonomousRun, LearnerOutcome
from jaxatari_harness.execution import execute, FrozenPolicy
from jaxatari_harness.capabilities.experiments import ExperimentError
from jaxatari_harness.evaluation import SubprocessFinalEvaluator
from jaxatari_harness.preparation import require_profile_route
from hashlib import sha256

NAMES=tuple(f'study-experiment-{arm}-kingkong-fixed0-v1' for arm in ('free','rollout'))

class Backend:
    def prepare(self,*args):pass
    def run(self,recipe,capsule,private,broker):
        (capsule/'policy.py').write_text(SOURCE)
        assert not broker.protected_folds
        for request in (
                {'op':'evaluate','source':SOURCE,'seeds':[1]},
                {'op':'evaluate','source':SOURCE,'fold':'validation-a'},
                {'op':'evaluate','source':SOURCE,'fold':'validation-b'}):
            before=broker.charged_frames
            try:broker.public_dispatch(request,'rejected')
            except ExperimentError:pass
            else:raise AssertionError('unavailable development start accepted')
            assert broker.charged_frames==before
        if recipe.as_dict()['profile']['interaction_contract']['arm']=='free':
            sid=broker.public_dispatch({'op':'experiment','method':'open'},'open')['session']
            try:broker.public_dispatch({'op':'experiment','method':'reset','session':sid,'seed':1},'bad-reset')
            except ExperimentError:pass
            else:raise AssertionError('interactive nonzero seed accepted')
            try:broker.public_dispatch({'op':'evaluation','method':'submit','source':SOURCE,'seeds':[1]},'bad-async')
            except ExperimentError:pass
            else:raise AssertionError('async nonzero seed accepted')
            try:broker.public_dispatch({'op':'evaluation','method':'submit','source':SOURCE,'fold':'validation-a'},'bad-async-fold')
            except ExperimentError:pass
            else:raise AssertionError('async protected fold accepted')
            submitted=broker.public_dispatch({'op':'evaluation','method':'submit','source':SOURCE,'seeds':[0],'max_decisions':17},'ok-async')
            assert submitted['max_decisions']==17
        broker.public_dispatch({'op':'evaluate','source':SOURCE,'seeds':[0],'max_decisions':25000},'ok')
        return LearnerOutcome(0,False)

class DiagnosticEvaluator(Evaluator):
    def evaluate(self,*args):
        result=super().evaluate(*args)
        result['development_seed_diagnostic']={'expected_seeds':[0],
            'episodes':[{'seed':0,'return':99999.,'status':'completed','outcome':'game_over'}]}
        return result

class FixedSeedKingKong(unittest.TestCase):
    def test_both_access_contracts_and_frozen_lifecycle(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in NAMES:
                recipe=resolve(name,model='gpt-6.1-sol',reasoning_effort='xhigh');p=recipe.as_dict()['profile']
                capsule=Path(temp)/(name+'-preview');export(recipe,capsule)
                self.assertEqual(p['panels'],{'exploration':[0]})
                self.assertEqual(p['completion']['required_folds'],{})
                self.assertNotIn('validation-a',(capsule/'TOOLS.md').read_text())
                self.assertIn('reported separately',(capsule/'RUN.md').read_text())
                original=Path(__file__).resolve().parents[2]/'configs/scaffolds/assets/study-experiment-free-kingkong-v1'
                for f in ('GAME.md','AGENTS.md'):
                    self.assertEqual((capsule/f).read_bytes(),(original/f).read_bytes())
                run=AutonomousRun(Path(temp)/name,Backend(),DiagnosticEvaluator(),range(100000000,100000020),
                    runtime=NaturalRuntime(),policy_factory=Policy,
                    identity_provider=lambda:{'synthetic':True,'upstream_commit':p['upstream_commit']})
                result=execute(recipe,run)
                self.assertEqual(result['scoring']['primary_mean'],5.)
                self.assertEqual(len(result['episodes']),20)
                self.assertEqual(result['development_seed_diagnostic']['episodes'][0]['return'],99999.)
                self.assertTrue(run.broker_closed)
                modified=recipe.as_dict()['profile'];modified['panels']['exploration']=[0,1]
                with self.assertRaises(ValueError):validate_profile(modified)

    def test_actual_final_driver_keeps_seed0_out_of_primary_mean(self):
        class Process:
            def __init__(self,command,**kwargs):
                seed=int(command[-2]);self.returncode=0;self.pid=123456789
                Path(command[-1]).write_text(json.dumps({'seed':seed,'return':99999. if seed==0 else 5.,
                    'status':'completed','outcome':'game_over','decisions':1,'native_frames':4}))
            def wait(self,**kwargs):return 0
        with tempfile.TemporaryDirectory() as temp:
            recipe=resolve(NAMES[0],model='gpt-6.1-sol',reasoning_effort='xhigh')
            policy=Path(temp)/'policy.py';policy.write_text(SOURCE)
            frozen=FrozenPolicy(str(policy),sha256(policy.read_bytes()).hexdigest(),'single-file')
            with patch('jaxatari_harness.evaluation.subprocess.Popen',side_effect=Process) as launch,patch('jaxatari_harness.evaluation.os.killpg'):
                result=SubprocessFinalEvaluator('/unused/python').evaluate(recipe,frozen,range(100000000,100000020),Path(temp)/'evaluation')
            self.assertEqual(launch.call_count,21)
            self.assertEqual(result['scoring']['primary_mean'],5.)
            self.assertEqual(result['development_seed_diagnostic']['episodes'][0]['seed'],0)
            panel=json.loads((Path(temp)/'evaluation/panel.json').read_text())
            self.assertEqual(panel['supplemental_development_seeds'],[0])
            self.assertNotIn(0,panel['seeds'])

    def test_route_is_separate_and_original_profiles_stay_multiseed(self):
        routes={'supported_sources':{'core':{'commit':'old','admitted_profiles':['old-profile']},
            'kingkong-fixed0':{'commit':'new','admitted_profiles':list(NAMES)}}}
        with patch.object(Path,'read_text',return_value=json.dumps(routes)):
            require_profile_route(Path('/unused'),'new',{'id':NAMES[0]})
            require_profile_route(Path('/unused'),'old',{'id':'old-profile'})
            with self.assertRaises(ValueError):require_profile_route(Path('/unused'),'new',{'id':'old-profile'})
        for arm in ('free','rollout'):
            p=resolve(f'study-experiment-{arm}-kingkong-v1',model='gpt-6.1-sol',reasoning_effort='xhigh').as_dict()['profile']
            self.assertEqual(p['panels']['exploration'],list(range(8)))
            self.assertEqual(p['completion']['required_folds'],{'validation-a':1,'validation-b':1})
