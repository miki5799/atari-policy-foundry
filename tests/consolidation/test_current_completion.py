"""Current-policy finish binds accounting and saved bytes; no model/game."""
import tempfile
import threading
from pathlib import Path
from types import SimpleNamespace
import unittest
from jaxatari_harness import completion

class CurrentCompletion(unittest.TestCase):
    def fixture(self,path):
        (path/'policy.py').write_text('class Policy: pass\n')
        status={key:0 for key in completion.COUNTERS}
        status.update(native_frame_budget=100000,public_history_bytes=0,
            development_folds={n:{'folds_consumed':1} for n in ('validation-a','validation-b')},
            durable_receipt_bytes=0,durable_receipts=0)
        broker=SimpleNamespace(capsule=path,budget_lock=threading.RLock(),
            completion_contract=completion.contract(),evaluations=SimpleNamespace(jobs={}),
            durable=None,status=lambda:dict(status),finish_request=None,_closed=False,
            require_telemetry=lambda:None,telemetry=None)
        request={'op':'finish','protocol':completion.PROTOCOL,
                 'policy_sha256':completion.policy_identity(path)['policy_sha256']}
        return broker,status,request

    def test_acceptance_requires_closed_unchanged_current_policy(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);broker,status,request=self.fixture(root)
            held=completion.accept(broker,request,'finish-id')
            self.assertEqual(held['policy_sha256'],request['policy_sha256'])
            with self.assertRaisesRegex(ValueError,'closed broker'):completion.verify_closed(broker,root)
            broker._closed=True
            self.assertEqual(completion.verify_closed(broker,root)['state'],'ready-stopped-and-closed')
            (root/'policy.py').write_text('class Changed: pass')
            with self.assertRaisesRegex(ValueError,'changed before freeze'):completion.verify_closed(broker,root)

    def test_uncertain_effects_cannot_finish(self):
        with tempfile.TemporaryDirectory() as temporary:
            broker,status,request=self.fixture(Path(temporary))
            status['uncertain_reserved_native_frames']=4
            with self.assertRaisesRegex(ValueError,'pending or uncertain'):completion.accept(broker,request,'finish-id')
            self.assertIsNone(broker.finish_request)
