"""Registered Pi methods use common capsule/lifecycle and actual broker hooks.

Synthetic runtime/backend only; this does not qualify the native SDK transport.
"""
from pathlib import Path
import tempfile
import unittest
from jaxatari_harness.recipes import resolve
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.execution import execute
from jaxatari_harness.backends.pi.contracts import validate_broker
from test_shared_broker import ToyRuntime, Policy
from test_autonomous_assembly import Backend, Evaluator

class PiIntegration(unittest.TestCase):
    def test_registered_methods_share_execution(self):
        with tempfile.TemporaryDirectory() as temporary:
            for name in ('pi-v1','pi-events-v2'):
                recipe=resolve(name+'-frostbite-source-v1',model='fixture',reasoning_effort='fixture')
                profile=recipe.as_dict()['profile']
                run=AutonomousRun(Path(temporary)/name,Backend(),Evaluator(),range(100,120),
                    runtime=ToyRuntime(),policy_factory=Policy,
                    identity_provider=lambda:{'upstream_commit':profile['upstream_commit']})
                result=execute(recipe,run)
                validate_broker(profile['backend_options']['broker_contract'],run.broker)
                self.assertTrue(result['synthetic'])
                self.assertEqual(run.budget['charged_native_frames'],4)
                self.assertNotIn('{{PUBLIC_HISTORY_BYTES}}',(run.capsule/'TOOLS.md').read_text())
