"""Closed artifact transfer and fixed evaluation starts, using local fakes only."""
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness import archival, evaluation, hf_archive, storage
from jaxatari_harness.configuration import compile_run
from test_consolidated_runtime import ToyRuntime, Policy, config


class Operations(unittest.TestCase):
    def test_closed_archives_exclude_credentials_and_preserve_small_controls(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('private/codex-home/auth.json', 'private/opencode-host/data/opencode/auth.json',
                         'private/codex-home/config.json', 'private/opencode-host/data/cache.json',
                         'private/history.jsonl', 'result.json'):
                path = root / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text('{}\n')
            with self.assertRaisesRegex(ValueError, 'writers'):
                archival.compress_terminal(root, writers_closed=False)
            removed = archival.remove_owned_credentials(root)
            self.assertEqual(len(removed), 2)
            records = archival.compress_terminal(root, writers_closed=True)
            self.assertEqual([r['path'] for r in records], ['private/history.jsonl'])
            self.assertTrue((root / 'result.json').is_file())
            self.assertTrue((root / 'private/opencode-host/data/cache.json').is_file())
            self.assertTrue((root / 'private/codex-home/config.json').is_file())

    def test_upload_receipt_remains_readable_after_verified_eviction(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / 'history.jsonl'
            logical = b'{"event":"synthetic"}\n'; path.write_bytes(logical)
            archival.compress_terminal(root, writers_closed=True)
            transferred = {}
            def upload(archive, manifest, **kwargs):
                transferred['bytes'] = archive.read_bytes()
                manifest.update(compressed_sha256=hf_archive.digest(archive),
                    remote={'repo_id':'fake/private','path':'synthetic.gz','revision':'a'*40,'verified':True})
                storage.atomic_json(Path(str(archive) + '.manifest.json'), manifest)
                archive.unlink()
                return {'remote': manifest['remote']}
            def download(manifest, folder):
                target = Path(folder) / 'synthetic.gz'; target.write_bytes(transferred['bytes']); return target
            with patch.object(hf_archive, 'config', return_value={'enabled':True}), \
                 patch.object(hf_archive, 'upload_verified', side_effect=upload), \
                 patch.object(hf_archive, 'download_verified', side_effect=download), \
                 patch.object(storage, 'install_root', return_value=root):
                receipt = archival.upload_terminal(root, {'game':'fixture', 'run_id':'fixture', 'source_commit':'b'*40})
                self.assertEqual(receipt['status'], 'completed')
                self.assertFalse(Path(str(path) + '.gz').exists())
                with storage.open_logical(path, 'rb', expected_sha256=hashlib.sha256(logical).hexdigest()) as stream:
                    self.assertEqual(stream.read(), logical)
                self.assertEqual(list(root.glob('*.gz')), [])

    def test_packaged_foundation_identity_uses_the_created_manifest(self):
        from jaxatari_harness.backends import foundation_instrumentation as hooks
        from jaxatari_harness.runtime_package import MANIFEST
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); source = root/'module.py'; source.write_text('fixture')
            manifest_path = root/MANIFEST; manifest_path.write_text('{}')
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            frozen = {'source_commit':'a'*40, 'upstream_commit':'b'*40,
                'python':'fixture', 'python_sha256':'c'*64, 'packages':{}, 'limitation':'fixture',
                'files':{str(source):digest, str(manifest_path):hashlib.sha256(manifest_path.read_bytes()).hexdigest()}}
            with patch.object(hooks,'ROOT',root), patch.object(hooks,'_required_paths',return_value={source}), \
                 patch('jaxatari_harness.runtime_package.available',return_value={'files':{'module.py':{'sha256':digest}}}):
                owner=hooks.FoundationInstrumentation({},core_source_identity=frozen)
                owner._source({'core_source_identity':frozen})

    def test_fixed_evaluation_uses_same_environment_seed_with_distinct_episode_ids(self):
        starts = []
        class Runtime(ToyRuntime):
            def __init__(self): super().__init__(); self.max_decisions = 1
            def reset(self, seed): starts.append(seed); return super().reset(seed)
        recipe = compile_run(config(evaluation={'metric': 'horizon_return', 'starts':{'fixed':2}, 'frames':4}))
        value = recipe.as_dict(); value['profile'].update(evaluation_start_seed=0, final_max_decisions=1)
        from jaxatari_harness.recipes import ResolvedRecipe, canonical
        with tempfile.TemporaryDirectory() as folder, \
             patch('jaxatari_harness.environments.runtime.Runtime', side_effect=lambda *a, **k: Runtime()), \
             patch('jaxatari_harness.policies.policy_process.PolicyProcess', side_effect=lambda source, **k: Policy(source)):
            rows = [evaluation.final_episode(ResolvedRecipe(canonical(value)), '', seed, Path(folder)/f'{seed}.json')
                    for seed in (100000000, 100000001)]
        self.assertEqual(starts, [0, 0])
        self.assertEqual([r['seed'] for r in rows], [100000000, 100000001])
        self.assertTrue(all(r['status'] == 'completed' for r in rows))
