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
    def test_cap_and_natural_end_both_score_the_full_return(self):
        base = compile_run({'task': {'game': 'seaquest'},
                            'objective': {'metric': 'episode_return'}}).contract
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for frames, end, value in ((8, 'cap', 2), (12, 'natural', 3)):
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
