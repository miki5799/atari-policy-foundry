"""Acceptance of the new configuration, source and lifecycle boundaries.

Only temporary repositories/registries and synthetic learners/environments.
"""
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness import assessments, preparation, resources, storage
from jaxatari_harness.configuration import compile_run, digest, method_profile, method_names
from jaxatari_harness.capsules import export, render
from jaxatari_harness.execution import execute
from jaxatari_harness.autonomous import AutonomousRun, LearnerOutcome
from jaxatari_harness.operations import run_lease
from jaxatari_harness.recipes import ResolvedRecipe, canonical, validate_profile
from jaxatari_harness.runtime_package import available, build, publish, select, verify, MANIFEST

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = json.loads((Path(__file__).parent / 'fixtures/method_inventory.json').read_text())
MIGRATION = json.loads((Path(__file__).parent / 'fixtures/preset_migration.json').read_text())
SOURCE = 'class Policy:\n    def act(self, observation): return 1\n'


def config(method='a32', game='frostbite', **extra):
    return {'task': {'game': game}, 'learner': {'model': 'gpt-6.1-sol', 'reasoning': 'xhigh'},
            'experiment': {'profile': method}, **extra}


class ToyRuntime:
    def __init__(self): self.total_native_frames=0; self.max_decisions=100
    def reset(self, seed): self.index=0; self.last_start_noops=0; self.last_start_native_frames=0; self.startup_terminated=False; return {'episode_step':0,'objects':[]}
    def capture(self): return self.index, self.max_decisions
    def activate(self, state): self.index,self.max_decisions=state
    def step(self, action):
        self.index+=1; self.total_native_frames+=4
        done=self.index>=self.max_decisions
        return dict(observation={'episode_step':self.index,'objects':[]}, reward=action,
                    terminated=False,truncated=done,termination_reason='decision_guard' if done else None,
                    native_frames=4,episode_native_frames=self.index*4)
    def fork(self): return ToyRuntime()
    def start_noops(self, seed): return 0


class Policy:
    def __init__(self, source): pass
    def reset(self): pass
    def act(self, observation): return 1
    def close(self): pass


class Backend:
    def prepare(self, recipe, capsule, private): pass
    def run(self, recipe, capsule, private, broker):
        (capsule/'policy.py').write_text(SOURCE)
        for fold in broker.profile['completion']['required_folds']:
            broker.public_dispatch({'op':'evaluate','fold':fold,'source':SOURCE,'max_decisions':1}, fold)
        for artifact in broker.profile['completion']['required_artifacts']:
            (capsule/artifact).write_text('Synthetic changed research artifact')
        if broker.profile['completion']['stop_certificate'] == 'conditional':
            (capsule/'STOP.json').write_text(json.dumps({'decision':'stop','reason':'Fixture reason. '*10,
                'unresolved_high_value_uncertainties':[],'candidate_experiments':[]}))
        return LearnerOutcome(0, False)


