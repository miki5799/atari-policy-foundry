"""Pure global run-ID admission fixtures; no starts, reservations or global locks."""
import ast
import contextlib
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest import mock

from jaxatari_harness import storage

COMMON=Path(__file__).resolve().parent
STUDY=COMMON.parent.parent/'studies/feedback-pilot-v1'


def extracted(path,name,namespace):
    node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),namespace)
    return namespace[name]


class GlobalRunIDTests(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory();self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name).resolve()
        self.shared=self.root/'.local/jaxatari';self.shared.mkdir(parents=True)
        (self.root/'.runs').mkdir()
        self.registry=self.shared/'run-registry.json';self.index=self.root/'.runs/index.json'
        self.registry.write_text(json.dumps({'runs':{},'next_seed':100000000}))
        self.index.write_text(json.dumps({'schema':'foundry-run-index-v1','records':[]}))
        self.patch=mock.patch.object(storage,'install_root',return_value=self.root);self.patch.start();self.addCleanup(self.patch.stop)

    def catalog(self,rows):self.index.write_text(json.dumps({'schema':'foundry-run-index-v1','records':rows}))

    def historical(self):
        rows=[dict(record_id='record-original',run_id='existing-run',game='seaquest',available=True,
                   current_path=str(self.root/'.runs/seaquest/existing-run')),
              dict(record_id='record-retained',run_id='existing-run',game='seaquest',available=True,
                   current_path=str(self.root/'.runs/seaquest/existing-run/retained-preparations/old'))]
        self.catalog(rows);return rows

    def test_fresh_id_checks_authentic_historical_ids_without_rewriting_retained(self):
        self.historical();before=self.index.read_bytes()
        with self.assertRaisesRegex(storage.StorageError,'already belongs'):
            storage.require_new_run_id('kingkong','existing-run',self.root)
        self.assertEqual(self.index.read_bytes(),before)
        self.assertEqual(storage.require_new_run_id('kingkong','new-run',self.root),self.root/'.runs/kingkong/new-run')
        self.assertFalse((self.root/'.runs/kingkong').exists())

    def test_registry_identity_and_missing_authorities_fail_closed(self):
        self.registry.write_text(json.dumps({'runs':{'used-id':{'path':'/old','game':'seaquest'}}}))
        with self.assertRaisesRegex(storage.StorageError,'already reserved'):
            storage.require_new_run_id('kingkong','used-id',self.root)
        self.index.unlink()
        with self.assertRaisesRegex(storage.StorageError,'catalog is absent'):
            storage.require_new_run_id('kingkong','other-id',self.root)
        self.catalog([]);self.registry.unlink()
        with self.assertRaisesRegex(storage.StorageError,'registry is absent'):
            storage.require_new_run_id('kingkong','other-id',self.root)

    def test_only_exact_external_search_reservation_may_be_consumed(self):
        identifier='reserved-search';study='1'*64;file=self.root/'controlled-reservation.json'
        file.write_text(json.dumps({'status':'reserved','search_id':identifier,'study_plan_sha256':study}))
        sha=hashlib.sha256(file.read_bytes()).hexdigest();target=storage.run_path('kingkong',identifier,self.root)
        row=dict(game='kingkong',path=str(target),reservation_file=str(file),reservation_sha256=sha,study_plan_sha256=study)
        self.registry.write_text(json.dumps({'runs':{identifier:row}}));before=self.registry.read_bytes()
        args=dict(reservation_file=file,reservation_sha256=sha,study_plan_sha256=study)
        self.assertEqual(storage.require_new_run_id('kingkong',identifier,self.root,**args),target)
        with self.assertRaises(storage.StorageError):storage.require_new_run_id('pong',identifier,self.root,**args)
        with self.assertRaises(storage.StorageError):storage.require_new_run_id('kingkong',identifier,self.root,**{**args,'reservation_sha256':'0'*64})
        self.catalog([dict(record_id='unrelated-record-key',run_id=identifier,game='seaquest',available=False)])
        with self.assertRaisesRegex(storage.StorageError,'already belongs'):
            storage.require_new_run_id('kingkong',identifier,self.root,**args)
        self.assertEqual(self.registry.read_bytes(),before);self.assertFalse(target.exists())

    def test_existing_owner_validation_and_record_id_upsert_preserve_history(self):
        rows=self.historical()
        for row in rows:Path(row['current_path']).mkdir(parents=True,exist_ok=True)
        storage.register_run(rows[0],self.root)
        self.assertEqual({r['record_id'] for r in json.loads(self.index.read_text())['records']},{'record-original','record-retained'})
        with self.assertRaisesRegex(storage.StorageError,'unique admitted'):
            storage.require_run_identity('kingkong','existing-run',self.root)
        target=storage.run_path('kingkong','fresh-admitted',self.root);target.mkdir(parents=True)
        storage.register_run(dict(run_id='fresh-admitted',game='kingkong'),self.root)
        self.assertEqual(storage.require_run_identity('kingkong','fresh-admitted',self.root),target)
        self.registry.write_text(json.dumps({'runs':{'fresh-admitted':{'game':'pong','path':'/other'}}}))
        with self.assertRaisesRegex(storage.StorageError,'reservation owner'):
            storage.require_run_identity('kingkong','fresh-admitted',self.root)

    @unittest.skipUnless((COMMON.parent/'prepare.py').is_file(),'Coordinator has no production allocator')
    def test_prepare_allocator_rejects_catalog_collision_before_reservation(self):
        self.historical();before=self.registry.read_bytes();prepare=COMMON.parent/'prepare.py'
        import re
        def git(args,**kwargs):
            if args[-2:]==['status','--porcelain']:return ''
            if args[-1]=='HEAD':return 'offline-source-pin'
            if args[-1]=='--git-common-dir':return str(self.root/'.git')
            raise AssertionError('Unexpected external command')
        namespace={'run_storage':storage,'BASE':COMMON.parent,'Path':Path,'re':re,
                   'subprocess':SimpleNamespace(check_output=git)}
        start=extracted(prepare,'start',namespace)
        with mock.patch.object(storage,'require_starts_allowed'):
            with self.assertRaisesRegex(storage.StorageError,'already belongs'):
                if 'def start(args,' in prepare.read_text():
                    start(SimpleNamespace(command='start',game='pong',run_id='existing-run'),self.shared)
                else:
                    namespace['GAMES']=('kingkong',)
                    start('kingkong',None,'existing-run')
        self.assertEqual(self.registry.read_bytes(),before)
        self.assertFalse((self.root/'.runs/kingkong').exists())
        self.assertFalse((self.root/'.runs/pong').exists())

    @unittest.skipUnless((STUDY/'search_driver.py').is_file(),'Search is not in Standard')
    def test_external_receipt_execute_collision_is_rechecked_before_mkdir(self):
        self.historical();target=storage.run_path('kingkong','existing-run',self.root)
        plan=dict(search_id='existing-run',run_root=str(target),reservation_file='/not-read/receipt.json',
                  reservation_sha256='0'*64,study_plan_sha256='1'*64)
        namespace={'run_storage':storage,'HERE':STUDY,'Path':Path,'_guard':lambda *a:None,
                   'prepare':lambda p:p,'_require':lambda ok,message:self.assertTrue(ok,message),'TIMES':{'prefinal_seconds':1},'time':SimpleNamespace(monotonic=lambda:0)}
        execute=extracted(STUDY/'search_driver.py','execute',namespace)
        with mock.patch.object(storage,'require_starts_allowed'),mock.patch.object(storage,'starts_lock',lambda *a:contextlib.nullcontext()):
            with self.assertRaisesRegex(storage.StorageError,'already belongs'):
                execute(plan,approved_plan_sha256='a',authorized_study_plan_sha256='b',approval_reference='offline')
        self.assertFalse(target.exists())

    @unittest.skipUnless((COMMON/'supervisor.py').is_file(),'Coordinator has no production supervisor')
    def test_direct_supervisor_cannot_bypass_parent_identity_before_private_creation(self):
        self.historical();target=storage.run_path('kingkong','existing-run',self.root);target.mkdir(parents=True)
        config=target/'config.json';config.write_text(json.dumps(dict(game='kingkong',run_id='existing-run',
            capsule_dir=str(target/'capsule'),private_dir=str(target/'private'),status='reserved-ready')))
        parser=SimpleNamespace(add_argument=lambda *a,**k:None,parse_args=lambda:SimpleNamespace(config=config))
        namespace={'argparse':SimpleNamespace(ArgumentParser=lambda:parser),'run_storage':storage,'ROOT':self.root,'Path':Path}
        main=extracted(COMMON/'supervisor.py','main',namespace)
        with mock.patch.object(storage,'require_starts_allowed'):
            with self.assertRaisesRegex(storage.StorageError,'unique admitted'):main()
        self.assertFalse((target/'private').exists())


if __name__=='__main__':unittest.main()
