"""Foundation scoring keeps the exact reserved panel, without a learner."""
import unittest

from jaxatari_harness.configuration import method_profile
from jaxatari_harness.evaluation import summarize


class FoundationEvaluationIntegration(unittest.TestCase):
    def test_reserved_panel_controls_primary_score(self):
        profile = method_profile("foundation-voluntary-journal", "frostbite")
        seeds = [100, 101, 102, 103]
        rows = [dict(seed=s, status='completed', outcome='game_over', decisions=1,
                     native_frames=4, **{'return': 10.0}) for s in seeds]
        with self.assertRaisesRegex(ValueError, 'complete reserved seed panel'):
            summarize(rows, profile=profile)
        self.assertEqual(summarize(rows, profile=profile, expected_seeds=seeds)['scoring']['primary_mean'], 10.0)
        self.assertIsNone(summarize(rows[:-1], profile=profile, expected_seeds=seeds)['scoring']['primary_mean'])
