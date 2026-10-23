"""Operational sources work without the research tree; no real run mutations."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from jaxatari_harness import native_archival, storage, study_queue


ROOT = Path(__file__).resolve().parents[2]


class OperationalSources(unittest.TestCase):
    def test_regular_sources_and_queue_modes_work_without_research_or_git(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / 'src/jaxatari_harness'
            package.mkdir(parents=True)
            for name in ('__init__.py', 'storage.py', 'native_archival.py', 'study_queue.py'):
                shutil.copyfile(ROOT / 'src/jaxatari_harness' / name, package / name)
            (root / 'tools').mkdir()
            for name in ('run_study_queue.py', 'archive_run.py'):
                shutil.copyfile(ROOT / 'tools' / name, root / 'tools' / name)
            # A real fresh process must import only the selected sources.
            result = subprocess.run([sys.executable, '-B', str(root / 'tools/archive_run.py'), '--help'],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            routing = root / '.local/jaxatari/run-storage-routing.json'
            routing.parent.mkdir(parents=True)
            routing.write_text(json.dumps({'supported_sources': {}}))
            for inherited in (False, True):
                study = root / str(inherited)
                study.mkdir()
                plan = study / 'plan.json'
                plan.write_text(json.dumps({'installation': str(root), 'runs': {},
                                             'pairs': [], 'inherited_records': []}))
                command = [sys.executable, '-B', str(root / 'tools/run_study_queue.py')]
                if inherited:
                    command.append('--adopt-inherited')
                result = subprocess.run([*command, str(plan)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                status = json.loads((study / 'queue-status.json').read_text())
                self.assertEqual(status['state'], 'completed')
                self.assertEqual(status['schema'], 'seedbreadth-access-amended-queue-v1'
                                 if inherited else 'seedbreadth-access-queue-v1')
                before = (study / 'queue-status.json').read_bytes()
                repeated = subprocess.run([*command, str(plan)], capture_output=True, text=True)
                self.assertNotEqual(repeated.returncode, 0)
                self.assertEqual((study / 'queue-status.json').read_bytes(), before)

    def test_transition_imports_share_the_canonical_modules(self):
        import importlib
        common = str(ROOT / 'research/jaxatari/scaffolds/common')
        sys.path.insert(0, common)
        try:
            self.assertIs(importlib.import_module('run_storage'), storage)
            self.assertIs(importlib.import_module('run_lifecycle'), native_archival)
        finally:
            sys.path.remove(common)
        path = ROOT / 'research/jaxatari/studies/seedbreadth-access-v1/amended_queue.py'
        spec = importlib.util.spec_from_file_location('transition_study_queue', path)
        adapter = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(adapter)
            self.assertIs(adapter.monitor_inherited, study_queue.monitor_inherited)
        finally:
            sys.modules.pop('transition_study_queue', None)
