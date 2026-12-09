"""Evaluation distinguishes natural ends from the explicit episode cap."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness.configuration import compile_run, validate_evaluation
from jaxatari_harness.evaluation import SubprocessFinalEvaluator, final_episode, finalize_episodes
from jaxatari_harness.execution import FrozenPolicy
from jaxatari_harness.recipes import ResolvedRecipe, canonical
from jaxatari_harness.remote import import_partial_timeout_bundle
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

    def test_timeout_preserves_checkpoints_and_writes_note(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        episodes = root / 'episodes'
        episodes.mkdir()
        # Seed 10 finished naturally before 108k; seed 11 passed 108k then timed out; seed 12 never started.
        (episodes / 'seed-10.json').write_text(json.dumps({
            'seed': 10, 'environment_seed': 10, 'status': 'completed', 'outcome': 'game_over',
            'decisions': 100, 'startup_native_frames': 4, 'native_frames': 404, 'return': 500.0,
        }))
        (episodes / 'seed-11.json').write_text(json.dumps({
            'seed': 11, 'environment_seed': 11, 'status': 'running',
            'decisions': 30000, 'startup_native_frames': 6, 'native_frames': 120006, 'return': 2500.0,
            'checkpoint_returns': {'108000': 1500.0},
        }))
        config = validate_evaluation({'metric': 'episode_return', 'cap_frames': 800000})
        result = finalize_episodes(
            [10, 11, 12], episodes, config=config,
            timeout_seconds=7200, elapsed_seconds=7201.4, timed_out={11, 12},
        )
        self.assertEqual(result['status'], 'completed_with_limitations')
        self.assertIsNone(result['scoring']['primary_mean'])
        self.assertEqual(result['scoring']['valid_n'], 1)
        self.assertEqual(result['episode_end_counts'], {'natural': 1, 'operational_timeout': 2})
        # Seed 12 never reached 108k, so panel checkpoint mean stays incomplete; seed 11 keeps its checkpoint.
        self.assertIsNone(result['scoring']['checkpoint_means']['108000'])
        by_seed = {row['seed']: row for row in result['timeout']['seeds']}
        self.assertEqual(by_seed[11]['state'], 'running_at_timeout')
        self.assertEqual(by_seed[11]['checkpoint_returns'], {'108000': 1500.0})
        self.assertEqual(by_seed[11]['policy_native_frames'], 120000)
        self.assertEqual(by_seed[12]['state'], 'not_started')
        note = (episodes / 'timeout-note.md').read_text()
        self.assertIn('11 | running_at_timeout | 30000 | 120000', note)
        self.assertIn('12 | not_started | 0 | 0', note)

    def test_remote_timeout_bundle_computes_complete_checkpoint_mean(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        downloaded = root / 'downloaded'
        (downloaded / 'episodes').mkdir(parents=True)
        for seed, cp, ret in ((1, 1000.0, 4000.0), (2, 2000.0, 5000.0)):
            (downloaded / 'episodes' / f'seed-{seed}.json').write_text(json.dumps({
                'seed': seed, 'environment_seed': seed, 'status': 'running',
                'decisions': 40000, 'startup_native_frames': 2, 'native_frames': 160002,
                'return': ret, 'checkpoint_returns': {'108000': cp},
            }))
        base = compile_run({'task': {'game': 'seaquest'},
                            'objective': {'metric': 'episode_return'}}).contract
        config = validate_evaluation({'metric': 'episode_return', 'cap_frames': 800000})
        recipe = ResolvedRecipe(canonical({'contract': {**base, 'final_max_decisions': 200000,
                                                          'final_timeout_seconds': 7200,
                                                          'evaluation_contract': config}}))
        output = root / 'imported-episodes'
        result = import_partial_timeout_bundle(
            downloaded, output, recipe, [1, 2], elapsed_seconds=8100.0, provider='colab',
        )
        self.assertEqual(result['status'], 'completed_with_limitations')
        self.assertIsNone(result['scoring']['primary_mean'])
        self.assertEqual(result['scoring']['checkpoint_means'], {'108000': 1500.0})
        self.assertTrue(result['host']['timed_out_remotely'])
        self.assertTrue((output / 'timeout-note.md').is_file())

    def test_subprocess_evaluator_stops_at_panel_deadline_without_deleting_checkpoints(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        policy_path = root / 'policy.py'
        policy_path.write_text(SOURCE)
        frozen = FrozenPolicy(str(policy_path), sha256(SOURCE.encode()).hexdigest(), 'single-file')
        base = compile_run({'task': {'game': 'seaquest'},
                            'objective': {'metric': 'episode_return'}}).contract
        config = validate_evaluation({'metric': 'episode_return', 'cap_frames': 800000})
        recipe = ResolvedRecipe(canonical({'contract': {**base, 'final_max_decisions': 200000,
                                                          'final_timeout_seconds': 0.05,
                                                          'evaluation_contract': config}}))
        output = root / 'eval-episodes'
        spawns = []

        class FakeProc:
            def __init__(self, cmd, **kwargs):
                self.pid = 999999
                self._exited = False
                spawns.append(cmd)
                # Write one running checkpoint row as if batch evaluation made partial progress.
                (output / 'seed-1.json').write_text(json.dumps({
                    'seed': 1, 'environment_seed': 1, 'status': 'running',
                    'decisions': 27000, 'startup_native_frames': 0, 'native_frames': 108000,
                    'return': 321.0, 'checkpoint_returns': {'108000': 321.0},
                }))
            def poll(self):
                return 0 if self._exited else None
            def terminate(self):
                self._exited = True
            def wait(self, timeout=None):
                self._exited = True
                return 0

        with patch('jaxatari_harness.evaluation.subprocess.Popen', side_effect=FakeProc), \
             patch('jaxatari_harness.evaluation.os.killpg'), \
             patch('jaxatari_harness.evaluation.time.sleep', return_value=None):
            result = SubprocessFinalEvaluator(batch=2).evaluate(recipe, frozen, [1, 2], output)

        # Must run only the initial batch process and NEVER restart timed-out seeds one-by-one.
        self.assertEqual(len(spawns), 1)
        self.assertEqual(result['status'], 'completed_with_limitations')
        self.assertEqual(result['episode_end_counts'], {'operational_timeout': 2})
        self.assertEqual(result['timeout']['timed_out_count'], 2)
        by_seed = {row['seed']: row for row in result['timeout']['seeds']}
        self.assertEqual(by_seed[1]['checkpoint_returns'], {'108000': 321.0})
        self.assertEqual(by_seed[2]['state'], 'not_started')
        self.assertTrue((output / 'timeout-note.md').is_file())
