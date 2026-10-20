"""Single-start lifecycle and source preservation; no native frames/reservations."""
import json
from pathlib import Path
import tempfile
import unittest
from test_experiment_profiles import NaturalRuntime, Policy, Evaluator, SOURCE
from jaxatari_harness.recipes import resolve, validate_profile
from jaxatari_harness.capsules import export
from jaxatari_harness.autonomous import AutonomousRun, LearnerOutcome
from jaxatari_harness.execution import execute
from jaxatari_harness.capabilities.experiments import ExperimentError
from jaxatari_harness.preparation import require_profile_route
from unittest.mock import patch

NAMES = ('a32-kangaroo-deterministic-v1',
         'study-experiment-free-kangaroo-deterministic-v1',
         'study-experiment-rollout-kangaroo-deterministic-v1')

class Backend:
    def prepare(self, *args): pass
    def run(self, recipe, capsule, private, broker):
        (capsule/'policy.py').write_text(SOURCE)
        assert not broker.protected_folds
        assert broker.public_contract['folds'] == ['exploration']
        for fold in ('validation-a', 'validation-b'):
            for request in ({'op':'evaluate','fold':fold,'source':SOURCE},
                            {'op':'evaluation','method':'submit','fold':fold,'source':SOURCE}):
                try:
                    broker.public_dispatch(request, str(request))
                except ExperimentError: pass
                else: raise AssertionError('generalization fold accepted')
        request={'op':'evaluate','seeds':[0],'source':SOURCE,'max_decisions':25000}
        broker.public_dispatch(request,'development')
        if recipe.as_dict()['profile'].get('interaction_contract',{}).get('arm') != 'rollout':
            job=broker.public_dispatch({'op':'evaluation','method':'submit','seeds':[0],
                'source':SOURCE,'max_decisions':1},'async')
            assert job['job']
        return LearnerOutcome(0,False)

class DeterministicKangaroo(unittest.TestCase):
    def test_capsule_contract_and_single_final_without_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in NAMES:
                recipe=resolve(name,model='gpt-6.1-sol',reasoning_effort='xhigh')
                p=recipe.as_dict()['profile']
                self.assertEqual(p['final_panel_size'],1)
                self.assertEqual(p['panels'],{'exploration':[0]})
                self.assertEqual(p['completion']['required_folds'],{})
                capsule=Path(temp)/(name+'-preview');export(recipe,capsule)
                text=(capsule/'TOOLS.md').read_text()
                self.assertNotIn('validation-a',text)
                self.assertNotIn('validation-b',text)
                self.assertIn('exactly one final',(capsule/'RUN.md').read_text())
                run=AutonomousRun(Path(temp)/name,Backend(),Evaluator(),[100000000],
                    runtime=NaturalRuntime(),policy_factory=Policy,
                    identity_provider=lambda:{'synthetic':True,'upstream_commit':p['upstream_commit']})
                result=execute(recipe,run)
                self.assertEqual(len(result['final']['episodes']) if 'final' in result else len(result['episodes']),1)
                self.assertTrue(run.broker_closed)
                modified=json.loads(recipe.canonical_json)['profile'];modified['final_panel_size']=20
                with self.assertRaises(ValueError):validate_profile(modified)

    def test_historical_and_randomized_contracts_unchanged(self):
        for name, count in [('study-experiment-free-kangaroo-v1',20),
                            ('study-experiment-rollout-kangaroo-v1',20),
                            ('a2-kangaroo-source-v1',20),('v52-kangaroo-source-v1',20)]:
            p=resolve(name,model='gpt-6.1-sol',reasoning_effort='xhigh').as_dict()['profile']
            self.assertEqual(p['final_panel_size'],count)
            self.assertNotIn('deterministic_kangaroo_contract',p)

    def test_successor_admission_preserves_original_route(self):
        routes={'supported_sources':{'core':{'commit':'old','admitted_profiles':['old-profile']},
                                    'kangaroo':{'commit':'new','admitted_profiles':list(NAMES)}}}
        with patch.object(Path,'read_text',return_value=json.dumps(routes)):
            require_profile_route(Path('/unused'),'old',{'id':'old-profile'})
            require_profile_route(Path('/unused'),'new',{'id':NAMES[0]})
            with self.assertRaises(ValueError):require_profile_route(Path('/unused'),'new',{'id':'old-profile'})

    def test_dispatcher_only_redirects_future_recipes(self):
        import importlib.util
        path=Path(__file__).resolve().parents[2]/'tools/run_scaffold.py'
        spec=importlib.util.spec_from_file_location('kangaroo_dispatcher_test',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        for command in ('inspect','reserve','start'):
            family,args=module.future_start_route('core',[command,'study-experiment-free-kangaroo-v1'])
            self.assertEqual(family,'kangaroo')
            self.assertEqual(args[1],NAMES[1])
        for args in (['execute','/retained/run'], ['status','old-run']):
            self.assertEqual(module.future_start_route('core',args),('core',args))
        self.assertEqual(module.future_start_route('core',['start','a2-kangaroo-source-v1']),
                         ('core',['start','a2-kangaroo-source-v1']))
        with self.assertRaisesRegex(ValueError,'single-start successor'):
            module.future_start_route('standard',['start','--game','kangaroo'])
        self.assertEqual(module.future_start_route('standard',['continue','--from','parent']),
                         ('standard',['continue','--from','parent']))
