"""Offline tests of current catalog policy-reference acceptance."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

SPEC = importlib.util.spec_from_file_location('cutover', Path(__file__).with_name('verify_run_storage_cutover.py'))
CUTOVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CUTOVER)


class PolicyReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='policy-reference-', dir='/private/tmp')
        self.root = Path(self.temp.name)
        self.storage = Mock()
        self.storage.StorageError = RuntimeError
        def resolve(path, repository, expected_sha256):
            path = Path(path)
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected_sha256:
                raise RuntimeError('logical hash mismatch')
            return path
        self.storage.resolve_path.side_effect = resolve
        self.selected = self.reference('policy.py', 'selected-original')
        self.support = self.reference('original-support.py', 'support-original')
        self.original = {'record_id':'fixture', 'selected_policy_references':[self.selected], 'support_policy_references':[self.support]}
        self.current = {**self.original, 'selected_policy_references':[dict(self.selected)], 'support_policy_references':[dict(self.support)]}

    def tearDown(self):
        self.temp.cleanup()

    def reference(self, filename, content):
        path = self.root / filename
        path.write_text(content)
        return {'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'role':'original-role'}

    def test_original_subset_and_extra_hash_bound_support_are_checked_and_counted(self):
        extra = self.reference('jump_arc.py','newly corroborated support')
        evidence = self.reference('supervisor-final.json','original final manifest')
        extra['evidence'] = {'path':evidence['path'],'sha256':evidence['sha256']}
        self.current['support_policy_references'].append(extra)
        counts = CUTOVER.verify_policy_references(self.storage,self.original,self.current,self.root)
        self.assertEqual({'selected_policy_references':1,'support_policy_references':2},counts)
        self.assertEqual(self.storage.resolve_path.call_count,4)
        Path(extra['path']).write_text('changed support')
        with self.assertRaisesRegex(RuntimeError,'hash mismatch'):
            CUTOVER.verify_policy_references(self.storage,self.original,self.current,self.root)

    def test_original_reference_cannot_be_removed_or_relabelled(self):
        for category in ('selected_policy_references','support_policy_references'):
            current = {**self.current, category:[]}
            with self.assertRaisesRegex(AssertionError,'changed or disappeared'):
                CUTOVER.verify_policy_references(self.storage,self.original,current,self.root)
            current[category] = [{**self.original[category][0], 'role':'rewritten-role'}]
            with self.assertRaisesRegex(AssertionError,'changed or disappeared'):
                CUTOVER.verify_policy_references(self.storage,self.original,current,self.root)

    def test_unavailable_historical_refs_preserve_metadata_and_must_not_resolve(self):
        # exists defaults to true in retained metadata even after intentional
        # deletion. Verify unavailability without passing the historical hash.
        self.storage.resolve_path.side_effect = RuntimeError('Historical path is tombstones: fixture')
        counts = CUTOVER.verify_policy_references(self.storage,self.original,self.current,self.root,available=False)
        self.assertEqual({'selected_policy_references':0,'support_policy_references':0},counts)
        self.assertTrue(all(len(call.args) == 2 for call in self.storage.resolve_path.call_args_list))
        self.storage.resolve_path.side_effect = FileNotFoundError('historical bytes absent')
        CUTOVER.verify_policy_references(self.storage,self.original,self.current,self.root,available=False)
        self.storage.resolve_path.side_effect = None
        self.storage.resolve_path.return_value = self.root/'unexpectedly-restored.py'
        with self.assertRaisesRegex(AssertionError,'Unavailable historical policy reference resolved'):
            CUTOVER.verify_policy_references(self.storage,self.original,self.current,self.root,available=False)
        changed = {**self.current,'support_policy_references':[]}
        self.storage.resolve_path.side_effect = FileNotFoundError('historical bytes absent')
        with self.assertRaisesRegex(AssertionError,'changed or disappeared'):
            CUTOVER.verify_policy_references(self.storage,self.original,changed,self.root,available=False)
        self.storage.resolve_path.side_effect = RuntimeError('Relocation cycle')
        with self.assertRaisesRegex(RuntimeError,'Relocation cycle'):
            CUTOVER.verify_policy_references(self.storage,self.original,self.current,self.root,available=False)

    def test_extra_support_requires_hash_and_its_evidence_is_verified(self):
        self.current['support_policy_references'].append({'path':str(self.root/'unbound.py')})
        with self.assertRaisesRegex(AssertionError,'lacks a SHA-256'):
            CUTOVER.verify_policy_references(self.storage,self.original,self.current,self.root)
        self.current['support_policy_references'].pop()
        extra = self.reference('support.py','support')
        evidence = self.reference('manifest.json','frozen evidence')
        extra['evidence'] = {'path':evidence['path'],'sha256':evidence['sha256']}
        self.current['support_policy_references'].append(extra)
        Path(evidence['path']).write_text('changed evidence')
        with self.assertRaisesRegex(RuntimeError,'hash mismatch'):
            CUTOVER.verify_policy_references(self.storage,self.original,self.current,self.root)


if __name__ == '__main__':
    unittest.main()
