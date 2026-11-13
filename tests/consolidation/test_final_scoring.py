"""Evaluation distinguishes natural ends from the explicit episode cap."""
from pathlib import Path
import tempfile
import unittest

from jaxatari_harness.configuration import compile_run, validate_evaluation
from jaxatari_harness.evaluation import final_episode
from jaxatari_harness.recipes import ResolvedRecipe, canonical
from jaxatari_harness.scoring import score_panel

from test_experiment_contract import Policy, Runtime, SOURCE


class Scoring(unittest.TestCase):
    def test_fixed_evaluation_is_rejected_and_episode_cap_is_explicit(self):
        with self.assertRaisesRegex(ValueError, 'fresh or development'):
            validate_evaluation({'metric': 'episode_return', 'starts': {'fixed': 20}})
        for cap in (0, 7, None):
            with self.subTest(cap=cap), self.assertRaisesRegex(ValueError, 'evaluation.cap_frames'):
                validate_evaluation({'metric': 'episode_return', 'cap_frames': cap})
        with self.assertRaisesRegex(ValueError, 'evaluation.cap_frames'):
            validate_evaluation({'metric': 'horizon_return', 'frames': 8, 'cap_frames': 8})
        self.assertEqual(validate_evaluation({'metric': 'episode_return'})['cap_frames'], 108_000)

    def test_cap_is_a_prefix_and_natural_end_at_limit_is_valid(self):
        base = compile_run({'task': {'game': 'seaquest'},
                            'objective': {'metric': 'episode_return'}}).contract
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for frames, end, value in ((8, 'cap_reached', None), (12, 'natural', 3)):
            with self.subTest(frames=frames):
                config = validate_evaluation({'metric': 'episode_return', 'cap_frames': frames})
                recipe = ResolvedRecipe(canonical({'contract': {**base, 'final_max_decisions': frames // 4,
                                                                  'evaluation_contract': config}}))
                row = final_episode(recipe, SOURCE, 1, directory / f'{frames}.json',
                                    runtime_factory=Runtime, policy_factory=Policy)
                result = score_panel([row], [1], metric='episode_return', cap_frames=frames)
                self.assertEqual(result['episode_end_counts'], {end: 1})
                self.assertEqual(result['scoring']['primary_mean'], value)
                self.assertEqual(result['episodes'][0]['policy_native_frames'], frames)
                self.assertEqual(result['episodes'][0]['observed_prefix_return'], frames // 4)
                self.assertEqual(result['episodes'][0]['startup_native_frames'], 3)
