"""Exercise the normal contract, learner client, broker, freeze and assessment."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from jaxatari_harness import broker, storage
from broker_fixture import open_broker
from jaxatari_harness.capabilities.information import PolicyTestFeedback
from jaxatari_harness.configuration import compile_run
from jaxatari_harness.evaluation import final_episode
from jaxatari_harness.scoring import score_panel

SOURCE = 'from actions import action\nclass Policy:\n    def act(self, observation): return action\n'


class Runtime:
    def __init__(self, *args, max_decisions=None, startup=None, training=True, **kwargs):
        self.training = training
        self.max_decisions = max_decisions
        self.total_native_frames = 0
        self.noops = 3 if startup is None or startup['noop_native_frames'] else 0
        self.startup = {}

    def startup_actions(self, seed):
        return (0,) * self.noops

    def reset(self, seed):
        self.seed, self.index = seed, 0
        self.total_native_frames += self.noops
        self.startup = dict(activation_native_frames=0, noop_native_frames=self.noops,
                            startup_native_frames=self.noops, startup_reward=0.0, startup_terminated=False)
        return {'episode_step': 0, 'objects': []}

    def capture(self):
        return self.seed, self.index, self.max_decisions

    def activate(self, state):
        self.seed, self.index, self.max_decisions = state

    def fork(self):
        return Runtime()

    def step(self, action):
        if not self.training and self.seed >= 100000000 and self.seed % 2 and self.index == 1:
            raise RuntimeError('synthetic failure after one step')
        self.index += 1
        self.total_native_frames += 4
        natural = self.index == 3
        horizon = not natural and self.index == self.max_decisions
        return dict(observation={'episode_step': self.index, 'objects': []}, reward=action,
                    native_frames=4, episode_native_frames=self.index * 4,
                    terminated=natural, truncated=horizon,
                    termination_reason='game_over' if natural else 'decision_guard' if horizon else None)


class Policy:
    """An inert interface substitute that checks the exact packed source."""
    def __init__(self, source, **kwargs):
        self.source = source
        compile(source, '<test policy>', 'exec')

    def reset(self):
        pass

    def act(self, observation):
        return 1

    def close(self):
        pass


class Evaluator:
    def evaluate(self, recipe, frozen, seeds, output):
        output.mkdir()
        source = Path(frozen.path).read_text()
        assert sha256(source.encode()).hexdigest() == frozen.sha256
        self.digest = frozen.sha256
        rows = [final_episode(recipe, source, seed, output / f'{seed}.json',
                              runtime_factory=Runtime, policy_factory=Policy) for seed in seeds]
        config = recipe.contract['evaluation_contract']
        return score_panel(rows, seeds, metric=config['metric'], frames=config.get('frames'),
                           cap_frames=config.get('cap_frames'))


class ExperimentContract(unittest.TestCase):
    def test_blind_feedback_discloses_admission_only(self):
        feedback = PolicyTestFeedback("blind")
        request = {"op": "evaluate"}
        feedback.accept("receipt", SOURCE, "fresh")
        private = {"ok": True, "result": {"scoring": {"primary_mean": 7}, "seeds": [100000000]}}
        public = feedback.project(None, request, private, "receipt")["result"]
        self.assertEqual(public, {"status": "admitted", "fold": "fresh",
                                  "policy_sha256": sha256(SOURCE.encode()).hexdigest()})
        self.assertFalse(feedback.project(None, request, private, "unknown")["ok"])

    def test_learning_seed_refill_skips_other_claims(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        run = root / '.runs/seaquest/fixture'
        registry_path = root / '.local/jaxatari/run-registry.json'
        start = 100_000_000
        storage.atomic_json(registry_path, {'next_seed': start, 'runs': {'fixture': {'path': str(run)}}})
        with patch.object(storage, 'install_root', return_value=root), patch.object(broker, 'FRESH_SEED_BLOCK', 4):
            recipe = compile_run({'task': {'game': 'seaquest'}, 'starts': {'mode': 'fresh'},
                                  'objective': {'metric': 'episode_return'},
                                  'learner': {'backend': 'opencode'}, 'budget': {'frames': 100_000}})
            learner = open_broker(recipe, run / 'capsule', run / 'private', time.time() + 30,
                                    runtime=Runtime(), policy_factory=Policy)
            self.addCleanup(learner.close)
            self.assertEqual(learner.fresh_starts(1), (start,))
            self.assertEqual(learner.fresh_starts(1), (start + 1,))
            self.assertEqual(json.loads(registry_path.read_text())['next_seed'], start + 4)
            with storage.starts_lock(root):
                registry = json.loads(registry_path.read_text())
                self.assertEqual(list(storage.take_seeds(registry, 1)), [start + 4])
                storage.atomic_json(registry_path, registry)
            self.assertEqual(learner.fresh_starts(3), (start + 2, start + 3, start + 5))
            learner.close()
            self.assertEqual(json.loads(registry_path.read_text())['next_seed'], start + 9)
            self.assertEqual(json.loads((run / 'private/learning-starts.json').read_text()),
                             {'reserved_ranges': [[start, start + 4], [start + 5, start + 9]],
                              'issued_starts': 5})

