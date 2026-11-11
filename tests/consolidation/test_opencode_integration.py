from method_fixtures import recipe as resolve
"""Real bridge/broker and common lifecycle; synthetic policy/runtime only."""
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from jaxatari_harness.broker import Broker
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.execution import execute
from jaxatari_harness.backends.opencode import public_bridge
from jaxatari_harness.backends.opencode.contracts import bridge_contract, validate_broker_contract
from test_shared_broker import ToyRuntime, Policy
from test_autonomous_assembly import Backend, SOURCE

class OpenCodeIntegration(unittest.TestCase):

    def test_both_profiles_complete_shared_lifecycle(self):

        class CheckedBackend(Backend):

            def run(self, recipe, capsule, private, broker):
                options = recipe.as_dict()['profile']['backend_options']
                if options['transport'] == 'native':
                    validate_broker_contract(bridge_contract(options['bridge_contract']), broker)
                return super().run(recipe, capsule, private, broker)
        with tempfile.TemporaryDirectory() as temporary:
            for transport in ('shell', 'native'):
                recipe = resolve('opencode-' + transport, model='fixture', reasoning_effort='fixture')
                profile = recipe.as_dict()['profile']
                run = AutonomousRun(Path(temporary) / transport, CheckedBackend(), runtime=ToyRuntime(), policy_factory=Policy, identity_provider=lambda: {'upstream_commit': profile['upstream_commit']})
                self.assertEqual(execute(recipe, run)['scope'], 'learning-only')
                self.assertEqual(run.budget['charged_native_frames'], 32)
                self.assertTrue(run.broker_closed)

    def test_native_bridge_evaluation_and_persisted_history_against_real_broker(self):
        recipe = resolve('opencode-native', model='fixture', reasoning_effort='fixture', game='frostbite')
        contract = bridge_contract(recipe.as_dict()['profile']['backend_options']['bridge_contract'])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            broker = Broker(recipe, root / 'capsule', root / 'private', time.time() + 60, runtime=ToyRuntime(), policy_factory=Policy)
            capsule = root / 'capsule'
            capsule.mkdir(exist_ok=True)
            (capsule / 'policy.py').write_text(SOURCE)

            def exchange(request):
                return {'ok': True, 'result': broker.public_dispatch(request, 'fixture')}
            try:
                validate_broker_contract(contract, broker)
                with patch.object(public_bridge, 'CAPSULE', capsule), patch.object(public_bridge, 'BRIDGE_CONTRACT', contract), patch.object(public_bridge, 'exchange', exchange):
                    job = public_bridge.dispatch('evaluate', {'seeds': [0], 'max_decisions': 1})['result']['job']
                    deadline = time.monotonic() + 5
                    while True:
                        broker.evaluations.pump()
                        result = public_bridge.dispatch('evaluation_job', {'job': job})['result']
                        if result['status'] not in ('queued', 'running'):
                            break
                        if time.monotonic() > deadline:
                            self.fail('synthetic evaluation did not complete')
                        time.sleep(0.005)
                    self.assertEqual(result['status'], 'completed', result)
                    history = result['episodes'][0]['history']
                    rows = public_bridge.dispatch('history', {'history': history})['result']['rows']
                    self.assertTrue(rows)
                    again = public_bridge.dispatch('evaluation_job', {'job': job})['result']
                    self.assertEqual(again['episodes'], result['episodes'])
                    self.assertEqual(broker.charged_frames, 4)
                    self.assertEqual(broker.public_contract['journal_hooks'], [])
            finally:
                broker.close()
