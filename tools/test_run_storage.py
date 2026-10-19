"""Offline data-loss fixtures. No simulator, reservation, or learner calls."""
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import stat
import subprocess
import tempfile
import unittest
from unittest import mock

SPEC = importlib.util.spec_from_file_location("migration_fixture", Path(__file__).with_name("migrate_run_storage.py"))
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)
S = M.S


class StorageFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="rs-", dir="/private/tmp")
        self.root = Path(self.temp.name) / "repo"
        self.root.mkdir()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "fixture", "--allow-empty"], check=True)
        (self.root / ".local/jaxatari").mkdir(parents=True)
        S.atomic_json(self.root / ".local/jaxatari/run-registry.json", {"runs": {"never-reconstruct": {}}, "next_seed": 1000})
        S.atomic_json(self.root / ".local/jaxatari/run-storage-maintenance.json", {"active": True})
        self.registry_hash = M.digest(self.root / ".local/jaxatari/run-registry.json")

    def tearDown(self):
        # Restore fixture-only readonly directory modes for TemporaryDirectory.
        for directory, dirs, _ in os.walk(self.temp.name):
            for name in dirs:
                p = Path(directory) / name
                if not p.is_symlink():
                    os.chmod(p, 0o700)
        self.temp.cleanup()

    def row(self, identifier, source, target, **extra):
        return {"record_id": identifier, "run_id": identifier, "game": "pong", "kind": "research_run", "path": str(source), "status": {"value": "completed"}, "migration": {"action": "migrate_original", "target": str(target)}, **extra}

    def plan(self, records, **extra):
        inventory = self.root / "inventory.json"
        S.atomic_json(inventory, {"records": records, **extra})
        return M.create_plan(inventory, self.root)

    def assert_registry_preserved(self):
        self.assertEqual(self.registry_hash, M.digest(self.root / ".local/jaxatari/run-registry.json"))

    def test_inventory_snapshot_outlives_code_worktree_and_rejects_drift(self):
        source = self.root / "original"
        source.mkdir()
        (source / "evidence.txt").write_bytes(b"original")
        slots = [{"record_id": "unopened", "path": str(self.root / "absent-native")}]
        plan_path = self.plan([self.row("parent", source, self.root / ".runs/pong/parent")],
                              planned_generation_slots=slots)
        plan = M.read(plan_path)
        original = Path(plan["inventory_path"])
        snapshot = M.inventory_source(plan)
        self.assertNotEqual(original, snapshot)
        self.assertEqual(original.read_bytes(), snapshot.read_bytes())
        plan_bytes = plan_path.read_bytes()
        original.unlink()  # isolated fixture: simulate retired code worktree
        self.assertEqual(str(snapshot), M.pin_inventory(plan_path)["inventory_snapshot"])
        self.assertEqual(plan_bytes, plan_path.read_bytes())
        M.migrate(plan_path, True)
        self.assertEqual(slots, M.read(self.root / ".runs/index.json")["planned_generation_slots"])
        snapshot.write_bytes(b"changed")
        with self.assertRaisesRegex(S.StorageError, "missing or changed"):
            M.pin_inventory(plan_path)
        self.assert_registry_preserved()

    def test_legacy_plan_inventory_can_be_pinned_without_changing_plan(self):
        source = self.root / "original"
        source.mkdir()
        plan_path = self.plan([self.row("parent", source, self.root / ".runs/pong/parent")])
        plan = M.read(plan_path)
        snapshot = M.inventory_source(plan)
        expected = snapshot.read_bytes()
        snapshot.unlink()  # isolated fixture: legacy plan did not retain input
        plan_bytes = plan_path.read_bytes()
        self.assertEqual(str(snapshot), M.pin_inventory(plan_path)["inventory_snapshot"])
        self.assertEqual(expected, snapshot.read_bytes())
        self.assertEqual(plan_bytes, plan_path.read_bytes())
        self.assert_registry_preserved()

    def test_planned_slots_reconstruct_without_creating_runs_or_index(self):
        slots = [{"record_id": "planned-slot", "path": str(self.root / "absent-native"),
                  "status": {"value": "planned_unstarted"}}]
        source = self.root / "original"
        source.mkdir()
        (source / "evidence.txt").write_bytes(b"original")
        plan = self.plan([self.row("parent", source, self.root / ".runs/pong/parent")],
                         planned_generation_slots=slots)
        M.migrate(plan, True)
        self.assertEqual(slots, M.read(self.root / ".runs/index.json")["planned_generation_slots"])
        (self.root / ".runs/index.json").unlink()  # isolated fixture only
        rebuilt = S.rebuild_index(self.root)
        self.assertEqual(slots, rebuilt["planned_generation_slots"])
        self.assertEqual(1, len(rebuilt["records"]))
        self.assertFalse((self.root / ".runs/index.json").exists())
        self.assertFalse(Path(slots[0]["path"]).exists())
        M.rollback(plan, True)
        self.assertFalse((self.root / ".runs/_control/planned-generation-slots.json").exists())
        self.assertEqual(b"original", (source / "evidence.txt").read_bytes())
        self.assert_registry_preserved()

    def test_worktree_resolution_bare_and_start_gate(self):
        worktree = Path(self.temp.name) / "worktree"
        subprocess.run(["git", "-C", str(self.root), "worktree", "add", "--detach", "-q", str(worktree)], check=True)
        self.assertEqual(self.root, S.install_root(worktree))
        self.assertEqual(self.root / ".runs/pong/run-1", S.run_path("pong", "run-1", worktree))
        with self.assertRaises(S.StorageError):
            S.run_path("../other", "run-1", worktree)
        with self.assertRaises(S.StorageError):
            S.require_starts_allowed(worktree)
        S.atomic_json(self.root / ".local/jaxatari/run-storage-maintenance.json", {"active": False})
        S.atomic_json(self.root / ".local/jaxatari/run-storage-routing.json", {"enabled": True, "closed": False, "cutover": True})
        with S.starts_lock(worktree):
            S.require_starts_allowed(worktree)
        bare = Path(self.temp.name) / "bare.git"
        subprocess.run(["git", "init", "--bare", "-q", str(bare)], check=True)
        with self.assertRaises(S.StorageError):
            S.install_root(bare)
        self.assert_registry_preserved()

    def test_longest_segment_prefix_gzip_hash_tombstone_and_cycle(self):
        target = self.root / ".runs/pong/final"
        target.mkdir(parents=True)
        plain = b'{"kept": true}\n'
        with gzip.open(target / "data.json.gz", "wb") as handle:
            handle.write(plain)
        original = self.root / ".local/old/child"
        S.atomic_json(self.root / ".runs/_control/relocations.json", {"rules": [
            {"original_prefix": str(self.root / ".local/old"), "target_prefix": str(self.root / "wrong")},
            {"original_prefix": str(original), "target_prefix": str(target)}], "tombstones": [{"original_prefix": str(self.root / ".local/deleted")}], "absent": []})
        expected = hashlib.sha256(plain).hexdigest()
        self.assertEqual({"kept": True}, S.read_json(original / "data.json", self.root, expected))
        with self.assertRaises(S.StorageError):
            S.resolve_path(original / "data.json", self.root, "0" * 64)
        with self.assertRaises(FileNotFoundError):
            S.resolve_path(self.root / ".local/old-child/data.json", self.root)
        with self.assertRaises(S.StorageError):
            S.resolve_path(self.root / ".local/deleted/data.json", self.root)
        S.atomic_json(self.root / ".runs/_control/relocations.json", {"rules": [
            {"original_prefix": str(original), "target_prefix": str(target)},
            {"original_prefix": str(target), "target_prefix": str(original)}]})
        with self.assertRaises(S.StorageError):
            S.resolve_path(original / "data.json", self.root)

    def test_nested_owners_modes_special_files_components_and_verified_rollback(self):
        source = self.root / ".local/source"
        child = source / "inner"
        child.mkdir(parents=True)
        (source / "config.json").write_bytes(b'{"original": "absolute-paths-remain"}\n')
        (source / "run.json").write_bytes(b'original run.json is not ours\n')
        (source / "policy.py").write_text("def act(): return 0\n")
        os.chmod(source / "policy.py", 0o500)
        os.symlink("policy.py", source / "relative-alias")
        os.symlink(str(child / "data.json"), source / "absolute-alias")
        os.mkfifo(source / "never-open.fifo")
        sock = socket.socket(socket.AF_UNIX)
        sock.bind(str(source / "never-open.socket"))
        sock.close()
        (child / "data.json").write_bytes(b'{"child": 1}\n')
        os.chmod(source, 0o500)
        private = self.root / ".local/early-private"
        capsule = self.root / ".local/early-capsule"
        private.mkdir()
        capsule.mkdir()
        (private / "result.json").write_text('{}')
        (capsule / "policy.py").write_text('pass\n')
        targets = self.root / ".runs/pong"
        parent_target = targets / "parent"
        child_target = parent_target / "generations/child"
        composite_target = targets / "early"
        records = [self.row("parent", source, parent_target), self.row("child", child, child_target), self.row("early", private, composite_target, migration={"target": str(composite_target), "components": [{"source": str(private), "target": str(composite_target / "private")}, {"source": str(capsule), "target": str(composite_target / "capsule")}]}), self.row("deleted", self.root / ".local/absent", targets / "deleted", kind="deleted")]
        original = M.manifest(source)
        plan = self.plan(records)
        M.migrate(plan, True)
        self.assertEqual(0o500, stat.S_IMODE(parent_target.stat().st_mode))
        self.assertEqual(b'original run.json is not ours\n', (parent_target / "run.json").read_bytes())
        self.assertTrue((parent_target / ".run-storage/run.json").is_file())
        self.assertEqual(str(child / "data.json"), os.readlink(parent_target / "absolute-alias"))
        self.assertTrue(stat.S_ISFIFO((parent_target / "never-open.fifo").lstat().st_mode))
        self.assertTrue(stat.S_ISSOCK((parent_target / "never-open.socket").lstat().st_mode))
        self.assertEqual({"child": 1}, S.read_json(child / "data.json", self.root))
        index = json.loads((self.root / ".runs/index.json").read_text())
        rebuilt = S.rebuild_index(self.root)
        self.assertEqual({r['record_id'] for r in index['records']}, {r['record_id'] for r in rebuilt['records']})
        self.assertEqual(4, len(rebuilt['records']))
        self.assertFalse(next(r for r in rebuilt['records'] if r['record_id']=='deleted')['available'])
        with self.assertRaises(S.StorageError):
            S.rebuild_index(self.root, self.root / ".runs/index.json")
        M.migrate(plan, True)  # idempotent verification, no second rename
        M.rollback(plan, True)
        self.assertEqual(original, M.manifest(source))
        self.assertTrue(private.is_dir())
        self.assertTrue(capsule.is_dir())
        M.rollback(plan, True)
        self.assert_registry_preserved()

    def test_interrupted_stage_is_recoverable_and_drift_prevents_rollback(self):
        source = self.root / ".local/source"
        source.mkdir()
        (source / "bytes").write_bytes(b'kept')
        target = self.root / ".runs/pong/run"
        plan = self.plan([self.row("run", source, target)])
        rename = M.rename_owner
        raised = []
        def interrupted(*args):
            rename(*args)
            if not raised:
                raised.append(True)
                raise RuntimeError("injected after atomic rename")
        with mock.patch.object(M, "rename_owner", interrupted):
            with self.assertRaises(RuntimeError):
                M.migrate(plan, True)
        M.migrate(plan, True)
        (target / "bytes").write_bytes(b'changed')
        with self.assertRaises(S.StorageError):
            M.rollback(plan, True)
        self.assertFalse(source.exists())
        self.assertEqual(b'changed', (target / "bytes").read_bytes())

    def test_compression_attestation_roundtrip_metadata_and_idempotency(self):
        source = self.root / ".local/source"
        (source / "capsule").mkdir(parents=True)
        logical = b'{"history": [1,2,3]}\n' * 70000
        (source / "capsule/history.jsonl").write_bytes(logical)
        (source / "capsule/trajectory.jsonl").write_bytes(logical)
        with gzip.open(source / "capsule/trajectory.jsonl.gz", 'wb') as handle:
            handle.write(logical)
        original_gzip_hash = M.digest(source / "capsule/trajectory.jsonl.gz")
        child = source / "retained-attempt"
        (child / "capsule").mkdir(parents=True)
        (child / "capsule/history.jsonl").write_bytes(logical)
        (source / "capsule/config.json").write_bytes(b' ' * (1024 * 1024 + 1))
        (source / "result.json").write_bytes(b'{"status":"completed"}\n')
        (source / 'status.json').write_text('{"state":"completed","learner_exit_code":0}')
        os.chmod(source / "capsule/history.jsonl", 0o400)
        os.chmod(source / "capsule", 0o500)
        target = self.root / ".runs/pong/run"
        plan = self.plan([self.row("run", source, target, result_path=str(source / "result.json"), result_summary={"status":"completed"}, status={"value":"completed","source":str(source/"status.json")}), self.row("failed-child", child, target / 'retained-attempts/failed', status={"value":"failed"})])
        result_hash = M.digest(source / "result.json")
        M.migrate(plan, True)
        attestation = self.root / "closed.json"
        S.atomic_json(attestation, {"schema":"foundry-compression-attestation-v1", "records":[{"record_id":"run", "successful":True, "writers_closed":True, "result_sha256":result_hash, "snapshot_utc":M.now()}]})
        unlink = Path.unlink
        interrupted = []
        history_path = target/'capsule/history.jsonl'
        def interrupted_unlink(path, *args, **kwargs):
            result = unlink(path, *args, **kwargs)
            if path == history_path and not interrupted:
                interrupted.append(True)
                raise RuntimeError('injected after unlink, before final compression journal')
            return result
        with mock.patch.object(Path, 'unlink', interrupted_unlink):
            with self.assertRaisesRegex(RuntimeError, 'injected after unlink'):
                M.compress(plan, attestation)
        result = M.compress(plan, attestation)
        self.assertEqual(2, result['compressed_files'])
        self.assertFalse((target / "capsule/history.jsonl").exists())
        self.assertTrue((target / "capsule/config.json").exists())
        self.assertTrue((target / 'retained-attempts/failed/capsule/history.jsonl').exists())
        self.assertEqual(0o500, stat.S_IMODE((target / "capsule").stat().st_mode))
        self.assertEqual(0o400, stat.S_IMODE((target / "capsule/history.jsonl.gz").stat().st_mode))
        with S.open_logical(source / "capsule/history.jsonl", "rb", self.root, hashlib.sha256(logical).hexdigest()) as handle:
            self.assertEqual(logical, handle.read())
        self.assertEqual(result['compressed_files'], M.compress(plan, attestation)['compressed_files'])
        self.assertEqual('complete', M.verify(plan)['state'])
        M.rollback(plan, True)
        self.assertEqual(logical, (source / 'capsule/history.jsonl').read_bytes())
        self.assertEqual(0o400, stat.S_IMODE((source / 'capsule/history.jsonl').stat().st_mode))
        self.assertFalse((source / 'capsule/history.jsonl.gz').exists())
        self.assertEqual(original_gzip_hash, M.digest(source / 'capsule/trajectory.jsonl.gz'))
        self.assertEqual(logical, (source / 'retained-attempt/capsule/history.jsonl').read_bytes())
        self.assert_registry_preserved()

    def test_unknown_gzip_symlink_and_frozen_source_drift_are_refused(self):
        source = self.root / '.local/source'
        (source / 'capsule').mkdir(parents=True)
        logical = b'{"kept":1}\n' * 100000
        (source / 'capsule/history.jsonl').write_bytes(logical)
        (source / 'result.json').write_text('{"status":"completed"}')
        (source / 'status.json').write_text('{"state":"completed","learner_exit_code":0}')
        target = self.root / '.runs/pong/run'
        plan = self.plan([self.row('run', source, target, result_path=str(source/'result.json'), status={'value':'completed','source':str(source/'status.json')})])
        expected_result = M.digest(source/'result.json')
        M.migrate(plan, True)
        attestation = self.root/'closed.json'
        S.atomic_json(attestation, {'schema':'foundry-compression-attestation-v1','records':[{'record_id':'run','successful':True,'writers_closed':True,'result_sha256':expected_result,'snapshot_utc':M.now()}]})
        compressed = target/'capsule/history.jsonl.gz'
        with gzip.open(compressed, 'wb') as handle:
            handle.write(logical)
        with self.assertRaisesRegex(S.StorageError, 'Unknown existing compressed'):
            M.compress(plan, attestation)
        compressed.unlink()
        os.symlink(target/'result.json', compressed)
        with self.assertRaisesRegex(S.StorageError, 'not an ordinary file'):
            M.compress(plan, attestation)
        compressed.unlink()
        history = target/'capsule/history.jsonl'
        before = history.stat()
        history.write_bytes(b'{"drift":1}\n' * 100000)
        os.utime(history, ns=(before.st_atime_ns,before.st_mtime_ns))
        with self.assertRaisesRegex(S.StorageError, 'frozen original owner manifest'):
            M.compress(plan, attestation)
        self.assertTrue(history.exists())

    def test_completed_nonzero_requires_accepted_budget_or_held_finish(self):
        rows = []
        for identifier, code in [('ambiguous-minus15', -15), ('ambiguous-plus15', 15), ('ambiguous-plus1', 1), ('budget', -15), ('held', -9)]:
            source = self.root / '.local' / identifier
            (source / 'capsule').mkdir(parents=True)
            (source / 'capsule/history.jsonl').write_bytes(b'{"history":1}\n' * 100000)
            status = {'state':'completed', 'learner_exit_code':code, 'learning_budget_exhausted':identifier == 'budget'}
            result = {'status':'completed'}
            if identifier == 'held':
                completion = {'protocol':'held-finish-ready-v1', 'state':'ready-stopped-and-closed',
                    'held_request':{'protocol':'held-finish-ready-v1','request_id':'original-request','policy_sha256':'original-policy'},
                    'closed_accounting':{'charged_native_frames':42}}
                status.update(learning_stop_reason='explicit_finish',learner_status='ready_stopped',completion=completion,
                              gameplay_status='completed',reporting_status='succeeded',native_capture={'drain_threads_stopped':True})
                result.update(learner_exit_code=-9,learning_stop_reason='explicit_finish',learner_status='ready_stopped',
                              gameplay_status='completed',reporting_status='succeeded',completion=completion)
            S.atomic_json(source/'status.json',status)
            S.atomic_json(source/'result.json',result)
            rows.append(self.row(identifier,source,self.root/'.runs/pong'/identifier,
                        status={'value':'completed','source':str(source/'status.json')},result_path=str(source/'result.json')))
        plan_path = self.plan(rows)
        M.migrate(plan_path,True)
        plan = M.read(plan_path)
        by_id = {r['record_id']:r for r in plan['records']}
        for identifier in ('ambiguous-minus15','ambiguous-plus15','ambiguous-plus1'):
            with self.assertRaisesRegex(S.StorageError,'nonzero learner exit'):
                M.qualify_compression(plan,by_id[identifier])
        self.assertEqual('completed_held_finish_ready_stopped_and_closed',M.qualify_compression(plan,by_id['held'])['qualification'])
        self.assertEqual('completed_accepted_learning_budget_stop',M.qualify_compression(plan,by_id['budget'])['qualification'])
        declarations = [{'record_id':r['record_id'],'successful':True,'writers_closed':True,'snapshot_utc':M.now(),
                         'result_sha256':M.digest(Path(r['current_path'])/'result.json')} for r in plan['records']]
        attest = self.root/'strict-closed.json'
        S.atomic_json(attest,{'schema':'foundry-compression-attestation-v1','records':declarations})
        with self.assertRaisesRegex(S.StorageError,'nonzero learner exit'):
            M.compress(plan_path,attest)
        self.assertFalse(any((Path(r['current_path'])/'capsule/history.jsonl.gz').exists() for r in plan['records']))
        S.atomic_json(attest,{'schema':'foundry-compression-attestation-v1','records':[d for d in declarations if d['record_id'] in ('held','budget')]})
        self.assertEqual(2,M.compress(plan_path,attest)['compressed_files'])
        # A later edited status cannot replace original phase evidence.
        S.atomic_json(Path(by_id['ambiguous-minus15']['current_path'])/'status.json',{'state':'completed','learner_exit_code':0})
        with self.assertRaisesRegex(S.StorageError,'original manifest'):
            M.qualify_compression(plan,by_id['ambiguous-minus15'])

    def test_finished_search_requires_actual_final_gameplay_and_reporting(self):
        rows=[]
        for identifier, reporting in [('search-good','succeeded'),('search-bad','failed')]:
            source=self.root/'.local'/identifier
            source.mkdir()
            S.atomic_json(source/'search-state.json',{'phase':'finished'})
            S.atomic_json(source/'result.json',{'gameplay_status':'completed','reporting_status':reporting,'scoring':{'status':'complete'}})
            rows.append(self.row(identifier,source,self.root/'.runs/pong'/identifier,
                status={'value':'finished','source':str(source/'search-state.json')},result_path=str(source/'result.json')))
        path=self.plan(rows)
        M.migrate(path,True)
        plan=M.read(path)
        self.assertEqual('finished_search_completed_gameplay_succeeded_reporting',M.qualify_compression(plan,plan['records'][0])['qualification'])
        with self.assertRaisesRegex(S.StorageError,'gameplay/reporting'):
            M.qualify_compression(plan,plan['records'][1])

    def test_register_and_rebuild_keep_new_run_active_and_original_metadata(self):
        owner = self.root/'.runs/pong/future-run'
        owner.mkdir(parents=True)
        original = b'{"belongs":"original"}\n'
        (owner/'run.json').write_bytes(original)
        row = S.register_run({'run_id':'future-run','game':'pong'}, self.root)
        self.assertEqual('active_or_prepared', row['storage_state'])
        self.assertEqual(original, (owner/'run.json').read_bytes())
        self.assertEqual(str(owner/'.run-storage/run.json'), row['metadata_path'])
        self.assertEqual('future-run', S.rebuild_index(self.root)['records'][0]['run_id'])

    def test_failed_or_unclosed_run_never_compressed(self):
        source = self.root / ".local/source"
        source.mkdir()
        (source / "result.json").write_text('{}')
        plan = self.plan([self.row("failed", source, self.root / ".runs/pong/failed", status={"value":"failed"}, result_path=str(source / "result.json"))])
        M.migrate(plan, True)
        attestation = self.root / "closed.json"
        S.atomic_json(attestation, {"schema":"foundry-compression-attestation-v1", "records":[{"record_id":"failed", "successful":True, "writers_closed":True, "result_sha256":M.digest(self.root / '.runs/pong/failed/result.json'), "snapshot_utc":M.now()}]})
        with self.assertRaises(S.StorageError):
            M.compress(plan, attestation)


if __name__ == '__main__':
    unittest.main()
