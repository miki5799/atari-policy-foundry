from jaxatari_harness.configuration import method_profile
from jaxatari_harness.resources import asset as resource_asset, text as resource_text
"""Foundation evaluator boundary keeps reserved starts and final identity."""
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from jaxatari_harness.autonomous import AutonomousRun,LearnerOutcome
from jaxatari_harness.execution import FrozenPolicy
from jaxatari_harness.recipes import ResolvedRecipe,canonical
from jaxatari_harness.policies.policy_bundle import freeze_single_source
from jaxatari_harness.evaluation import summarize

class FoundationEvaluationIntegration(unittest.TestCase):
    def test_reserved_panel_and_post_evaluation_identity_control_primary_score(self):
        profile=method_profile("foundation-voluntary-journal", "frostbite")
        seeds=[100,101,102,103]
        rows=[dict(seed=s,status='completed',outcome='game_over',decisions=1,native_frames=4,**{'return':10.0}) for s in seeds]
        with self.assertRaisesRegex(ValueError,'complete reserved seed panel'):summarize(rows,profile=profile)
        self.assertEqual(summarize(rows,profile=profile,expected_seeds=seeds)['scoring']['primary_mean'],10.0)
        self.assertIsNone(summarize(rows[:-1],profile=profile,expected_seeds=seeds)['scoring']['primary_mean'])
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            for changed in (False,True):
                private=root/str(changed);private.mkdir()
                identity={'stable':True}
                class Evaluator:
                    def evaluate(self,*args):
                        if changed:identity['stable']=False
                        return summarize(rows,profile=profile,expected_seeds=seeds)
                run=AutonomousRun(private, None, Evaluator(),seeds,identity_provider=lambda:dict(identity))
                run.profile=profile;run.recipe=ResolvedRecipe(canonical({'profile':profile}))
                run.private=private;run.frozen=private/'frozen'
                run.policy_manifest=freeze_single_source(b'class Policy: pass',run.frozen)
                policy=FrozenPolicy(str(run.frozen/'policy.py'),run.policy_manifest['packed_sha256'],'single-file')
                run.runtime_identity=dict(identity);run.broker=SimpleNamespace(journal=None)
                run.outcome=LearnerOutcome(9,False)
                result=run.evaluate_final(policy)
                self.assertEqual(result['scoring']['primary_mean'],None if changed else 10.0)
                self.assertEqual(result['learner_status'],'failed')
