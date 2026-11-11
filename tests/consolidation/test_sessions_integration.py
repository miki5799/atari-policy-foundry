from method_fixtures import recipe as resolve
"""v3.0.2 uses common execution; no native games or learner processes."""
import tempfile
import time
import unittest
from pathlib import Path
from jaxatari_harness.broker import Broker
from jaxatari_harness.capabilities.experiments import ExperimentError
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.execution import execute
from test_shared_broker import ToyRuntime, Policy
from test_autonomous_assembly import Backend

class SessionIntegration(unittest.TestCase):

    def test_source_wire_history_limits_and_async_jobs(self):
        with tempfile.TemporaryDirectory() as temporary:
            for family in ('v302',):
                recipe = resolve(family, model='fixture', reasoning_effort='fixture')
                root = Path(temporary) / family
                b = Broker(recipe, root / 'capsule', root / 'private', time.time() + 60, runtime=ToyRuntime(), policy_factory=Policy)
                try:
                    result = b.public_dispatch({'op': 'evaluate', 'source': 'class Policy: pass', 'seeds': [0, 1], 'max_decisions': 1}, 'sync')
                    self.assertNotIn('fold', result)
                    self.assertEqual(len(result['episodes']), 2)
                    self.assertEqual(b.charged_frames, 8)
                    self.assertEqual(b.experiments.MAX_HISTORY_BYTES, 512 * 1024 ** 2)
                    request = {'op': 'evaluation', 'method': 'submit', 'source': 'valid', 'seeds': [0], 'max_decisions': 1}
                    b.evaluations._schedule = lambda: None
                    job = b.public_dispatch(request, 'async')['job']
                    b.evaluations.cancel(job)
                    b.evaluations.pump()
                    self.assertNotIn(job, b.evaluations.jobs)
                    reply = b.public_dispatch({'op': 'evaluation', 'method': 'result', 'job': job}, 'result')
                    self.assertEqual(reply['status'], 'cancelled')
                finally:
                    b.close()

    def test_profile_completes_common_lifecycle(self):
        with tempfile.TemporaryDirectory() as temporary:
            for family in ('v302',):
                recipe = resolve(family, model='fixture', reasoning_effort='fixture')
                profile = recipe.as_dict()['profile']
                run = AutonomousRun(Path(temporary) / family, Backend(), runtime=ToyRuntime(), policy_factory=Policy, identity_provider=lambda: {'upstream_commit': profile['upstream_commit']})
                result = execute(recipe, run)
                self.assertEqual(result['scope'], 'learning-only')
                self.assertEqual(run.budget['charged_native_frames'], 4)
