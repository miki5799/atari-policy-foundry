"""Focused local admission/identity/capture countercases; no actual game/CLI/model."""
import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/'common'),str(BASE/'context_maintenance_checks')]
from recovery_fixture_worker import broker_module
from test_integrated_recovery import supervisor_module
import telemetry_contract as quota
import telemetry_capture
from telemetry import TelemetryFailure,reconstruct
import storage_contract as storage

FACTS={}


def prepare_module():
    spec=importlib.util.spec_from_file_location('telemetry_foundation_prepare',BASE/'prepare.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


class AdoptionTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name).resolve();self.private=self.root/'private';self.private.mkdir()
        self.module=broker_module();self.brokers=[]
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for broker in self.brokers:
            if not broker._closed:broker.close()

    def broker(self,slots=100,log_bytes=None,resume=False):
        selected=quota.profile(120,event_slots=slots,log_bytes=log_bytes or 16384*slots)
        broker=self.module.Broker(self.root/'capsule',self.private,time.time()+60,120,
            game='synthetic-fixture',development_folds={'exploration':[0],'validation-a':[[1]],'validation-b':[[2]]},
            durable=True,resume=resume,runtime_identity={'source_commit':'synthetic-local'},
            storage_contract=storage.profile(120),telemetry_contract=selected)
        self.brokers.append(broker);return broker

    def request(self,broker,rid='a'*32,**request):
        self.module.write_json(broker.mailbox/'requests'/(rid+'.json'),request)
        return broker.poll_once()

    def test_selection_closure_and_no_private_capsule(self):
        prepare=prepare_module()
        base=prepare.export('seaquest',self.root/'base','local-uninstrumented')
        config=prepare.export('seaquest',self.root/'selected','local-instrumented',instrumented=True)
        self.assertEqual(len(prepare.contract_metadata(base)),18)
        self.assertEqual(len(prepare.contract_metadata(config)),22)
        self.assertEqual(base['storage_contract'],config['storage_contract'])
        self.assertEqual(base['scoring_contract'],config['scoring_contract'])
        self.assertEqual(config['scaffold_revision'],quota.SCAFFOLD_REVISION)
        self.assertEqual(set(Path(config['capsule_dir']).iterdir()),{Path(config['capsule_dir'])/n for n in prepare.PUBLIC_FILES})
        self.assertFalse(Path(config['private_dir']).exists())
        text=(Path(config['capsule_dir'])/'TOOLS.md').read_text()
        self.assertIn('does not reserve disk exclusively',text)
        self.assertNotIn('events.jsonl',text)
        for name in ('telemetry.py','telemetry_contract.py','telemetry_capture.py','transport_observer.py','broker.py','evaluations.py','supervisor.py','learner_context.py'):
            self.assertIn('common/'+name,config['telemetry_source_closure'])
            self.assertIn('common/'+name,config['storage_source_closure'])
        rejected=[]
        for field in quota.FIELDS:
            changed=copy.deepcopy(config);changed[field]='synthetic-drift'
            with patch.object(prepare.learner_context.subprocess,'check_output') as native:
                with self.assertRaises((ValueError,TypeError)):prepare.learner_context.inspect(changed,require_auth=True)
                native.assert_not_called()
            rejected.append(field)
        FACTS['selection']={'composition_fields':22,'unselected_fields':18,'public_files':list(prepare.PUBLIC_FILES),'pre_cli_drift_rejected':rejected,'private_exported':False}

    def test_low_disk_before_auth_allocation_or_output(self):
        prepare=prepare_module();target=self.root/'absent'
        def git(command,**kwargs):
            if '--porcelain' in command:return ''
            if '--git-common-dir' in command:return str(self.root/'.git')+'\n'
            if '--abbrev-ref' in command:return 'synthetic-local\n'
            return 'synthetic-local-source\n'
        with patch.object(prepare.subprocess,'check_output',side_effect=git),patch.object(storage,'ensure_database_capacity'),patch.object(quota.shutil,'disk_usage',return_value=type('Disk',(),{'free':0})()),patch.object(prepare.learner_context,'inspect') as auth:
            with self.assertRaises(quota.TelemetryQuotaError):prepare.start('seaquest',target,'local-disk-refused',instrumented=True)
            auth.assert_not_called()
        self.assertFalse(target.exists())
        self.assertFalse((self.root/'.local/jaxatari/run-registry.lock').exists())
        FACTS['disk']={'pre_auth':True,'pre_registry_open':True,'output_created':False,'exclusive_reservation':False}

    def test_reservation_runtime_and_freeze_bind_all_new_fields(self):
        prepare=prepare_module();config=prepare.export('seaquest',self.root/'export','local-identity',instrumented=True)
        module=supervisor_module();self.assertEqual(module.validate_resources(config),prepare.contract_metadata(config))
        for field in quota.FIELDS:
            ready=copy.deepcopy(config);ready['status']='reserved-ready'
            reserved=copy.deepcopy(ready);reserved[field]='synthetic-reservation-drift'
            ready['reservation_path']=str(self.root/'reservation-fixture.json')
            Path(ready['reservation_path']).write_text(json.dumps(reserved))
            path=self.root/'config-fixture.json';path.write_text(json.dumps(ready))
            with patch.object(sys,'argv',['supervisor','--config',str(path)]),patch.object(module.learner_context,'prepare') as auth:
                with self.assertRaisesRegex(ValueError,'reservation/config mismatch'):module.main()
                auth.assert_not_called()
        def git(command):return b'' if 'ls-files' in command else b'synthetic-upstream\n'
        with patch.object(module.subprocess,'check_output',side_effect=git),patch.object(module.importlib.metadata,'distributions',return_value=[]):
            before=module.runtime_identity()
            for name in ('telemetry.py','telemetry_contract.py','telemetry_capture.py','transport_observer.py'):
                target=BASE/'common'/name;self.assertIn(str(target),before['files'])
                original=module.sha
                with patch.object(module,'sha',side_effect=lambda p:'byte-drift' if Path(p)==target else original(p)):
                    self.assertNotEqual(module.runtime_identity(),before)
        tree=ast.parse((BASE/'common/supervisor.py').read_bytes())
        freeze=next(n.value for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='freeze' for t in n.targets))
        self.assertTrue(any(k is None and isinstance(v,ast.Name) and v.id=='composition' for k,v in zip(freeze.keys,freeze.values)))
        FACTS['identity']={'reservation_fields_checked':list(quota.FIELDS),'runtime_byte_drift_rejected':4,'freeze_uses_validated_composition':True}

    def test_independent_byte_event_stream_and_no_refund(self):
        observations={}
        for label,slots,byte_slots in (('event',4,10),('byte',100,3)):
            private=self.root/label;private.mkdir();selected=quota.profile(120,event_slots=slots,log_bytes=16384*byte_slots,streams=1)
            writer=quota.BoundedEventWriter(private,selected,storage.profile(120))
            writer.emit('broker_opened',boundary='broker_dispatch')
            with self.assertRaises(quota.TelemetryQuotaError):writer.admit(2 if label=='event' else 1)
            with self.assertRaises(quota.TelemetryQuotaError):quota.BoundedEventWriter(private,selected,storage.profile(120),resume=True)
            observations[label]=writer.resource.snapshot()
        private=self.root/'reopen';private.mkdir();selected=quota.profile(120,event_slots=20,log_bytes=20*16384,streams=2)
        one=quota.BoundedEventWriter(private,selected,storage.profile(120));one.admit(5)
        two=quota.BoundedEventWriter(private,selected,storage.profile(120),resume=True)
        self.assertEqual(two.resource.snapshot()['admitted_event_slots'],11)
        self.assertEqual(two.resource.snapshot()['streams'],2)
        observations['reopen']=two.resource.snapshot();FACTS['quotas']=observations

    def test_protected_fold_rejected_before_effect_when_settlement_admission_exhausted(self):
        broker=self.broker(slots=8)
        with self.assertRaises(TelemetryFailure):self.request(broker,op='evaluate',fold='validation-a',source='LOCAL_SENTINEL',max_decisions=1)
        self.assertEqual(broker.development_folds.used['validation-a'],0)
        self.assertEqual(broker.status()['charged_native_frames'],0)
        self.assertEqual(broker.runtime.total_native_frames,0)
        self.assertEqual(broker.experiments.db.execute('SELECT COUNT(*) FROM broker_receipts').fetchone()[0],0)
        self.assertEqual(list((broker.mailbox/'responses').iterdir()),[])
        FACTS['quota_before_effect']={'fold_claims':0,'synthetic_units':0,'receipts':0,'replies':0,'poisoned':True,'admitted_event_slots':broker.telemetry.resource.snapshot()['admitted_event_slots']}

    def test_pre_admitted_settlement_and_replay_do_not_repeat_consumed_fold(self):
        broker=self.broker();rid='b'*32
        self.request(broker,rid,op='evaluate',fold='validation-a',source='LOCAL_SENTINEL',max_decisions=1)
        reply=json.loads((broker.mailbox/'responses'/(rid+'.json')).read_text());self.assertTrue(reply['ok'])
        self.assertEqual(broker.status()['charged_native_frames'],4)
        before=broker.telemetry.resource.snapshot();broker.close();broker=self.broker(resume=True)
        (broker.mailbox/'responses'/(rid+'.json')).unlink();broker.poll_once()
        self.assertEqual(json.loads((broker.mailbox/'responses'/(rid+'.json')).read_text()),reply)
        self.assertEqual(broker.status()['charged_native_frames'],4)
        self.assertEqual(broker.development_folds.used['validation-a'],1)
        self.assertEqual(broker.runtime.total_native_frames,4)
        events=[json.loads(line) for line in broker.telemetry.path.read_text().splitlines()]
        result=reconstruct(events);self.assertEqual(result['counts']['broker_dispatch:budget_settled'],1)
        self.assertEqual(result['counts']['broker_dispatch:effect_replayed'],1)
        self.assertNotIn('LOCAL_SENTINEL',broker.telemetry.path.read_text())
        FACTS['replay']={'charged_toy_units':4,'fold_consumed':1,'settlements':1,'replays':1,'before_reopen_admission':before,'provider_requests':result['provider_requests_total']}

    def test_post_effect_sink_failure_poison_preserves_charge(self):
        broker=self.broker();rid='c'*32;original=OSError('synthetic post-effect sink failure');emit=broker.telemetry.emit
        def once(kind,**kwargs):
            if kind=='budget_settled':raise original
            return emit(kind,**kwargs)
        with patch.object(broker.telemetry,'emit',side_effect=once):
            with self.assertRaises(TelemetryFailure) as error:self.request(broker,rid,op='evaluate',fold='validation-a',source='LOCAL_SENTINEL',max_decisions=1)
        self.assertIs(error.exception.__cause__,original)
        budget=broker.status();self.assertEqual(budget['charged_native_frames'],4)
        self.assertEqual(budget['execution_observed_native_frames'],4)
        self.assertFalse((broker.mailbox/'responses'/(rid+'.json')).exists())
        with self.assertRaises(TelemetryFailure):broker.poll_once()
        broker.close();broker=self.broker(resume=True);broker.poll_once()
        reply=json.loads((broker.mailbox/'responses'/(rid+'.json')).read_text())
        self.assertFalse(reply['ok']);self.assertIn('effect_evidence',reply)
        self.assertEqual(broker.status()['charged_native_frames'],4)
        self.assertEqual(broker.development_folds.used['validation-a'],1)
        FACTS['sink_fault']={'original_error_preserved':True,'known_charge':4,'known_observed':4,'success_reply':False,'reopen_interrupted':True,'rerun':False}

    def test_native_capture_real_local_process_exact_boundary_and_overflow(self):
        observations=[]
        for amount,ceiling in ((32,32),(33,32)):
            private=self.root/('capture-'+str(amount));private.mkdir()
            capture=telemetry_capture.NativeCapture(private,{'native_stdout_bytes':ceiling,'native_stderr_bytes':16})
            child=subprocess.Popen([sys.executable,'-I','-S','-B','-c',f'import os;os.write(1,b"x"*{amount});os.write(2,b"e"*4)'],stdin=subprocess.DEVNULL,env={'PATH':'/usr/bin:/bin'},**capture.popen_options())
            capture.attach(child);self.assertEqual(child.wait(timeout=5),0)
            if amount>ceiling:
                with self.assertRaises(quota.TelemetryQuotaError):capture.close()
            else:capture.close()
            state=capture.snapshot();self.assertEqual(state['stdout_bytes'],ceiling);self.assertEqual(state['stderr_bytes'],4)
            self.assertTrue(state['drain_threads_stopped']);observations.append(state)
        FACTS['capture']=observations

    def test_native_drain_fault_inside_single_chunk_stops_before_next_action(self):
        broker=self.broker();step=broker.runtime.step
        capture=telemetry_capture.NativeCapture(self.private,{'native_stdout_bytes':32,'native_stderr_bytes':16})
        child=subprocess.Popen([sys.executable,'-I','-S','-B','-c','import os;os.read(0,1);os.write(1,b"x"*33)'],stdin=subprocess.PIPE,env={'PATH':'/usr/bin:/bin'},**capture.popen_options())
        capture.attach(child);broker._external_telemetry_check=capture.check
        def first_action(action):
            row=step(action)
            child.stdin.write(b'g');child.stdin.flush();child.stdin.close()
            self.assertEqual(child.wait(timeout=5),0)
            with self.assertRaises(quota.TelemetryQuotaError):capture.close()
            return row
        try:
            with patch.object(broker.runtime,'step',side_effect=first_action):
                with self.assertRaises(TelemetryFailure) as error:self.request(broker,op='evaluate',fold='validation-a',source='LOCAL_SENTINEL',max_decisions=3)
            self.assertIs(error.exception.__cause__,capture.error)
            budget=broker.status()
            self.assertEqual(broker.runtime.total_native_frames,4)
            self.assertEqual(budget['charged_native_frames'],12)
            self.assertEqual(budget['execution_observed_native_frames'],4)
            self.assertEqual(broker.development_folds.used['validation-a'],1)
            self.assertFalse((broker.mailbox/'responses'/('a'*32+'.json')).exists())
            for gate in (lambda:broker.reserve(1,'a'*32),lambda:broker.evaluations._check({'stop':threading.Event()}),broker.evaluations._schedule):
                with self.assertRaises(TelemetryFailure):gate()
            self.assertEqual(broker.status()['charged_native_frames'],12)
            FACTS['drain_inside_chunk']={'toy_actions_executed':1,'next_action_blocked':True,'new_chunk_reservation_blocked':True,'async_check_blocked':True,'charged_toy_units':12,'observed_toy_units':4,'fold_consumed':1,'success_reply':False,'original_drain_error_preserved':True,'actual_local_bytecapture':capture.snapshot()}
        finally:
            if child.poll() is None:child.kill();child.wait(timeout=5)
            try:capture.close()
            except quota.TelemetryQuotaError:pass

    def test_instrumented_revision_has_no_unbounded_parallel_legacy_event_log(self):
        broker=self.broker()
        broker.event({'type':'synthetic-local-diagnostic','private':'LOCAL_SENTINEL'})
        self.assertFalse(broker.events.exists())
        self.request(broker,op='unknown-operation')
        self.assertFalse(broker.events.exists())
        self.assertIn('mailbox_request_failed',broker.telemetry.path.read_text())
        self.assertNotIn('LOCAL_SENTINEL',broker.telemetry.path.read_text())
        private=self.root/'legacy-private';private.mkdir()
        legacy=self.module.Broker(self.root/'legacy-capsule',private,time.time()+60,120,game='synthetic-fixture',
            durable=True,runtime_identity={'source_commit':'synthetic-local'},storage_contract=storage.profile(120))
        self.brokers.append(legacy);legacy.event({'type':'synthetic-local-diagnostic'})
        self.assertTrue(legacy.events.exists());self.assertIsNone(legacy.telemetry)
        prepare=prepare_module();config=prepare.export('seaquest',self.root/'public-scope','local-resource-scope',instrumented=True)
        text=(Path(config['capsule_dir'])/'TOOLS.md').read_text()
        self.assertIn('CLI session state, final-answer files, capsule and policy artifacts are separate resources',text)
        self.assertIn('per-candidate and per-episode diagnostic metadata are outside',text)
        FACTS['legacy_parallel_log']={'selected_legacy_raw_log':False,'selected_bounded_failed_request':True,'unselected_legacy_log_preserved':True}

    def test_primary_save_and_unlock_errors_survive_cleanup_failure(self):
        selected=quota.profile(120);resource=quota.FileBudget(self.private,selected,storage.profile(120))
        original=OSError('synthetic fsync failure');unlink=Path.unlink
        def cleanup(path,*args,**kwargs):
            if path.name=='budget.tmp':raise PermissionError('synthetic cleanup failure')
            return unlink(path,*args,**kwargs)
        with patch.object(quota.os,'fsync',side_effect=original),patch.object(Path,'unlink',cleanup):
            with self.assertRaises(OSError) as error:resource.admit(1)
        self.assertIs(error.exception,original);self.assertTrue(any('PermissionError' in n for n in error.exception.__notes__))
        (resource.directory/'budget.tmp').unlink()
        original=OSError('synthetic owner failure');flock=quota.fcntl.flock;closed=[];close=quota.os.close
        def unlock(fd,op):
            if op==quota.fcntl.LOCK_UN:raise PermissionError('synthetic unlock failure')
            return flock(fd,op)
        def record_close(fd):closed.append(fd);return close(fd)
        with patch.object(quota.fcntl,'flock',side_effect=unlock),patch.object(quota.os,'close',side_effect=record_close):
            with self.assertRaises(OSError) as error:
                with resource.locked():raise original
        self.assertIs(error.exception,original);self.assertEqual(len(closed),1)
        FACTS['cleanup']={'primary_save_preserved':True,'primary_owner_preserved':True,'descriptor_closed_after_unlock_failure':True}

    def test_alias_and_unresolved_control_state_reject_before_auth(self):
        prepare=prepare_module();config=prepare.configuration('seaquest',instrumented=True)
        directory=self.private/'telemetry-v2';directory.mkdir();(directory/'budget.tmp').write_text('unresolved')
        with patch.object(prepare.learner_context,'inspect') as auth:
            with self.assertRaises(quota.TelemetryQuotaError):prepare.learner_context.prepare(config,self.private,copy_auth=False)
            auth.assert_not_called()
        (directory/'budget.tmp').unlink();(directory/'events.jsonl').symlink_to(self.root/'elsewhere')
        with self.assertRaises(quota.TelemetryQuotaError):quota.preflight(config,self.private)
        FACTS['layout']={'unresolved_temp_rejected_pre_auth':True,'dangling_log_alias_rejected':True}
