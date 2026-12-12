"""Follow-up paths resolve from the installation after the --commit snapshot change."""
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
