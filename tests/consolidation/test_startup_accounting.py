from method_fixtures import recipe as resolve
"""Startup frames share the same accounting in sessions and evaluation workers."""
import tempfile
import threading
import time
import unittest
from pathlib import Path
from jaxatari_harness.broker import Broker
from jaxatari_harness.recipes import ResolvedRecipe, canonical
from jaxatari_harness.capabilities.experiments import ExperimentError
from test_shared_broker import ToyRuntime, Policy

class StartupRuntime(ToyRuntime):

    def __init__(self, fail=False):
        super().__init__()
        self.fail = fail
        self.resets = 0

    def start_noops(self, seed):
        return 3

    def reset(self, seed):
        self.resets += 1
        obs = super().reset(seed)
        self.total_native_frames += 6
        self.last_start_noops = 2
        self.last_start_native_frames = 6
        self.startup_terminated = True
        if self.fail:
            raise RuntimeError('fixture reset failure')
        return obs

    def fork(self):
        return StartupRuntime(self.fail)

class StartupAccounting(unittest.TestCase):

    def broker(self, fail=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        profile = resolve('v4', model='fixture', reasoning_effort='fixture', game='frostbite').as_dict()
        profile['profile']['startup_noops'] = {'min': 0, 'max': 30}
        broker = Broker(ResolvedRecipe(canonical(profile)), Path(tmp.name) / 'capsule', Path(tmp.name) / 'private', time.time() + 60, runtime=StartupRuntime(fail), policy_factory=Policy)
        self.addCleanup(broker.close)
        return broker

    def test_session_and_sync_evaluation_charge_only_actual_startup(self):
        b = self.broker()
        sid = b.experiments.open()['session']
        result = b.public_dispatch({'op': 'experiment', 'method': 'reset', 'session': sid, 'seed': 0}, 'reset')
        self.assertTrue(result['terminated'])
        self.assertEqual(result['startup_native_frames'], 6)
        self.assertEqual(b.charged_frames, 6)
        result = b.public_dispatch({'op': 'evaluate', 'source': 'class Policy: pass', 'fold': 'exploration', 'seeds': [0]}, 'sync')
        self.assertEqual(result['episodes'][0]['decisions'], 0)
        self.assertEqual(result['episodes'][0]['return'], 0)
        self.assertEqual(b.charged_frames, 12)

    def test_async_worker_accounts_startup_before_any_policy_action(self):
        b = self.broker()
        b.evaluations._deliver = lambda *args: None
        job = {'source': 'fixture', 'max_decisions': 20, 'request': 'async', 'stop': threading.Event()}
        result = b.evaluations._episode(job, 0)
        self.assertEqual((result['status'], result['outcome']), ('completed', 'game_over'))
        self.assertEqual(result['decisions'], 0)
        self.assertEqual(result['native_frames'], 6)
        self.assertEqual(b.charged_frames, 6)

    def test_failure_retains_reservation_and_short_budget_prevents_reset(self):
        b = self.broker(fail=True)
        with self.assertRaises(RuntimeError):
            b.reset_runtime(b.runtime, 0, 'failure')
        self.assertEqual((b.charged_frames, b.completed_frames), (12, 6))
        b.frame_budget = 12
        with self.assertRaises(ExperimentError):
            b.reset_runtime(b.runtime, 0, 'budget')
        self.assertEqual(b.runtime.resets, 1)

class NaturalAssembly(unittest.TestCase):

    def test_natural_profiles_share_lifecycle_with_declared_panels_and_gates(self):
        from jaxatari_harness.autonomous import AutonomousRun
        from jaxatari_harness.execution import execute
        from test_autonomous_assembly import Backend, Evaluator

        class NaturalBackend(Backend):

            def run(self, recipe, capsule, private, broker):
                broker.public_dispatch({'op': 'evaluate', 'source': 'class Policy: pass', 'seeds': [0]}, 'explore')
                return super().run(recipe, capsule, private, broker)
        with tempfile.TemporaryDirectory() as temporary:
            for family in ('v512', 'v52'):
                recipe = resolve(family, model='fixture', reasoning_effort='fixture')
                profile = recipe.as_dict()['profile']
                run = AutonomousRun(Path(temporary) / family, NaturalBackend(), Evaluator(), range(100, 100 + profile['final_panel_size']), runtime=StartupRuntime(), policy_factory=Policy, identity_provider=lambda: {'upstream_commit': profile['upstream_commit']})
                result = execute(recipe, run)
                self.assertEqual(result['panel_size'], profile['final_panel_size'])
                self.assertEqual(run.budget['charged_native_frames'], 6 if family == 'v52' else 54)
                self.assertEqual(run.completion_evidence['stop_certificate_required'], family != 'v52')
