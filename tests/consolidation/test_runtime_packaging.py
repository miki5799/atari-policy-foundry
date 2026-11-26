"""Pinned study selections and follow-up paths after the --commit snapshot change."""
import importlib.util
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]


def _load_tool(relative):
    path = REPO / relative
    spec = importlib.util.spec_from_file_location(path.stem + '_tool', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RuntimePackagingTests(unittest.TestCase):
    def test_study_queue_never_falls_back_to_main_silently(self):
        sq = _load_tool('tools/study_queue.py')
        with self.assertRaisesRegex(ValueError, 'Legacy cell "package"'):
            sq.validate_plan({'cells': [{'name': 'c1', 'package': 'old-tag'}]})
        cell = {'name': 'c1', 'game': 'seaquest', 'config': 'c1.json', 'run_id': 'r1-a01',
                'backend': 'radix', 'commit': 'def456'}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'study').mkdir()
            (root / '.runs/_studies/study').mkdir(parents=True)
            (root / 'study/plan.json').write_text(json.dumps(
                {'evaluation': {'config': 'eval.json', 'commit': 'abc123'}, 'cells': [cell]}))
            with patch.object(sq, 'ROOT', root):
                queue = sq.Queue(root / 'study')
                started = []
                with patch.object(queue, 'start', side_effect=lambda phase, c, r, cmd, d:
                                  started.append([str(x) for x in cmd])):
                    queue.learn(cell)
                    queue.evaluate(cell, {'run_id': 'r1-a01', 'directory': str(root / '.runs/seaquest/r1-a01')})
        self.assertEqual(started[0][2:5], [str(root / 'tools/run.py'), '--commit', 'def456'])
        self.assertEqual(started[1][2:5], [str(root / 'tools/evaluate.py'), '--commit', 'abc123'])

    def test_follow_up_resolves_maintenance_and_default_eval_from_install_root(self):
        run_cli = _load_tool('tools/run.py')
        spawned = []
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / 'run1'
            run_dir.mkdir()
            (run_dir / 'terminal-report.json').write_text(json.dumps({'maintenance': {'stage': 'pending'}}))
            with patch.object(run_cli, 'ROOT', Path(tmp) / 'runtime-snap'), \
                 patch.object(run_cli, 'background', side_effect=lambda name, cmd, d, cwd:
                              spawned.append([str(c) for c in cmd])), \
                 patch('jaxatari_harness.storage.install_root', return_value=REPO):
                run_cli.follow_up(run_dir, types.SimpleNamespace(evaluation=None, evaluation_runner='ubuntu-24.04'))
        self.assertTrue(Path(spawned[0][2]).is_file())  # maintain_runs.py from the installation
        self.assertTrue(Path(spawned[1][4]).is_file())  # default evaluation config from the installation
