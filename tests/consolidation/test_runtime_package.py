"""Package trust and public/private boundaries with disposable local fixtures."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness import runtime_package
from jaxatari_harness.installation import resolve_source

ROOT = Path(__file__).resolve().parents[2]
PROFILE = 'study-experiment-free-mspacman-fixed0-v2'
SEARCH = 'qualification-search-revision-kingkong-v1'


def _writable_tree(root):
    for path in [root, *root.rglob('*')]:
        if path.is_dir() and not path.is_symlink():
            path.chmod(0o755)


class RuntimePackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='package-fixture-')
        cls.base = Path(cls.temporary.name).resolve()
        cls.repository = cls.base / 'objects'
        cls.repository.mkdir()
        shutil.copytree(ROOT / 'src', cls.repository / 'src')
        specification = json.loads((ROOT / runtime_package.SELECTION).read_text())
        names = [runtime_package.SELECTION, specification['profile_catalog'], *specification['tools']]
        profiles = [PROFILE, SEARCH, 'current-search-revision-kingkong-v1']
        for name in profiles:
            relative = 'configs/scaffolds/' + name + '.json'
            names.append(relative)
            value = json.loads((ROOT / relative).read_text())
            asset = 'configs/scaffolds/assets/' + value['capsule']['assets']
            shutil.copytree(ROOT / asset, cls.repository / asset, dirs_exist_ok=True)
        for name in names:
            destination = cls.repository / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, destination)
        def git(*arguments):
            return subprocess.check_output(['git', '-C', str(cls.repository), *arguments], stderr=subprocess.PIPE)
        git('init', '-q')
        git('add', '.')
        git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            'commit', '-qm', 'Disposable package source fixture')
        cls.commit = git('rev-parse', 'HEAD').decode().strip()
        # Only Git objects remain. Building must not read working source files.
        for name in ('src', 'tools', 'configs'):
            shutil.rmtree(cls.repository / name)
        cls.root = cls.base / 'installation'
        cls.package = cls.root / '.local/jaxatari/packages/fixture'
        cls.receipt = runtime_package.build(cls.repository, cls.commit, [PROFILE, SEARCH], cls.package)
        cls.entry = {'commit': cls.commit, 'entrypoint': 'tools/run_core.py',
                     'package_path': str(cls.package.relative_to(cls.root)),
                     'package_manifest_sha256': cls.receipt['package_manifest_sha256'],
                     'admitted_profiles': [PROFILE, SEARCH]}
        local = cls.root / '.local/jaxatari'
        (local / 'run-storage-runtime').mkdir()
        library = ROOT / 'src/jaxatari_harness/storage.py'
        shutil.copyfile(library, local / 'run-storage-runtime/run_storage.py')
        (local / 'run-registry.json').write_text(json.dumps({'next_seed': 100000000, 'runs': {}}))
        (local / 'run-storage-routing.json').write_text(json.dumps({
            'enabled': True, 'closed': False, 'cutover': True,
            'storage_runtime_sha256': hashlib.sha256(library.read_bytes()).hexdigest(),
            'supported_sources': {'core': cls.entry, 'seedbreadth-mspacman': cls.entry}}))
        (cls.root / '.runs').mkdir()
        (cls.root / '.runs/index.json').write_text(json.dumps({'schema': 'foundry-run-index-v1', 'records': []}))

    @classmethod
    def tearDownClass(cls):
        _writable_tree(cls.base)
        cls.temporary.cleanup()

    def command(self, arguments):
        environment = dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(self.root),
                           PYTHONDONTWRITEBYTECODE='1')
        result = subprocess.run([sys.executable, '-B', *arguments], cwd=self.base,
                                env=environment, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_object_export_dispatch_reservation_and_capsule_are_bound_without_checkout(self):
        source, entrypoint = resolve_source(self.root, self.entry)
        self.assertEqual(source, self.package)
        self.assertFalse((source / '.git').exists())
        manifest = runtime_package.verify(source, commit=self.commit,
                                         manifest_sha256=self.receipt['package_manifest_sha256'])
        self.assertEqual(set(manifest['profiles']), {PROFILE, SEARCH, 'current-search-revision-kingkong-v1'})
        self.assertFalse(any(name.startswith(('research/', 'tests/', '.local/')) for name in manifest['files']))
        registry = self.root / '.local/jaxatari/run-registry.json'
        before = registry.read_bytes()
        output = self.command([str(source / 'tools/run_scaffold.py'), '--repository', str(self.root),
                               'core', 'inspect', PROFILE, '--model', 'gpt-6.1-sol', '--reasoning-effort', 'xhigh'])
        self.assertEqual(json.loads(output)['profile']['id'], PROFILE)
        self.assertEqual(registry.read_bytes(), before)
        script = '''import sys,json
sys.path.insert(0,sys.argv[1])
from jaxatari_harness.recipes import resolve,PROFILE_IDS
from jaxatari_harness.capsules import export
assert len(PROFILE_IDS)==3
recipe=resolve(sys.argv[2],model='gpt-6.1-sol',reasoning_effort='xhigh')
resolve(sys.argv[4],model='gpt-6.1-sol',reasoning_effort='xhigh')
print(json.dumps(export(recipe,sys.argv[3])))
assert 'jax' not in sys.modules
'''
        capsule = self.base / 'public-capsule'
        public = json.loads(self.command(['-c', script, str(source / 'src'), PROFILE, str(capsule), SEARCH]))
        self.assertEqual(set(public), {'AGENTS.md', 'RUN.md', 'GAME.md', 'TOOLS.md', 'lab.py', 'environment.py'})
        self.assertFalse((capsule / 'trusted').exists())
        binary = self.base / 'learner-fixture'
        binary.write_bytes(b'not an executable; reserve must never launch this file')
        directory = self.command([str(entrypoint), 'reserve', PROFILE, '--model', 'gpt-6.1-sol',
                                  '--reasoning-effort', 'xhigh', '--run-id', 'package-fixture-run',
                                  '--learner', str(binary), '--python', sys.executable]).strip()
        reservation_path = Path(directory) / 'reservation.json'
        reservation = json.loads(reservation_path.read_text())
        self.assertEqual(reservation['source_package']['manifest_sha256'], self.receipt['package_manifest_sha256'])
        script = '''import sys
sys.path.insert(0,sys.argv[1])
from jaxatari_harness.preparation import load_reserved
load_reserved(sys.argv[2])
'''
        self.command(['-c', script, str(source / 'src'), directory])
        reservation.pop('source_package')
        reservation_path.write_text(json.dumps(reservation))
        result = subprocess.run([sys.executable, '-B', '-c', script, str(source / 'src'), directory],
            env=dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(self.root)), capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('reservation runtime package changed', result.stderr)
        runtime_package.verify(source, manifest_sha256=self.receipt['package_manifest_sha256'])

    def test_existing_study_queue_uses_the_same_package_preflight_without_execution(self):
        from jaxatari_harness import study_queue
        directory = Path(self.command([str(self.package / 'tools/run_core.py'), 'reserve', PROFILE,
            '--model', 'gpt-6.1-sol', '--reasoning-effort', 'xhigh', '--run-id', 'queue-package-fixture',
            '--learner', sys.executable, '--python', sys.executable]).strip())
        study = self.base / 'queue-study'
        study.mkdir()
        plan = study / 'plan.json'
        plan.write_text(json.dumps({'installation': str(self.root), 'python': sys.executable,
            'runs': {directory.name: {'family': 'seedbreadth-mspacman', 'path': str(directory),
                'source_commit': self.commit, 'reservation_sha256': hashlib.sha256(
                    (directory / 'reservation.json').read_bytes()).hexdigest()}},
            'pairs': [[directory.name]]}))
        child = SimpleNamespace(pid=123, poll=lambda: 0)
        with patch.object(study_queue, 'resolve_source', wraps=resolve_source) as resolver, \
                patch.object(study_queue, 'subprocess', SimpleNamespace(run=subprocess.run, STDOUT=subprocess.STDOUT, Popen=lambda *a, **kw: child)), \
                patch.object(study_queue.shutil, 'disk_usage', return_value=SimpleNamespace(free=8 * 1024**3)):
            study_queue.main([str(plan)])
            resolver.assert_called_once_with(self.root, self.entry)
        status = json.loads((study / 'queue-status.json').read_text())
        self.assertEqual(status['state'], 'completed')
        self.assertEqual(status['runs'][0]['command'][2:], ['seedbreadth-mspacman', 'execute', str(directory)])
        self.assertFalse((directory / 'private').exists())
        self.assertFalse((directory / 'capsule').exists())
        failed = self.base / 'invalid-package-queue'
        failed.mkdir()
        failed_plan = failed / 'plan.json'
        failed_plan.write_bytes(plan.read_bytes())
        routing_path = self.root / '.local/jaxatari/run-storage-routing.json'
        original = routing_path.read_bytes()
        routing = json.loads(original)
        routing['supported_sources']['seedbreadth-mspacman']['package_manifest_sha256'] = '0' * 64
        routing_path.write_text(json.dumps(routing))
        try:
            with patch('subprocess.Popen') as launch:
                study_queue.main([str(failed_plan)])
                launch.assert_not_called()
        finally:
            routing_path.write_bytes(original)
        self.assertEqual(json.loads((failed / 'queue-status.json').read_text())['state'],
                         'stopped_preflight_failure')

    def test_manifest_content_mode_and_extra_path_tampering_are_refused(self):
        changed = self.root / '.local/jaxatari/packages/tampered'
        shutil.copytree(self.package, changed)
        entry = dict(self.entry, package_path=str(changed))
        manifest = changed / runtime_package.MANIFEST
        original = manifest.read_bytes()
        manifest.chmod(0o644)
        manifest.write_bytes(original + b' ')
        manifest.chmod(0o444)
        with self.assertRaisesRegex(ValueError, 'manifest hash'):
            resolve_source(self.root, entry)
        manifest.chmod(0o644)
        manifest.write_bytes(original)
        manifest.chmod(0o444)
        source = changed / 'tools/run_core.py'
        original_source = source.read_bytes()
        source.chmod(0o644)
        with self.assertRaisesRegex(ValueError, 'writable'):
            resolve_source(self.root, entry)
        source.write_bytes(original_source + b'\n')
        source.chmod(0o444)
        with self.assertRaisesRegex(ValueError, 'content changed'):
            resolve_source(self.root, entry)
        source.chmod(0o644)
        source.write_bytes(original_source)
        source.chmod(0o444)
        changed.chmod(0o755)
        (changed / 'unexpected').symlink_to(self.base)
        changed.chmod(0o555)
        with self.assertRaisesRegex(ValueError, 'linked'):
            resolve_source(self.root, entry)

    def test_package_build_is_deterministic_and_never_overwrites(self):
        second = self.root / '.local/jaxatari/packages/reproduced'
        receipt = runtime_package.build(self.repository, self.commit, [SEARCH, PROFILE], second)
        self.assertEqual(receipt['package_manifest_sha256'], self.receipt['package_manifest_sha256'])
        with self.assertRaisesRegex(ValueError, 'never overwritten'):
            runtime_package.build(self.repository, self.commit, [PROFILE, SEARCH], second)

    def test_explicit_context_cannot_silently_select_another_authority(self):
        from jaxatari_harness import storage
        from jaxatari_harness.installation import framework_environment
        other = self.base / 'other-installation'
        local = other / '.local/jaxatari'
        local.mkdir(parents=True)
        for name in ('run-registry.json', 'run-storage-routing.json'):
            (local / name).write_text('{}')
        before = (self.root / '.local/jaxatari/run-registry.json').read_bytes()
        with patch.dict(os.environ, {'JAXATARI_INSTALLATION_ROOT': str(self.root)}):
            self.assertEqual(storage.install_root(self.package), self.root)
            with self.assertRaisesRegex(storage.StorageError, 'conflicts'):
                storage.install_root(other)
            with self.assertRaisesRegex(ValueError, 'conflicts'):
                framework_environment(other, packaged=True)
            self.assertNotIn('JAXATARI_INSTALLATION_ROOT', framework_environment(self.root, packaged=False))
        with patch.dict(os.environ):
            os.environ.pop('JAXATARI_INSTALLATION_ROOT', None)
            with self.assertRaisesRegex(storage.StorageError, 'explicit'):
                storage.install_root(self.package)
        (local / 'run-registry.json').unlink()
        with patch.dict(os.environ, {'JAXATARI_INSTALLATION_ROOT': str(other)}):
            with self.assertRaisesRegex(storage.StorageError, 'existing registry'):
                storage.install_root(other)
        self.assertEqual((self.root / '.local/jaxatari/run-registry.json').read_bytes(), before)


class LearnerSeparation(unittest.TestCase):
    def test_framework_context_never_reaches_learner_and_only_capsule_is_writable(self):
        from jaxatari_harness.backends.codex import CodexBackend
        from jaxatari_harness.backends.learner_runtime import cli_options
        from jaxatari_harness.recipes import resolve
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            capsule, private = root / 'capsule', root / 'private'
            capsule.mkdir(); private.mkdir()
            binary, forbidden = root / 'learner', root / 'framework-source'
            binary.write_bytes(b'fixture'); forbidden.write_bytes(b'private framework source')
            identity = {'base_prefix': '/opt/python', 'executable': '/opt/python/bin/python3.12'}
            options, environment, filesystem = cli_options(capsule, identity)
            self.assertEqual([name for name, value in filesystem.items() if value == 'write'], [str(capsule)])
            self.assertEqual(filesystem[':root'], 'deny')
            backend = CodexBackend(binary, sys.executable, [forbidden])
            recipe = resolve('a2-kingkong-source-v1', model='fixture', reasoning_effort='fixture')
            public = {'cli_options': options, 'environment': environment}
            with patch.dict(os.environ, {'JAXATARI_INSTALLATION_ROOT': str(root)}), \
                    patch('jaxatari_harness.backends.learner_runtime.prepare', return_value=public), \
                    patch('subprocess.Popen') as launch:
                backend.prepare(recipe, capsule, private)
                launch.assert_not_called()
            command, selected_environment = backend._prepared[4:6]
            self.assertEqual(command[command.index('-C') + 1], str(capsule))
            self.assertNotIn('JAXATARI_INSTALLATION_ROOT', selected_environment)
