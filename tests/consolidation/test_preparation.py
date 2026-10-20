"""Reservation invariants against an isolated fixture, never the real registry."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
from jaxatari_harness import preparation, storage
from jaxatari_harness.recipes import resolve, ResolvedRecipe, canonical


class Preparation(unittest.TestCase):
    def test_existing_authority_required_and_failed_ids_never_reallocated(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary).resolve();local=root/'.local/jaxatari';local.mkdir(parents=True)
            (root/'.runs').mkdir()
            (root/'.runs/index.json').write_text(json.dumps({'schema':'foundry-run-index-v1','records':[]}))
            (local/'run-storage-routing.json').write_text(json.dumps({'enabled':True,'closed':False,'cutover':True,'supported_sources':{'core':{'commit':'a'*40}}}))
            binary=root/'fixture-binary';binary.write_bytes(b'fixture-only')
            python=root/'venv/bin/python';python.parent.mkdir(parents=True)
            python.symlink_to(binary)
            recipe=resolve('a2-frostbite-source-v1',model='fixture',reasoning_effort='fixture')
            registry=local/'run-registry.json'
            with patch.object(preparation,'qualified_source',return_value=(root,'a'*40)),patch.object(storage,'install_root',return_value=root):
                with self.assertRaises(storage.StorageError):
                    preparation.reserve(recipe,'fixture-run',executable=binary,python=python)
                self.assertFalse(registry.exists())
                registry.write_text(json.dumps({'next_seed':100000000,'runs':{}}))
                directory=preparation.reserve(recipe,'fixture-run',executable=binary,python=python)
                actual,record=preparation.load_reserved(directory)
                self.assertEqual(actual,recipe)
                self.assertEqual(record['backend'],'codex')
                self.assertEqual(record['learner_executable'],str(binary))
                self.assertEqual(record['python'],str(python))
                self.assertEqual(record['python_target'],str(binary))
                identical=root/'other-python';identical.write_bytes(binary.read_bytes())
                python.unlink();python.symlink_to(identical)
                with self.assertRaisesRegex(ValueError,'Python target changed'):
                    preparation.load_reserved(directory)
                python.unlink();python.symlink_to(binary)
                self.assertEqual(record['evaluation_seeds'],list(range(100000000,100000020)))
                before=registry.read_bytes()
                with self.assertRaises(storage.StorageError):
                    preparation.reserve(recipe,'fixture-run',executable=binary,python=python)
                self.assertEqual(registry.read_bytes(),before)
                opencode=resolve('opencode-shell-frostbite-source-v1',model='fixture',reasoning_effort='fixture')
                auth=root/'fixture-auth.json';auth.write_text('{}')
                ocdir=preparation.reserve(opencode,'fixture-opencode',executable=binary,python=python,auth_file=auth)
                _,ocrecord=preparation.load_reserved(ocdir)
                self.assertEqual(ocrecord['backend'],'opencode')
                self.assertEqual(ocrecord['auth_file'],str(auth))
                self.assertNotIn('auth_sha256',ocrecord)
                from jaxatari_harness.backends.pi import runtime as pi_runtime
                from jaxatari_harness.backends.factory import build_backend
                profile=json.loads((Path(__file__).resolve().parents[2]/'configs/scaffolds/pi-v1-frostbite-source-v1.json').read_text())
                pi_recipe=ResolvedRecipe(canonical({'schema_version':1,'model':'fixture','reasoning_effort':'fixture','profile':profile}))
                sdk=root/'sdk';sdk.mkdir()
                identity={'fixture':'pinned-runtime-model'}
                before_pi=registry.read_bytes()
                with patch.object(pi_runtime,'verify',side_effect=ValueError('fixture wrong runtime pin')), patch.object(pi_runtime,'inspect_selection') as inspect:
                    with self.assertRaisesRegex(ValueError,'wrong runtime pin'):
                        preparation.reserve(pi_recipe,'fixture-pi',executable=binary,python=python,pi_sandbox_executable=binary,pi_sdk_root=sdk)
                    inspect.assert_not_called()
                self.assertEqual(registry.read_bytes(),before_pi)
                with patch.object(pi_runtime,'verify'), patch.object(pi_runtime,'inspect_selection',side_effect=ValueError('fixture incompatible runtime')):
                    with self.assertRaisesRegex(ValueError,'incompatible runtime'):
                        preparation.reserve(pi_recipe,'fixture-pi',executable=binary,python=python,pi_sandbox_executable=binary,pi_sdk_root=sdk)
                self.assertEqual(registry.read_bytes(),before_pi)
                with patch.object(pi_runtime,'verify'), patch.object(pi_runtime,'inspect_selection',return_value=identity):
                    pidir=preparation.reserve(pi_recipe,'fixture-pi',executable=binary,python=python,pi_sandbox_executable=binary,pi_sdk_root=sdk,pi_auth_source=auth)
                _,pirecord=preparation.load_reserved(pidir)
                self.assertEqual(pirecord['pi_pre_reservation_identity'],identity)
                self.assertNotIn('pi_pre_reservation_identity',pi_recipe.as_dict()['profile']['backend_options'])
                adapter=build_backend(pi_recipe,pirecord,[root])
                self.assertEqual(adapter.pre_reservation_identity,identity)
                self.assertEqual(adapter.pi_auth_source,auth)
                changed=recipe.as_dict();changed['model']='changed'
                (directory/'recipe.json').write_text(json.dumps(changed))
                with self.assertRaisesRegex(ValueError,'recipe changed'):preparation.load_reserved(directory)
