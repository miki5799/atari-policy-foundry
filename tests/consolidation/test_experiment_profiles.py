"""Study isolation and full frozen lifecycle; synthetic only, no reservations."""
from pathlib import Path
from hashlib import sha256
import json
import tempfile
import unittest
from test_shared_broker import ToyRuntime, Policy
from jaxatari_harness.recipes import resolve, validate_profile
from jaxatari_harness.capsules import export
from jaxatari_harness.autonomous import AutonomousRun, LearnerOutcome
from jaxatari_harness.execution import execute

ROOT=Path(__file__).resolve().parents[2]
SOURCE='class Policy:\n    def act(self, observation): return 1\n'

class NaturalRuntime(ToyRuntime):
    def step(self, action):
        row=super().step(action)
        row.update(terminated=True,truncated=False,termination_reason='game_over')
        return row
    def fork(self):return NaturalRuntime()

class Backend:
    def prepare(self,*args): pass
    def run(self,recipe,capsule,private,broker):
        (capsule/'policy.py').write_text(SOURCE)
        for fold in ('validation-a','validation-b'):
            broker.public_dispatch({'op':'evaluate','fold':fold,'source':SOURCE,
                                    'max_decisions':25000},fold)
        return LearnerOutcome(0,False)

class Evaluator:
    def evaluate(self,recipe,policy,seeds,output):
        assert sha256(Path(policy.path).read_bytes()).hexdigest()==policy.sha256
        return {'episodes':[{'seed':s,'return':5.,'status':'completed',
               'outcome':'game_over','decisions':1,'native_frames':4} for s in seeds]}

class Profiles(unittest.TestCase):
    def test_capsules_preserve_source_game_and_isolated_context(self):
        with tempfile.TemporaryDirectory() as temp:
            for game in ('kangaroo','donkeykong','kingkong'):
                profiles=[]
                for arm in ('free','rollout'):
                    name=f'study-experiment-{arm}-{game}-v1'
                    recipe=resolve(name,model='gpt-6.1-sol',reasoning_effort='xhigh')
                    p=recipe.as_dict()['profile']; profiles.append(p)
                    self.assertEqual(p['final_panel_contract'],{'kind':'fresh'})
                    self.assertEqual((p['final_panel_size'],p['learning_native_frames'],p['learning_seconds']),(20,1000000,7200))
                    capsule=Path(temp)/name;export(recipe,capsule)
                    original=ROOT/f'configs/scaffolds/assets/a32-{game}-source-v1'
                    for file in ('GAME.md','AGENTS.md'):
                        self.assertEqual((capsule/file).read_bytes(),(original/file).read_bytes())
                    self.assertIn('20 fresh reserved',(capsule/'RUN.md').read_text())
                    self.assertNotIn('MEMORY.md',[f.name for f in capsule.iterdir()])
                    with self.assertRaises(ValueError):resolve(name,model='gpt-6-sol',reasoning_effort='xhigh')
                    modified=json.loads(recipe.canonical_json)['profile'];modified['learning_native_frames']+=4
                    with self.assertRaises(ValueError):validate_profile(modified)
                for key in ('panels','completion','learner_context','action_repeat','startup_noops','native_seed_mapping','sticky_probability','final_max_decisions','return_aggregation'):
                    self.assertEqual(profiles[0][key],profiles[1][key])

    def test_both_arms_freeze_and_score_complete_twenty_start_panel(self):
        with tempfile.TemporaryDirectory() as temp:
            for arm in ('free','rollout'):
                recipe=resolve(f'study-experiment-{arm}-kingkong-v1',model='gpt-6.1-sol',reasoning_effort='xhigh')
                identity={'synthetic':True,'upstream_commit':recipe.as_dict()['profile']['upstream_commit']}
                runtime=NaturalRuntime()
                run=AutonomousRun(Path(temp)/arm,Backend(),Evaluator(),range(100000000,100000020),runtime=runtime,
                                  policy_factory=Policy,identity_provider=lambda:identity)
                result=execute(recipe,run)
                self.assertEqual(result['scoring']['primary_mean'],5.)
                self.assertTrue(result['panel_identity_complete'])
                self.assertTrue(run.broker_closed)
                self.assertEqual(Path(run.frozen_policy.path).read_text(),SOURCE)
