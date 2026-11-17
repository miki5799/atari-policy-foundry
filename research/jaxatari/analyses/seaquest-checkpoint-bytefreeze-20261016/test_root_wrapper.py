"""Only metadata/mocks: never load or run the actual native probe/runtime."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('root_wrapper_under_test',HERE/'root_wrapper.py')
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)


def save(path,value):
    raw=json.dumps(value,sort_keys=True).encode();path.write_bytes(raw)
    return {'path':str(path),'sha256':hashlib.sha256(raw).hexdigest()}


class RootWrapperTests(unittest.TestCase):
    def test_gate_surrounds_each_arm_and_whole_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'retained';order=[]
            def arm(binding,name,crash,toy):order.append(name);return {}
            p=types.SimpleNamespace(run_arm=arm)
            def run(binding):
                p.run_arm(binding,'reference',False,False)
                p.run_arm(binding,'crash-resume',True,False)
                return {'status':'completed'}
            p.run_probe=run
            def gate():order.append('gate');return {'status':'passed'}
            result=w.execute(p,{'output_root':str(output)},{'path':'mock-claim'}, {},gate)
            self.assertEqual(order,['gate','reference','gate','crash-resume','gate'])
            self.assertIs(p.run_arm,arm)
            self.assertEqual(result['status'],'completed')
            self.assertEqual([x['phase'] for x in result['gates']],['before-arm','before-arm','after-run'])
            self.assertTrue(output.with_name('retained.attempt.json').exists())
            self.assertTrue(output.with_name('retained.wrapper-report.json').exists())

    def test_gate_refusal_never_starts_arm_and_exclusive_attempt_blocks_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'retained';original=Mock();p=types.SimpleNamespace(run_arm=original)
            p.run_probe=lambda b:p.run_arm(b,'reference',False,False)
            failure=ValueError('full-set changed')
            with self.assertRaises(ValueError) as got:
                w.execute(p,{'output_root':str(output)},{}, {},Mock(side_effect=failure))
            self.assertIs(got.exception,failure);original.assert_not_called()
            attempt=output.with_name('retained.attempt.json');before=attempt.read_bytes()
            # Even if no output directory was ever created, the attempt remains.
            with self.assertRaises(ValueError):
                w.execute(p,{'output_root':str(output)},{}, {},Mock())
            self.assertEqual(attempt.read_bytes(),before);original.assert_not_called()
            # The O_EXCL gate itself protects an otherwise absent output/report.
            output.with_name('retained.wrapper-report.json').unlink()
            with self.assertRaises(FileExistsError):
                w.execute(p,{'output_root':str(output)},{}, {},Mock())
            self.assertEqual(attempt.read_bytes(),before);original.assert_not_called()

    def test_primary_survives_postcheck_and_reporting_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            primary=RuntimeError('original arm failure')
            p=types.SimpleNamespace(run_arm=Mock(side_effect=primary))
            p.run_probe=lambda b:p.run_arm(b,'reference',False,False)
            output=Path(tmp)/'retained';real_write=w.exclusive_json
            def write(path,value):
                if path.name.endswith('wrapper-report.json'):raise OSError('report sink')
                return real_write(path,value)
            with patch.object(w,'exclusive_json',side_effect=write):
                with self.assertRaises(RuntimeError) as got:
                    w.execute(p,{'output_root':str(output)},{}, {},Mock(side_effect=[{},ValueError('postgate')]))
            self.assertIs(got.exception,primary)
            self.assertEqual(primary.__notes__,['Wrapper postcheck failed:ValueError','Wrapper reporting failed:OSError'])
            self.assertTrue(output.with_name('retained.attempt.json').exists())

    def test_claim_intent_and_binding_identities(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);binding={'diagnostic_id':w.IDENTIFIER,'source_commit':w.SOURCE_COMMIT,'output_root':str(root/'out')}
            identity={k:{'path':str(root/k),'sha256':k} for k in ('wrapper','probe','loading_helper','runtime_freeze')}
            common={**binding,'runtime_freeze':identity['runtime_freeze']}
            intent={**common,'schema':'scripted-seaquest-root-intent-v1','final_binding_path':str(root/'binding.json')}
            intent_item=save(root/'intent.json',intent);binding_item=save(root/'binding.json',binding)
            claim={**common,**identity,'schema':'scripted-seaquest-root-claim-v1','execution_authorized':True,
                   'no_retry':True,'root_intent':intent_item,'binding':binding_item}
            claim_item=save(root/'claim.json',claim)
            self.assertEqual(w.validate_claim(claim_item,binding_item,binding,identity),claim)
            # Hash/parse must use the same sealed bytes; an old digest rejects drift.
            save(root/'intent.json',{**intent,'output_root':str(root/'other')})
            with self.assertRaisesRegex(ValueError,'Sealed JSON bytes changed'):
                w.validate_claim(claim_item,binding_item,binding,identity)
            claim['root_intent']=save(root/'intent.json',{**intent,'binding_sha256':'cycle'})
            claim_item=save(root/'claim.json',claim)
            with self.assertRaisesRegex(ValueError,'hash cycle'):
                w.validate_claim(claim_item,binding_item,binding,identity)
            freeze={'source_commit':w.SOURCE_COMMIT,'source_files':{},'python_invocation':'/selected/venv/python',
                    'python_binary_sha256':'binary','installation_root':'/selected/install'}
            b={**binding,**freeze,'runtime_freeze':identity['runtime_freeze']}
            w.validate_binding_identity(b,identity,freeze)
            with self.assertRaisesRegex(ValueError,'python_invocation'):
                w.validate_binding_identity({**b,'python_invocation':'/other/venv/python'},identity,freeze)

    def test_full_gate_checks_current_file_set_and_actual_loader_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();tree=root/'tree';tree.mkdir();(tree/'selected').write_bytes(b'selected')
            binary=root/'binary';binary.write_bytes(b'python');venv=root/'venv';(venv/'bin').mkdir(parents=True)
            invocation=venv/'bin/python';invocation.symlink_to(binary);config=venv/'pyvenv.cfg';config.write_bytes(b'venv')
            external={};aliases={}
            for index in range(7):
                p=root/('lib'+str(index));p.write_bytes(str(index).encode());external[str(p)]=w.sha(p.read_bytes())
                alias=root/('load'+str(index));alias.symlink_to(p)
                aliases[str(alias)]={'resolved':str(p),'sha256':external[str(p)]}
            snapshot={'roots':[str(tree)],'python':str(binary),
                      'files':{str(tree/'selected'):w.sha(b'selected'),str(binary):w.sha(b'python')}}
            snapshot_item=save(root/'loading-scan-input.json',snapshot)
            loading_item=save(root/'loading-manifest.json',{'mock':'qualified-helper'})
            static={'snapshot_sha256':snapshot_item['sha256'],'architecture':'arm64',
                    'status':'resolved-static-load-command-closure','external_files':external,'external_load_paths':aliases}
            static_item=save(root/'static.json',static)
            files={item['path']:item['sha256'] for item in (snapshot_item,loading_item,static_item)}
            files[str(config)]=w.sha(config.read_bytes())
            freeze={'files':[{'path':p,'sha256':h} for p,h in files.items()],
                    'loading_closure':{'manifest_path':loading_item['path'],'manifest_sha256':loading_item['sha256']},
                    'external_library_closure':{'record_path':static_item['path'],'record_sha256':static_item['sha256'],
                        'external_files':external,'external_load_paths':aliases},
                    'source_files':{'mock':'source'},'python_invocation':str(invocation),
                    'python_resolved':str(binary),'python_binary_sha256':w.sha(b'python')}
            freeze_item=save(root/'freeze.json',freeze)
            identity={k:{'sha256':w.sha(b'code'),'source_commit':'mock'} for k in ('wrapper','probe','loading_helper')}
            identity['runtime_freeze']=freeze_item
            helper=types.SimpleNamespace(verify_manifest=Mock(),file_sha=lambda p:w.sha(Path(p).read_bytes()))
            probe=types.SimpleNamespace(source_files=lambda:{'mock':'source'})
            def git(_root,*args):return w.SOURCE_COMMIT.encode() if args[0]=='rev-parse' else b''
            with patch.object(w,'exact_code',return_value=b'code'),patch.object(w,'git',side_effect=git):
                self.assertEqual(w.full_gate(probe,helper,freeze,identity)['resolved_files'],2)
                helper.verify_manifest.assert_called_once_with({'mock':'qualified-helper'})
                (tree/'added').write_bytes(b'new')
                with self.assertRaisesRegex(ValueError,'file set/bytes changed'):
                    w.full_gate(probe,helper,freeze,identity)
                (tree/'added').unlink()
                original=root/'lib0';other=root/'same-bytes';other.write_bytes(original.read_bytes())
                (root/'load0').unlink();(root/'load0').symlink_to(other)
                with self.assertRaisesRegex(ValueError,'loader target/bytes changed'):
                    w.full_gate(probe,helper,freeze,identity)


if __name__=='__main__':unittest.main(verbosity=2)
