"""Offline lifecycle fixtures. No simulator, model, reservation or real run I/O."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import socket
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from jaxatari_harness import native_archival as L
from jaxatari_harness import storage as S


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='far-', dir='/private/tmp')
        self.base = Path(self.temp.name).resolve()
        self.repo = self.base / 'repo'
        self.repo.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.repo)], check=True)
        self.neutral = self.base / 'neutral'
        self.neutral.mkdir()
        self.neutral_patch = patch.object(L, 'NEUTRAL', self.neutral)
        self.neutral_patch.start()
        put(self.repo / '.local/jaxatari/run-registry.json', {'schema': 'fixture', 'entries': []})
        put(self.repo / '.local/jaxatari/run-storage-routing.json', {'enabled': True, 'closed': False, 'cutover': True})
        self.run = S.run_path('kingkong', 'future-fixture', self.repo)
        self.run.mkdir(parents=True)
        self.owner = S.register_run({'record_id': 'parent-fixture', 'run_id': self.run.name, 'game': 'kingkong',
                                     'status': {'value': 'original-scientific-label'}, 'source_commit': 'original-pin'}, self.repo)
        self.contexts = []
        code = 'def act(observation):\n    return 0\n'
        candidate = hashlib.sha256(code.encode()).hexdigest()
        records = []
        for slot in (1, 2):
            path = self.neutral / uuid.uuid4().hex
            path.mkdir()
            record = dict(slot=slot, code=code, candidate_sha=candidate,
                          attempt_status='completed' if slot == 1 else 'failed', policy_status='not_checked')
            put(path / 'receipt.json', dict(slot_record=record, study_plan_sha256='1' * 64, suspended=False,
                consumed_slot=dict(slot=slot, consumed=True, study_plan_sha256='1' * 64,
                    receipt_id=f'{self.run.name}:slot:{slot}', run_directory=str(path)),
                generation=dict(attempt_status=record['attempt_status'], submission_status='source_received',
                    code=code, candidate_sha=candidate, capture_complete=True, exit_code=0, stop_reason='natural_exit'),
                syntax=dict(status='syntax_valid', candidate_sha=candidate)))
            records.append({**record, 'policy_status': 'valid' if slot == 1 else 'invalid'})
            put(self.run / f'admission-slot-{slot}.json', dict(candidate_sha=candidate,
                policy_status='valid' if slot == 1 else 'invalid', admission_status='admitted' if slot == 1 else 'rejected',
                failure_stage=None))
            (path / 'policy.py').write_text('original source identity\n')
            (path / 'received_source.py').write_text(code)
            (path / 'alias.py').symlink_to('policy.py')
            (path / 'history.jsonl').write_bytes(b'{"value":42}\n' * 100000)
            self.contexts.append({'slot': slot, 'path': str(path), 'archive_path': str(self.run / 'generations' / path.name)})
        self.contexts.append({'slot': 3, 'path': str(self.neutral / uuid.uuid4().hex), 'archive_path': ''})
        self.contexts[-1]['archive_path'] = str(self.run / 'generations' / Path(self.contexts[-1]['path']).name)
        self.original_modes = {c['path']: 0o500 for c in self.contexts[:2]}
        for source, mode in self.original_modes.items():
            Path(source).chmod(mode)
        put(self.run / 'plan.json', {'run_root': str(self.run), 'search_id': self.run.name, 'plan_sha256': 'original-plan-pin',
            'study_plan_sha256': '1' * 64, 'generation_roots': [c['path'] for c in self.contexts]})
        put(self.run / 'native-contexts.json', {'schema': L.OWNERSHIP, 'run_root': str(self.run), 'run_id': self.run.name,
             'game': 'kingkong', 'plan_sha256': 'original-plan-pin', 'contexts': self.contexts, 'parent_process_identity': None})
        put(self.run / 'outer-receipt.json', {'status': 'finished'})
        put(self.run / 'search-state.json', {'phase': 'finished', 'plan_sha256': 'original-plan-pin', 'records': records})
        put(self.run / 'final/result.json', {'gameplay_status': 'completed', 'reporting_status': 'succeeded',
            'learner_status': 'frozen_selected_policy', 'runtime_and_policy_unchanged': True, 'controller_phase': 'finished',
            'scoring': {'status': 'complete', 'panel_identity_complete': True, 'valid_n': 2, 'planned_denominator': 2}})
        (self.run / 'history.jsonl').write_bytes(b'{"value":42}\n' * 100000)
        self.export = self.base / 'closure-export.json'
        self.attest = self.base / 'attestation.json'
        self.refresh()
        self.monitor = patch.object(L, '_writer_snapshot', return_value={'observed_at_utc': L.now(), 'open_file_checks': [], 'processes': []})
        self.monitor.start()

    def tearDown(self):
        self.monitor.stop()
        self.neutral_patch.stop()
        for directory, dirs, _ in os.walk(self.base):
            for name in dirs:
                path = Path(directory) / name
                if not path.is_symlink():
                    path.chmod(0o700)
        self.temp.cleanup()

    def refresh(self):
        evidence = [self.run / p for p in ('native-contexts.json', 'plan.json', 'outer-receipt.json', 'search-state.json', 'final/result.json')]
        evidence += [Path(c['path']) / 'receipt.json' for c in self.contexts if Path(c['path']).exists()]
        trees = []
        for context in self.contexts:
            path = Path(context['path'])
            manifest = L.tree_manifest(path) if path.exists() else None
            trees.append({'path': str(path), 'current_path': str(path) if path.exists() else None, 'manifest': manifest,
                          'manifest_sha256': L.manifest_sha256(manifest) if manifest is not None else None})
        export = {'schema': L.EXPORT, 'run_root': str(self.run), 'run_id': self.run.name, 'plan_sha256': 'original-plan-pin',
                  'snapshot_utc': L.now(), 'ownership_sha256': L.digest(self.run / 'native-contexts.json'),
                  'contexts': [{**c, 'receipt_available': Path(c['path']).exists()} for c in self.contexts],
                  'evidence': [{'path': str(p), 'sha256': L.digest(p)} for p in evidence], 'observed_processes': [], 'trees': trees}
        put(self.export, export)
        attest = L.attestation_template(self.run, self.export, self.repo)
        self.assertIsNone(attest['all_writers_closed'])
        attest.update(all_writers_closed=True, attested_by='offline fixture explicit closure', observed_at_utc=L.now())
        put(self.attest, attest)

    def finalize(self, compress=False):
        return L.finalize_native_contexts(self.run, self.attest, L.digest(self.attest), self.repo, compress)

    def context_proof(self, context):
        admission = self.run / f"admission-slot-{context['slot']}.json"
        state = self.run / 'search-state.json'
        receipt = Path(context['path']) / 'receipt.json'
        return dict(path=context['path'], accepted=True, result_path=str(receipt), logical_sha256=L.digest(receipt),
            parent_admission=dict(path=str(admission), sha256=L.digest(admission)),
            parent_search_state=dict(path=str(state), sha256=L.digest(state)))

    def test_move_modes_symlinks_specials_catalog_idempotence(self):
        source = Path(self.contexts[0]['path'])
        source.chmod(0o700)
        os.mkfifo(source / 'fifo')
        sock = socket.socket(socket.AF_UNIX)
        sock.bind(str(source / 'socket'))
        sock.close()
        (source / 'run.json').write_text('{"authentic":"original metadata"}')
        source.chmod(0o500)
        self.refresh()
        original = json.loads(self.export.read_text())['trees'][0]['manifest']
        self.assertEqual({e['type'] for e in original} & {'socket', 'fifo'}, {'socket', 'fifo'})
        report = self.finalize()
        self.assertEqual((report['archived_contexts'], report['absent_slots']), (2, 1))
        self.assertEqual(report['scientific_status'], {'value': 'original-scientific-label'})
        target = Path(self.contexts[0]['archive_path'])
        self.assertFalse(source.exists())
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o500)
        self.assertEqual(os.readlink(target / 'alias.py'), 'policy.py')
        self.assertEqual(json.loads((target / 'run.json').read_text()), {'authentic': 'original metadata'})
        self.assertTrue((target / '.run-storage/run.json').is_file())
        self.assertEqual(S.resolve_path(source / 'policy.py', self.repo), target / 'policy.py')
        before = L.digest(self.run / 'final/result.json')
        self.finalize()
        self.assertEqual(L.digest(self.run / 'final/result.json'), before)
        index = S.rebuild_index(self.repo)
        self.assertEqual(len(index['records']), 3)
        self.assertEqual(next(r for r in index['records'] if r['record_id'] == 'parent-fixture')['source_commit'], 'original-pin')

    def test_drift_or_unknown_target_refuses_before_any_move(self):
        bad = Path(self.contexts[1]['path']) / 'policy.py'
        bad.write_text('changed after attestation')
        with self.assertRaisesRegex(S.StorageError, 'differ'):
            self.finalize()
        self.assertTrue(all(Path(c['path']).exists() for c in self.contexts[:2]))
        self.refresh()
        target = Path(self.contexts[1]['archive_path'])
        target.mkdir(parents=True)
        with self.assertRaisesRegex(S.StorageError, 'already exists'):
            self.finalize()
        self.assertTrue(all(Path(c['path']).exists() for c in self.contexts[:2]))

    def test_external_attestation_and_current_writer_checks_required(self):
        value = json.loads(self.attest.read_text())
        value['all_writers_closed'] = None
        put(self.attest, value)
        with self.assertRaisesRegex(S.StorageError, 'whole-writer'):
            self.finalize()
        self.refresh()
        with patch.object(L, '_writer_snapshot', side_effect=S.StorageError('open writer fixture')):
            with self.assertRaisesRegex(S.StorageError, 'open writer'):
                self.finalize()
        with self.assertRaisesRegex(S.StorageError, 'reviewed bytes'):
            L.finalize_native_contexts(self.run, self.attest, '0' * 64, self.repo)
        self.assertTrue(all(Path(c['path']).exists() for c in self.contexts[:2]))

    def test_success_compression_does_not_expand_to_failed_native_child(self):
        attest = json.loads(self.attest.read_text())
        attest['compression_success'] = {'accepted': True, 'result_path': str(self.run / 'final/result.json'), 'logical_sha256': L.digest(self.run / 'final/result.json')}
        context = self.contexts[0]
        attest['compression_context_success'] = [self.context_proof(context)]
        put(self.attest, attest)
        root_history = (self.run / 'history.jsonl').read_bytes()
        original_stat = (self.run / 'history.jsonl').stat()
        report = self.finalize(compress=True)
        self.assertEqual(report['compressed_files'], 2)
        self.assertFalse((self.run / 'history.jsonl').exists())
        with S.open_logical(self.run / 'history.jsonl', 'rb', self.repo) as stream:
            self.assertEqual(stream.read(), root_history)
        self.assertEqual((self.run / 'history.jsonl.gz').stat().st_mtime_ns, original_stat.st_mtime_ns)
        self.assertTrue((Path(self.contexts[1]['archive_path']) / 'history.jsonl').exists())
        self.assertFalse((Path(self.contexts[1]['archive_path']) / 'history.jsonl.gz').exists())
        self.finalize(compress=True)

    def test_failed_context_success_claim_and_unaccepted_parent_refused(self):
        attest = json.loads(self.attest.read_text())
        context = self.contexts[1]
        attest['compression_context_success'] = [self.context_proof(context)]
        put(self.attest, attest)
        with self.assertRaisesRegex(S.StorageError, 'accepted successful'):
            self.finalize(compress=True)
        self.assertTrue((Path(context['path']) / 'history.jsonl').exists())
        self.assertFalse(Path(context['archive_path']).exists())
        # Failed contexts were preserved with all their bytes; scientific status never changes.
        self.assertEqual(json.loads((self.run / 'run.json').read_text())['record']['status'], {'value': 'original-scientific-label'})

    def test_rename_interruption_after_move_resumes(self):
        original = os.rename
        count = [0]
        def interrupted(source, target):
            original(source, target)
            count[0] += 1
            if count[0] == 1:
                raise OSError('injected after move')
        with patch.object(L.os, 'rename', side_effect=interrupted):
            with self.assertRaisesRegex(OSError, 'after move'):
                self.finalize()
        self.assertEqual(stat.S_IMODE(Path(self.contexts[0]['archive_path']).stat().st_mode), 0o500)
        self.assertEqual(self.finalize()['archived_contexts'], 2)

    def test_metadata_publication_interruption_resumes(self):
        original = S.register_run
        count = [0]
        def interrupted(record, repository):
            result = original(record, repository)
            count[0] += 1
            if count[0] == 1:
                raise OSError('injected after overview publication')
            return result
        with patch.object(S, 'register_run', side_effect=interrupted):
            with self.assertRaisesRegex(OSError, 'overview publication'):
                self.finalize()
        self.assertEqual(self.finalize()['archived_contexts'], 2)

    def test_compression_publication_and_unlink_interruptions_resume(self):
        attest = json.loads(self.attest.read_text())
        context = self.contexts[0]
        attest['compression_context_success'] = [self.context_proof(context)]
        put(self.attest, attest)
        original_link = os.link
        def interrupted_link(source, target):
            original_link(source, target)
            raise OSError('injected after gzip publication')
        with patch.object(L.os, 'link', side_effect=interrupted_link):
            with self.assertRaisesRegex(OSError, 'gzip publication'):
                self.finalize(compress=True)
        target = Path(context['archive_path'])
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o500)
        original_unlink = Path.unlink
        def interrupted_unlink(path, *args, **kwargs):
            result = original_unlink(path, *args, **kwargs)
            if path == target / 'history.jsonl':
                raise OSError('injected after original unlink')
            return result
        with patch.object(Path, 'unlink', interrupted_unlink):
            with self.assertRaisesRegex(OSError, 'original unlink'):
                self.finalize(compress=True)
        self.assertEqual(self.finalize(compress=True)['compressed_files'], 1)
        self.assertFalse((target / 'history.jsonl').exists())
        self.assertTrue((target / 'history.jsonl.gz').is_file())

    def test_writer_monitor_is_fail_closed_and_checks_lifetime(self):
        self.monitor.stop()
        identity = {'pid': 12345, 'uid': os.getuid(), 'started_at': [4, 5]}
        with patch.object(L, '_current_identity', return_value=identity):
            with self.assertRaisesRegex(S.StorageError, 'still alive'):
                L._writer_snapshot([identity], [self.run])
        with patch.object(L, '_current_identity', return_value={'pid': 12345, 'uid': os.getuid(), 'started_at': [8, 9]}), patch.object(L.shutil, 'which', return_value='/fixture/lsof'), patch.object(L.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, 'p888\nf3\naw\n', '')):
            with self.assertRaisesRegex(S.StorageError, 'Open writers'):
                L._writer_snapshot([identity], [self.run])
        with patch.object(L.shutil, 'which', return_value=None):
            with self.assertRaisesRegex(S.StorageError, 'lsof is required'):
                L._writer_snapshot([], [self.run])
        self.monitor.start()


if __name__ == '__main__':
    unittest.main()
