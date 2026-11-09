from jaxatari_harness.configuration import compile_run
"""A3 budgets and public history use the common execution core."""
import tempfile
import unittest
from pathlib import Path
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.execution import execute
from jaxatari_harness.capabilities.experiments import ExperimentError
from jaxatari_harness.evaluation import summarize
from test_autonomous_assembly import Backend
from test_shared_broker import ToyRuntime, Policy

class AFamilyIntegration(unittest.TestCase):

    def test_common_assembly_and_public_history(self):

        class InspectBackend(Backend):

            def run(inner, recipe, capsule, private, broker):
                sid = broker.public_dispatch({'op': 'experiment', 'method': 'open'}, 'open')['session']
                reset = broker.public_dispatch({'op': 'experiment', 'method': 'reset', 'session': sid, 'seed': 0}, 'reset')
                self.assertIn('history', reset)
                broker.public_dispatch({'op': 'experiment', 'method': 'close', 'session': sid}, 'close')
                return super().run(recipe, capsule, private, broker)
        with tempfile.TemporaryDirectory() as temporary:
            for family,frames in (('a3',1000000),('a3',20000000),('a32',1000000)):
                recipe = compile_run({'task':{'game':'frostbite'},'experiment':{'profile':family},
                    'budget':{'frames':frames},'evaluation':None})
                profile = recipe.as_dict()['profile']
                run = AutonomousRun(Path(temporary) / (family+str(frames)), InspectBackend(), runtime=ToyRuntime(), policy_factory=Policy, identity_provider=lambda: {'upstream_commit': profile['upstream_commit']})
                execute(recipe, run)
                self.assertEqual(run.budget['charged_native_frames'], 32)
                self.assertEqual(run.budget['native_frame_budget'], frames)
                result = summarize([{'return': 1, 'status': 'completed', 'outcome': 'game_over'}], profile=profile)
                self.assertEqual('hns_reference_status' in result, True)