class Methods(unittest.TestCase):
    def learning_config(self, case):
        # The frozen migration inventory predates explicit evaluation metrics.
        # These comparisons exercise its learning conditions only.
        return {**case['config'], 'evaluation': None}

    def test_shared_components_preserve_retained_contracts(self):
        for case in INVENTORY['cases']:
            if case['method'] not in method_names():
                continue
            with self.subTest(profile=case['former_profile']):
                p = method_profile(case['method'], case['game'])
                validate_profile(p)
                fields = {k:p[k] for k in INVENTORY['contract_fields'] if k in p}
                if case['method'] == 'v302' or p.get('information_contract'):
                    self.assertNotIn('evaluation_protocol', fields)
                    self.assertNotIn('completion_contract', fields)
                else:
                    self.assertEqual(digest(fields), case['contract_sha256'])

    def test_explicit_parameters_cover_all_former_learning_contracts(self):
        for case in MIGRATION['cases']:
            with self.subTest(profile=case['former_profile']):
                p = compile_run(self.learning_config(case)).as_dict()['profile']
                fields = {k:p[k] for k in MIGRATION['contract_fields'] if k in p}
                pc = fields['panel_contract'].copy()
                kind = pc['reusable_kind'];size = len(p['panels'][kind])
                protected = [len(f) for n,folds in p['panels'].items() if n!=kind for f in folds]
                pc.update(max_reusable_seeds=min(pc['max_reusable_seeds'],size),
                    max_selection_seeds=min(pc['max_selection_seeds'],size),
                    max_protected_seeds=min(pc['max_protected_seeds'],max(protected,default=0)))
                fields['panel_contract'] = pc
                protocol = p.get('evaluation_protocol', 'protected-retained' if kind=='exploration' else 'pool-persisted')
                fields['evaluation_protocol'] = 'retained' if protocol in ('pool-retained','protected-retained') else protocol
                if p.get('information_contract'):
                    self.assertNotIn('completion_contract', fields)
                else:
                    self.assertEqual(digest(fields),case['learning_contract_sha256'])

    def test_every_method_compiles_and_exports_with_new_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            for index, case in enumerate(MIGRATION['cases']):
                with self.subTest(profile=case['former_profile']):
                    recipe = compile_run(self.learning_config(case))
                    p = recipe.as_dict()['profile']
                    self.assertEqual((p['learning_seconds'],p['learning_native_frames']), (7200,case['config'].get('budget',{}).get('frames',1000000)))
                    self.assertEqual(compile_run(recipe.as_dict()['run']), recipe)
                    capsule = Path(folder)/str(index)
                    export(recipe, capsule)
                    for path in capsule.glob('*.py'): compile(path.read_text(),str(path),'exec')

    def test_new_game_requires_only_game_documents_and_binding_registration(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(ROOT/'configs', root/'configs')
            game = root/'configs/games/toygame';game.mkdir()
            for name in ('GAME.md','SCHEMA.md'):
                (game/name).write_text('Only the toy game public '+name)
            (game/'game.json').write_text(json.dumps({'runtime_class':'ToyGame','native_variation':True,'title':'Toy Game'}))
            with patch.object(resources,'ROOT',root):
                for method in ('a32','v302','v412','v414','v512','opencode-native','evaluate-blind'):
                    recipe = compile_run(config(method, 'toygame'))
                    capsule = root/method
                    export(recipe,capsule)
                    self.assertEqual((capsule/'GAME.md').read_text(),(game/'GAME.md').read_text())
                    self.assertIn('toygame', (capsule/'RUN.md').read_text().lower())
                    self.assertIn((game/'SCHEMA.md').read_text(),(capsule/'TOOLS.md').read_text())

    def test_overrides_feedback_context_randomness_and_budget_are_independent(self):
        value = config('a32', evaluation=None, learning={'variation':'native','breadth':16})
        value['task']['sticky']=.25
        value['learner']['context']='original'
        value['budget']={'frames':20000000}
        defaults=compile_run({'task':{'game':'frostbite'}}).as_dict()
        self.assertEqual(defaults['model'],'gpt-6.1-sol')
        recipe=compile_run(value);p=recipe.as_dict()['profile']
        self.assertEqual(len(p['panels']['exploration']),16)
        self.assertNotIn('learner_context',p)
        self.assertEqual(p['sticky_probability'],.25)
        self.assertEqual(p['learning_seconds'],7200)
        self.assertIsNone(recipe.as_dict()['run']['evaluation'])
        sets=[set(p['panels']['exploration']), *[set(g) for n,f in p['panels'].items() if n!='exploration' for g in f]]
        self.assertEqual(len(set.union(*sets)),sum(map(len,sets)))
        with tempfile.TemporaryDirectory() as folder:
            capsule=Path(folder)/'capsule';export(recipe,capsule)
            lab=(capsule/'lab.py').read_text()
            self.assertIn('STARTS',lab)
            values={};exec((capsule/'run_conditions.py').read_text(),values)
            self.assertEqual(values['STARTS'],tuple(range(16)))
            self.assertEqual(values['FOLDS'],('exploration','validation-a','validation-b'))
            conditions=(capsule/'CONDITIONS.md').read_text()
            self.assertIn('"validation-a": [4, 4]',conditions)
            self.assertIn('20000000 native simulation frames',conditions)
            self.assertNotIn(str(p['panels']['validation-a'][0]),conditions)
            self.assertNotIn('Sticky-action probability is zero.', (capsule/'TOOLS.md').read_text())
        fixed=config('free',learning={'variation':'fixed'})
        self.assertEqual(compile_run(fixed).as_dict()['profile']['panels']['exploration'],[0])
        for bad in ({'study':{}},{'budget':{'frames':True}},{'learner':{'model':'x','reasoning':'x','backend':'pi'}}):
            with self.assertRaises((ValueError,KeyError)):
                compile_run({**config(),**bad})
        with self.assertRaisesRegex(ValueError,'native seed variation'):
            compile_run(config(game='donkeykong',learning={'variation':'native','breadth':8}))

    def test_effective_conditions_drive_public_clients_without_prose_rewriting(self):
        import types
        from importlib.util import module_from_spec, spec_from_file_location
        cases = [config('v52',workflow={'validation':'none'},learning={'variation':'fixed'}),
                 config('v512',workflow={'validation':'none'},learning={'breadth':16}),
                 config('rollout',experiment={'profile':'rollout','rollout_frames':40000}),
                 config('v412',learning={'variation':'fixed'})]
        with tempfile.TemporaryDirectory() as folder:
            for index,value in enumerate(cases):
                recipe=compile_run(value);p=recipe.as_dict()['profile']
                capsule=Path(folder)/str(index);export(recipe,capsule)
                conditions=types.ModuleType('run_conditions')
                exec((capsule/'run_conditions.py').read_text(),conditions.__dict__)
                doc=(capsule/'CONDITIONS.md').read_text()
                self.assertNotIn('{{', ''.join(render(recipe).values()))
                if value.get('workflow',{}).get('validation')=='none':
                    self.assertEqual(conditions.FOLDS,('exploration',))
                    self.assertIn('No protected validation groups',doc)
                if p.get('interaction_contract',{}).get('arm')=='rollout':
                    self.assertEqual(conditions.ROLLOUT_DECISIONS,10000)
                    self.assertIn('40000 native frames',doc)
                with patch.dict(sys.modules,{'run_conditions':conditions}):
                    if p['policy_format']=='python-bundle':
                        env_spec=spec_from_file_location('environment',capsule/'environment.py')
                        env=module_from_spec(env_spec)
                        with patch.dict(sys.modules,{'environment':env}):
                            env_spec.loader.exec_module(env)
                            spec=spec_from_file_location('fixture_lab',capsule/'lab.py')
                            lab=module_from_spec(spec);spec.loader.exec_module(lab)
                        continue
                    spec=spec_from_file_location('fixture_lab',capsule/'lab.py')
                    lab=module_from_spec(spec);spec.loader.exec_module(lab)
                    if hasattr(lab,'build_parser'):
                        parser=lab.build_parser()
                        if value.get('workflow',{}).get('validation')=='none':
                            with self.assertRaises(SystemExit), patch('sys.stderr'):
                                parser.parse_args(['evaluate','--fold','promotion'])
                        if 'environment.py' in p['capsule']['public_files']:
                            env_spec=spec_from_file_location('fixture_environment',capsule/'environment.py')
                            env=module_from_spec(env_spec)
                            with patch.dict(sys.modules,{'lab':lab,'fixture_environment':env}):
                                env_spec.loader.exec_module(env)
        for name in ('evaluate-scalar','search-independent','opencode-journal'):
            with self.assertRaisesRegex(ValueError,'fixes validation'):
                compile_run(config(name,'kingkong',workflow={'validation':'none'}))
        journal=render(compile_run(config('opencode-journal')))['CONDITIONS.md']
        self.assertIn('python finish.py',journal)
        self.assertIn('research.submit',journal)

    def test_synthetic_learn_freeze_and_separate_evaluation(self):
        from jaxatari_harness.policies import verify_frozen_policy
        with tempfile.TemporaryDirectory() as folder:
            for method in ('a32','v302','v412','v414','v512'):
                recipe = compile_run(config(method,evaluation=None))
                identity={'synthetic':True,'upstream_commit':recipe.as_dict()['profile'].get('upstream_commit')}
                run=AutonomousRun(Path(folder)/method,Backend(),runtime=ToyRuntime(),
                    policy_factory=Policy,identity_provider=lambda:deepcopy(identity))
                result=execute(recipe,run)
                self.assertEqual(result['scope'],'learning-only')
                self.assertTrue(run.broker_closed)
                self.assertTrue(verify_frozen_policy(run.frozen,run.policy_manifest))
                self.assertEqual(json.loads((run.frozen/'freeze.json').read_text())['recipe_sha256'],recipe.sha256)


class Sources(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()/'installation';self.root.mkdir()
        for name in ('src/jaxatari_harness','configs/games','configs/methods','configs/learners','configs/scaffolds/templates'):
            shutil.copytree(ROOT/name,self.root/name,ignore=shutil.ignore_patterns('__pycache__'))
        (self.root/'tools').mkdir()
        for name in ('run.py','evaluate.py'):shutil.copyfile(ROOT/'tools'/name,self.root/'tools'/name)
        self.git('init','-b','main');self.git('config','user.name','Fixture');self.git('config','user.email','fixture@example.invalid');self.git('config','commit.gpgsign','false')
        (self.root/'.gitignore').write_text('.local/\n.runs/\n')
        self.git('add','.');self.git('commit','-qm','Fixture runtime')
        self.commit=self.git('rev-parse','HEAD')
        storage.atomic_json(self.root/'.local/jaxatari/run-registry.json',{'next_seed':100000000,'runs':{}})
        storage.atomic_json(self.root/'.runs/index.json',{'schema':'foundry-run-index-v1','records':[]})

    def git(self,*args):
        return subprocess.check_output(['git','-C',str(self.root),*args],stderr=subprocess.PIPE,text=True).strip()

    def test_main_snapshot_reuse_dirty_exclusion_and_fixed_tags(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            selected=list(pool.map(lambda _:select(self.root),range(2)))
        source,value=selected[0]
        self.assertEqual(source,selected[1][0]);self.assertEqual(value['source_commit'],self.commit)
        original=(source/'tools/run.py').read_bytes()
        (self.root/'tools/run.py').write_text('uncommitted and not executable')
        self.assertEqual(select(self.root)[0],source)
        self.assertEqual((source/'tools/run.py').read_bytes(),original)
        self.git('checkout','-b','work')
        self.git('add','.');self.git('commit','-qm','Work branch is not main')
        self.assertEqual(select(self.root)[1]['source_commit'],self.commit)
        self.git('checkout','main')
        (self.root/'configs/games/frostbite/game.json').write_text('{"runtime_class":"changed"}')
        self.git('add','configs/games/frostbite/game.json');self.git('commit','-qm','New main')
        self.assertNotEqual(select(self.root)[0],source)
        self.assertEqual((source/'tools/run.py').read_bytes(),original)
        result=publish(self.root,self.commit,'alternative-v1')
        explicit=select(self.root,'alternative-v1')[0]
        self.assertEqual(available(explicit)['source_commit'],self.commit)
        self.assertEqual(verify(explicit)['files'],value['files'])
        with self.assertRaises(ValueError):publish(self.root,self.commit,'alternative-v1')
        self.assertNotIn('research/', ''.join(value['files']))

    def test_snapshot_inspect_and_export_use_one_resolver_without_reservation(self):
        source,_=select(self.root)
        path=self.root/'example.json';path.write_text(json.dumps(config('v412',evaluation=None)))
        env={**os.environ,'JAXATARI_INSTALLATION_ROOT':str(self.root),'PYTHONDONTWRITEBYTECODE':'1'}
        result=subprocess.check_output([sys.executable,'-B',str(self.root/'tools/run.py'),'inspect',str(path)],env=env,text=True)
        resolved=json.loads(result)
        self.assertEqual(resolved,compile_run(config('v412',evaluation=None)).as_dict())
        output=self.root/'capsule'
        subprocess.check_output([sys.executable,'-B',str(self.root/'tools/run.py'),'export',str(path),str(output)],env=env,text=True)
        self.assertIn('repair',resolved['profile']['capabilities'])
        self.assertTrue((output/'environment.py').is_file())
        self.assertEqual(json.loads((self.root/'.local/jaxatari/run-registry.json').read_text())['runs'],{})

    def test_reservation_and_synthetic_registered_lifecycle_keep_registry_authority(self):
        source,_=select(self.root)
        recipe=compile_run(config('v412',evaluation=None))
        source_identity={'path':str(source),'manifest_sha256':sha256((source/MANIFEST).read_bytes()).hexdigest()}
        with patch.object(storage,'install_root',return_value=self.root), \
             patch.object(preparation,'qualified_source',return_value=(self.root,self.commit)), \
             patch.object(preparation,'_package_identity',return_value=source_identity), \
             patch('jaxatari_harness.configuration.compile_run',side_effect=AssertionError('resolution repeated after compilation')):
            directory=preparation.reserve(recipe,'toy-registered',executable=sys.executable,python=sys.executable)
            self.assertEqual(preparation.load_reserved(directory)[0],recipe)
            from jaxatari_harness.launcher import execute_directory
            identity={'synthetic':True,'upstream_commit':recipe.as_dict()['profile'].get('upstream_commit')}
            result=execute_directory(directory,backend=Backend(),runtime=ToyRuntime(),policy_factory=Policy,
                                     identity_provider=lambda:deepcopy(identity))
            self.assertEqual(result['status'],'completed')
            self.assertEqual(json.loads((directory/'terminal-report.json').read_text())['reporting_status'],'completed')
            self.assertTrue((directory/'config.json').is_file())
            self.assertTrue((self.root/'.local/jaxatari/run-slot-0.lock').is_file())
            self.assertFalse((directory/'private/recipe.json').exists())
            with self.assertRaisesRegex(ValueError,'already started'):
                preparation.load_reserved(directory)
            with self.assertRaises(storage.StorageError):
                preparation.reserve(recipe,'toy-registered',executable=sys.executable,python=sys.executable)
        index=json.loads((self.root/'.runs/index.json').read_text())
        self.assertEqual(index['records'][0]['registration_state'],'terminal')
        with run_lease(directory), self.assertRaisesRegex(ValueError,'execution owner'):
            with run_lease(directory):pass


class SeparateEvaluation(Sources):
    # Reuse only the disposable repository setup; source tests are not repeated.
    test_main_snapshot_reuse_dirty_exclusion_and_fixed_tags = None
    test_snapshot_inspect_and_export_use_one_resolver_without_reservation = None
    test_reservation_and_synthetic_registered_lifecycle_keep_registry_authority = None

    def test_full_registered_flow_and_failed_reservations_do_not_reuse_seeds(self):
        source,_=select(self.root)
        recipe=compile_run(config('v412', evaluation={'metric': 'horizon_return', 'starts': {'fresh': 3}, 'frames': 4}))
        source_identity={'path':str(source),'manifest_sha256':sha256((source/MANIFEST).read_bytes()).hexdigest()}
        identity={'upstream_commit':recipe.as_dict()['profile'].get('upstream_commit'),
                  'python_sha256':sha256(Path(sys.executable).read_bytes()).hexdigest(),
                  'packages':{}, 'files':{'/fixture/upstream/source.py':'a'*64}}
        class Evaluator:
            def evaluate(self, recipe, policy, seeds, output):
                return {'status':'completed','episodes':[{'seed':seed,'status':'completed','return':1} for seed in seeds]}
        with patch.object(storage,'install_root',return_value=self.root), \
             patch.object(preparation,'qualified_source',return_value=(self.root,self.commit)), \
             patch.object(assessments,'qualified_source',return_value=(self.root,self.commit)), \
             patch.object(preparation,'_package_identity',return_value=source_identity), \
             patch.object(assessments,'_package_identity',return_value=source_identity), \
             patch('jaxatari_harness.identity.snapshot',return_value=identity):
            directory=preparation.reserve(recipe,'toy-full',executable=sys.executable,python=sys.executable)
            from jaxatari_harness.launcher import execute_directory
            result=execute_directory(directory,backend=Backend(),runtime=ToyRuntime(),policy_factory=Policy,
                                     identity_provider=lambda:deepcopy(identity),evaluator=Evaluator())
            target=Path(json.loads((directory/'evaluation-link.json').read_text())['path'])
            seeds=json.loads((target/'reservation.json').read_text())['evaluation_seeds']
            self.assertEqual(seeds,[100000000,100000001,100000002])
            self.assertEqual(json.loads((target/'private/status.json').read_text())['state'],'completed')
            from test_run_metadata import actual_readers
            with actual_readers() as (_, _, _, dashboard):
                rows = dashboard.Dashboard(self.root).payload()['runs']
                row = next(r for r in rows if r['run_id'] == target.name)
                self.assertEqual(row['state'], 'completed')
                self.assertEqual(row['evaluation_total'], 3)
                self.assertEqual(row['model'], 'gpt-6.1-sol')
            with self.assertRaisesRegex(ValueError,'already attempted|binding changed'):
                assessments.execute(target,evaluator=Evaluator(),identity_provider=lambda:deepcopy(identity))
            with patch.object(storage,'register_run',side_effect=RuntimeError('publication failure')):
                with self.assertRaisesRegex(RuntimeError,'publication failure'):
                    assessments.reserve({'metric': 'horizon_return', 'starts':{'fresh':2},'frames':4},directory,'failed-evaluation',python=sys.executable)
            following=assessments.reserve({'metric': 'horizon_return', 'starts':{'fresh':2},'frames':4},directory,'following-evaluation',python=sys.executable)
            self.assertEqual(json.loads((following/'reservation.json').read_text())['evaluation_seeds'],[100000005,100000006])
            self.assertIn('failed-evaluation',json.loads((self.root/'.local/jaxatari/run-registry.json').read_text())['runs'])

    def test_independent_evaluation_rejects_policy_and_runtime_drift(self):
        source, _ = select(self.root)
        recipe = compile_run(config('v412', evaluation=None))
        source_identity = {'path': str(source), 'manifest_sha256': sha256((source / MANIFEST).read_bytes()).hexdigest()}
        identity = {'upstream_commit': recipe.as_dict()['profile'].get('upstream_commit'),
                    'python_sha256': sha256(Path(sys.executable).read_bytes()).hexdigest(),
                    'packages': {}, 'files': {'/fixture/upstream/source.py': 'a' * 64}}
        with patch.object(storage, 'install_root', return_value=self.root), \
             patch.object(preparation, 'qualified_source', return_value=(self.root, self.commit)), \
             patch.object(assessments, 'qualified_source', return_value=(self.root, self.commit)), \
             patch.object(preparation, '_package_identity', return_value=source_identity), \
             patch.object(assessments, '_package_identity', return_value=source_identity), \
             patch('jaxatari_harness.identity.snapshot', return_value=identity):
            from jaxatari_harness.launcher import execute_directory
            for changed in ('runtime', 'policy'):
                with self.subTest(changed=changed):
                    run_id = 'drift-' + changed
                    parent = preparation.reserve(recipe, run_id, executable=sys.executable, python=sys.executable)
                    execute_directory(parent, backend=Backend(), runtime=ToyRuntime(), policy_factory=Policy,
                                      identity_provider=lambda: deepcopy(identity))
                    target = assessments.reserve({'metric': 'horizon_return', 'starts': {'fresh': 2}, 'frames': 4}, parent,
                                                 run_id + '-evaluation', python=sys.executable)
                    current = deepcopy(identity)
                    class Evaluator:
                        def evaluate(self, recipe, policy, seeds, output):
                            if changed == 'runtime': current['changed'] = True
                            else: Path(policy.path).write_text('changed policy')
                            return {'status': 'completed', 'episodes': []}
                    with self.assertRaisesRegex(ValueError, 'changed during evaluation'):
                        assessments.execute(target, evaluator=Evaluator(), identity_provider=lambda: deepcopy(current))
                    self.assertEqual(json.loads((target / 'private/status.json').read_text())['state'], 'failed')
                    self.assertFalse((target / 'private/result.json').exists())
            registry = json.loads((self.root / '.local/jaxatari/run-registry.json').read_text())
            self.assertEqual(registry['next_seed'], 100000004)
            for changed in ('runtime', 'policy'):
                self.assertEqual(registry['runs']['drift-' + changed + '-evaluation']['status'], 'consumed')

    def test_registered_search_shares_sources_allocator_and_independent_final(self):
        from test_current_search import Generator, Runtime, Policy as CandidatePolicy, FinalEvaluator
        source,_=select(self.root)
        recipe=compile_run(config('search-independent',game='kingkong',evaluation={'metric': 'horizon_return', 'starts':{'fresh':2},'frames':4}))
        source_identity={'path':str(source),'manifest_sha256':sha256((source/MANIFEST).read_bytes()).hexdigest()}
        identity={'upstream_commit':recipe.as_dict()['profile']['upstream_commit'],
                  'python_sha256':sha256(Path(sys.executable).read_bytes()).hexdigest(),
                  'packages':{}, 'files':{'/fixture/upstream/source.py':'a'*64}}
        with patch.object(storage,'install_root',return_value=self.root), \
             patch.object(preparation,'qualified_source',return_value=(self.root,self.commit)), \
             patch.object(assessments,'qualified_source',return_value=(self.root,self.commit)), \
             patch.object(preparation,'_package_identity',return_value=source_identity), \
             patch.object(assessments,'_package_identity',return_value=source_identity), \
             patch('jaxatari_harness.controllers.search_generation.inspect_selection',return_value={}), \
             patch('jaxatari_harness.identity.snapshot',return_value=identity):
            auth=self.root/'synthetic-auth.json';auth.write_text('{}')
            directory=preparation.reserve(recipe,'toy-search-full',executable=sys.executable,python=sys.executable,auth_file=auth)
            from jaxatari_harness.launcher import execute_directory
            evaluator=FinalEvaluator()
            result=execute_directory(directory,backend=Generator(self,directory),runtime=Runtime(),
                policy_factory=CandidatePolicy,identity_provider=lambda:deepcopy(identity),evaluator=evaluator)
            self.assertEqual(result['status'],'completed')
            reservation=json.loads((directory/'reservation.json').read_text())
            self.assertEqual([r['seed'] for group in reservation['panel_starts'].values() for r in group],list(range(100000000,100000005)))
            self.assertEqual(evaluator.calls[0][1],[100000005,100000006])
            self.assertTrue((directory/'evaluation-link.json').is_file())


if __name__=='__main__': unittest.main()
