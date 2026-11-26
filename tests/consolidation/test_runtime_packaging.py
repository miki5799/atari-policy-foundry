"""Offline regression tests for runtime snapshot building, study queue plans and follow-up paths."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from jaxatari_harness import identity, launcher, runtime_package

REPO = Path(__file__).resolve().parents[2]
PRE_PR_COMMIT = '8bdd9e3ebde6eb73976c3e587c1978394623f8d2'


def _load_tool(relative):
    path = REPO / relative
    spec = importlib.util.spec_from_file_location(path.stem + '_tool', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _rmtree_readonly(path):
    path = Path(path)
    if not path.exists():
        return
    for item in [path, *path.rglob('*')]:
        if item.is_dir():
            item.chmod(0o755)
    shutil.rmtree(path)


def _git(repo, *args):
    subprocess.run(['git', '-C', str(repo), *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


class RuntimePackagingTests(unittest.TestCase):
    def test_cold_cache_pre_pr_commit_passes_its_own_qualified_source_and_identity(self):
        has_commit = subprocess.run(
            ['git', '-C', str(REPO), 'cat-file', '-e', PRE_PR_COMMIT + '^{commit}'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        ).returncode == 0
        if not has_commit:
            self.skipTest('pre-PR commit unavailable in shallow clone')
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(_rmtree_readonly, tmp)
        install = tmp / 'install'
        (install / '.local/jaxatari').mkdir(parents=True)
        (install / '.local/jaxatari/run-registry.json').write_text(json.dumps({'next_seed': 1000000000, 'runs': {}}))
        snapshot = install / '.local/jaxatari/runtimes' / PRE_PR_COMMIT
        runtime_package.build(REPO, PRE_PR_COMMIT, snapshot)
        probe = (
            'import json, sys; from unittest.mock import patch; '
            f'sys.path.insert(0, {str(snapshot / "src")!r}); '
            'from jaxatari_harness import identity, installation, preparation; '
            'root, commit = preparation.qualified_source(); '
            'p = patch.object(installation, "require_locked_environment"); '
            'p.start(); snap = identity.snapshot(); p.stop(); '
            'print(json.dumps({"root": str(root), "commit": commit, '
            '"pkg_commit": snap["runtime_package"]["source_commit"], "file_count": len(snap["files"])}))'
        )
        out = subprocess.check_output(
            [sys.executable, '-B', '-c', probe],
            env={**os.environ, 'JAXATARI_INSTALLATION_ROOT': str(install)},
            text=True,
        )
        result = json.loads(out)
        self.assertEqual(Path(result['root']).resolve(), install.resolve())
        self.assertEqual(result['commit'], PRE_PR_COMMIT)
        self.assertEqual(result['pkg_commit'], PRE_PR_COMMIT)
        self.assertGreater(result['file_count'], 10)

    def test_build_checks_committed_blobs_against_export_subst_and_records_v2_files(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(_rmtree_readonly, tmp)
        repo = tmp / 'repo'
        repo.mkdir()
        _git(repo, 'init', '-q')
        files = {
            'tools/run.py': 'print("run")\n',
            'tools/evaluate.py': 'print("eval")\n',
            'pyproject.toml': '[project]\nname = "t"\n',
            'uv.lock': 'version = 1\n',
            'src/jaxatari_harness/tool_offers.py': 'OFFERS = ("$Format:%H$",)\n',
            'src/jaxatari_harness/configuration.py': 'X = 1\n',
            '.gitattributes': '*.py export-subst\n',
        }
        for rel, content in files.items():
            target = repo / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
        _git(repo, 'add', '-A')
        _git(repo, '-c', 'user.name=Test', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'subst')
        with self.assertRaisesRegex(ValueError, 'Git archive changed committed bytes'):
            runtime_package.build(repo, 'HEAD', tmp / 'bad-snap')

        (repo / '.gitattributes').unlink()
        _git(repo, 'add', '-A')
        _git(repo, '-c', 'user.name=Test', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'clean')
        out = tmp / 'good-snap'
        built = runtime_package.build(repo, 'HEAD', out)
        manifest = json.loads((out / runtime_package.MANIFEST).read_text())
        self.assertEqual(manifest['schema'], runtime_package.SCHEMA)
        self.assertEqual(manifest['source_commit'], built['commit'])
        self.assertIn('src/jaxatari_harness/tool_offers.py', manifest['files'])
        self.assertEqual(runtime_package.available(out, commit=built['commit']), manifest)

    def test_identity_snapshot_omits_per_file_hash_dump(self):
        with patch('jaxatari_harness.identity.require_locked_environment'):
            snap = identity.snapshot()
        self.assertNotIn('files', snap)
        self.assertIn('lock_sha256', snap)
        self.assertIn('python', snap)

    def test_without_commit_strips_only_leading_commit_option(self):
        self.assertEqual(launcher._without_commit(['--commit', 'HEAD', 'start', 'c.json']), ['start', 'c.json'])
        self.assertEqual(launcher._without_commit(['--commit=abc123', 'inspect', 'c.json']), ['inspect', 'c.json'])
        self.assertEqual(launcher._without_commit(['start', 'c.json']), ['start', 'c.json'])

    def test_study_queue_plan_validation_and_commands(self):
        sq = _load_tool('tools/study_queue.py')
        self.assertNotIn('package', sq.EVALUATION)
        for bad, pattern in (
            ({'package': 'old-tag', 'cells': []}, r'Legacy top-level "package".*packages/old-tag\.json'),
            ({'evaluation': {'config': 'eval.json', 'package': 'eval-tag'}, 'cells': []},
             r'Legacy evaluation "package".*packages/eval-tag\.json'),
            ({'cells': [{'name': 'c1', 'package': 'cell-tag'}]},
             r'Legacy cell "package".*packages/cell-tag\.json'),
            ({'commit': 'abc123', 'cells': []}, r'Top-level "commit" is not supported'),
            ({'python': '.venv/bin/python', 'cells': []}, r'Top-level "python" is not supported'),
        ):
            with self.assertRaisesRegex(ValueError, pattern):
                sq.validate_plan(bad)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            study = root / 'study'
            study.mkdir()
            (root / '.runs/_studies/study').mkdir(parents=True)
            (study / 'plan.json').write_text(json.dumps({
                'evaluation': {'config': 'eval.json', 'commit': 'abc123', 'runner': 'ubuntu-24.04'},
                'cells': [{'name': 'c1', 'game': 'seaquest', 'config': 'c1.json',
                           'run_id': 'r1-a01', 'backend': 'radix', 'commit': 'def456'}],
            }))
            with patch.object(sq, 'ROOT', root):
                queue = sq.Queue(study)
                started = []
                with patch.object(queue, 'start', side_effect=lambda phase, cell, run_id, cmd, d:
                                  started.append((phase, [str(c) for c in cmd]))):
                    queue.learn({'name': 'c1', 'game': 'seaquest', 'config': 'c1.json',
                                 'run_id': 'r1-a01', 'backend': 'radix', 'commit': 'def456'})
                    queue.learn({'name': 'c2', 'game': 'seaquest', 'config': 'c2.json',
                                 'run_id': 'r2-a01', 'backend': 'radix'})
                    queue.evaluate({'name': 'c1'}, {'run_id': 'r1-a01',
                                                    'directory': str(root / '.runs/seaquest/r1-a01')})
            self.assertEqual(started[0][1][2:5], [str(root / 'tools/run.py'), '--commit', 'def456'])
            self.assertEqual(started[1][1][2:4], [str(root / 'tools/run.py'), 'start'])
            self.assertNotIn('--commit', started[1][1])
            self.assertEqual(started[2][1][2:5], [str(root / 'tools/evaluate.py'), '--commit', 'abc123'])

            # Queue.__init__ rejects unmigrated legacy plan.json immediately.
            (study / 'plan.json').write_text(json.dumps({'cells': [{'name': 'c1', 'package': 'legacy-tag'}]}))
            with patch.object(sq, 'ROOT', root), self.assertRaisesRegex(ValueError, 'Legacy cell "package"'):
                sq.Queue(study)

    def test_run_follow_up_resolves_maintenance_and_default_eval_from_install_root(self):
        run_cli = _load_tool('tools/run.py')
        spawned = []
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / 'run1'
            run_dir.mkdir()
            (run_dir / 'terminal-report.json').write_text(json.dumps({'maintenance': {'stage': 'pending'}}))
            fake_snap = Path(tmp) / 'runtime-snap'
            with patch.object(run_cli, 'ROOT', fake_snap), \
                 patch.object(run_cli, 'background', side_effect=lambda name, cmd, d, cwd:
                              spawned.append((name, [str(c) for c in cmd], Path(cwd)))), \
                 patch('jaxatari_harness.storage.install_root', return_value=REPO):
                run_cli.follow_up(run_dir, types.SimpleNamespace(evaluation=None, evaluation_runner='ubuntu-24.04'))
        self.assertEqual([row[0] for row in spawned], ['maintenance', 'evaluation'])
        self.assertEqual(Path(spawned[0][1][2]), REPO / 'tools/maintain_runs.py')
        self.assertTrue(Path(spawned[0][1][2]).is_file())
        self.assertEqual(Path(spawned[1][1][2]), fake_snap / 'tools/evaluate.py')
        self.assertEqual(Path(spawned[1][1][4]), REPO / 'configs/evaluations/fresh.json')
        self.assertTrue(Path(spawned[1][1][4]).is_file())
        self.assertEqual(spawned[0][2], REPO)
        self.assertEqual(spawned[1][2], REPO)
