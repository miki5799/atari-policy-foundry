"""v3 family uses common execution; no native games or learner processes."""
import tempfile
import time
import unittest
from pathlib import Path
from jaxatari_harness.recipes import resolve
from jaxatari_harness.broker import Broker
from jaxatari_harness.capabilities.experiments import ExperimentError
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.execution import execute
from test_shared_broker import ToyRuntime, Policy
from test_autonomous_assembly import Backend, Evaluator

class SessionIntegration(unittest.TestCase):
    def test_source_wire_history_limits_and_async_gate(self):
        with tempfile.TemporaryDirectory() as temporary:
            for family in ('v3','v301','v302'):
                recipe=resolve(family+'-frostbite-source-v1',model='fixture',reasoning_effort='fixture')
                root=Path(temporary)/family
                b=Broker(recipe,root/'capsule',root/'private',time.time()+60,runtime=ToyRuntime(),policy_factory=Policy)
                try:
                    result=b.public_dispatch({'op':'evaluate','source':'class Policy: pass','seeds':[0,1],'max_decisions':1},'sync')
                    self.assertNotIn('fold',result);self.assertEqual(len(result['episodes']),2)
                    self.assertEqual(b.charged_frames,8)
                    self.assertEqual(b.experiments.MAX_HISTORY_BYTES,(512 if family=='v302' else 256)*1024**2)
                    request={'op':'evaluation','method':'submit','source':'valid','seeds':[0],'max_decisions':1}
                    if family=='v3':
                        with self.assertRaises(ExperimentError):b.public_dispatch(request,'async')
                    else:
                        b.evaluations._schedule=lambda:None
                        job=b.public_dispatch(request,'async')['job']
                        b.evaluations.cancel(job);b.evaluations.pump()
                        self.assertIn(job,b.evaluations.jobs)
                        self.assertTrue(b.public_dispatch({'op':'evaluation','method':'release','job':job},'release')['released'])
                finally:b.close()

    def test_all_three_profiles_complete_common_lifecycle(self):
        with tempfile.TemporaryDirectory() as temporary:
            for family in ('v3','v301','v302'):
                recipe=resolve(family+'-frostbite-source-v1',model='fixture',reasoning_effort='fixture')
                profile=recipe.as_dict()['profile']
                run=AutonomousRun(Path(temporary)/family,Backend(),Evaluator(),range(100,120),
                    runtime=ToyRuntime(),policy_factory=Policy,
                    identity_provider=lambda:{'upstream_commit':profile['upstream_commit']})
                result=execute(recipe,run)
                self.assertTrue(result['synthetic']);self.assertEqual(run.budget['charged_native_frames'],4)
