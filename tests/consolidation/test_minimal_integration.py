"""Named minimal profiles execute through shared Broker and lifecycle."""
from pathlib import Path
import tempfile
import unittest
from jaxatari_harness.autonomous import AutonomousRun, LearnerOutcome
from jaxatari_harness.execution import execute
from jaxatari_harness.recipes import resolve
from test_minimal_port import Runtime, Worker
from test_autonomous_assembly import Evaluator, SOURCE

class MinimalIntegration(unittest.TestCase):
    def test_three_profiles_shared_lifecycle_and_only_minimal_tools(self):
        class Backend:
            def prepare(self,*args):pass
            def run(inner,recipe,capsule,private,broker):
                (capsule/'policy.py').write_text(SOURCE)
                for op in ('experiment','evaluation'):
                    with self.assertRaises(ValueError):broker.public_dispatch({'op':op,'method':'open'},'denied')
                result=broker.public_dispatch({'op':'evaluate','source':SOURCE,'seeds':[0],'max_decisions':2},'minimal')
                self.assertEqual(result['episodes'][0]['decisions'],2)
                self.assertEqual(broker.public_dispatch({'op':'status'},'status')['charged_native_frames'],8)
                return LearnerOutcome(0,False)
        with tempfile.TemporaryDirectory() as temporary:
            for family in ('v1','v1-dense','v2'):
                recipe=resolve(family+'-frostbite-source-v1',model='fixture',reasoning_effort='fixture')
                profile=recipe.as_dict()['profile'];log=[];runtime=Runtime()
                run=AutonomousRun(Path(temporary)/family,Backend(),Evaluator(),range(100,120),
                    runtime=runtime,policy_factory=lambda source:Worker(source,log),
                    identity_provider=lambda:{'upstream_commit':profile['upstream_commit']})
                result=execute(recipe,run)
                self.assertTrue(result['synthetic']);self.assertEqual(run.budget['charged_native_frames'],8)
                self.assertFalse(runtime.snapshots)
