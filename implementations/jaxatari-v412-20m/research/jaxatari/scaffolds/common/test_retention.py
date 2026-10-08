"""Retention and mailbox checks; no native simulation or learner launch."""
import gzip
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
from test_support import load_module, HERE
import test_support as diagnostics


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        runtime = types.ModuleType("runtime")
        runtime.LOCAL = runtime.ROOT = self.root
        broker = types.ModuleType("broker")
        broker.Broker = broker.final_episode = broker.write_json = None
        with patch.dict(sys.modules, runtime=runtime, broker=broker):
            self.supervisor=load_module("retention_supervisor", HERE/"supervisor.py")


    def test_compression_failure_preserves_original(self):
        path=self.root/"learner-events.jsonl";path.write_bytes(b"evidence")
        with patch.object(self.supervisor.shutil,"copyfileobj",side_effect=OSError("disk full")):
            with self.assertRaises(OSError): self.supervisor.compress_artifact(path)
        self.assertEqual(path.read_bytes(),b"evidence")
        self.assertFalse(path.with_name(path.name+".gz.tmp").exists())


class MailboxTests(unittest.TestCase):
    setUp=diagnostics.BrokerFixture.setUp

    def test_uncollected_response_prevents_duplicate_execution(self):
        api=self.broker.experiments;sid=api.open()["session"];api.reset(sid,0)
        rid="a"*32
        request=self.broker.mailbox/"requests"/(rid+".json")
        request.write_text(json.dumps(dict(op="experiment",method="steps",session=sid,actions=[1])))
        self.assertTrue(self.broker.poll_once())
        self.assertFalse(self.broker.poll_once())
        self.assertEqual(self.broker.completed_frames,4)

    def test_client_cleans_success_after_reading_and_keeps_failure(self):
        client=load_module("cleanup_client",HERE.parent/"template/environment.py")
        client.CAPSULE=self.broker.capsule
        class FixedUUID:
            hex="b"*32
        def answer(_): self.broker.poll_once()
        with patch.object(client.uuid,"uuid4",return_value=FixedUUID()), patch.object(client.time,"sleep",answer):
            self.assertTrue(client.exchange({"op":"status"})["ok"])
            self.assertFalse(list((self.broker.mailbox/"requests").glob("*.json")))
            self.assertFalse(list((self.broker.mailbox/"responses").glob("*.json")))
            self.assertFalse(client.exchange({"op":"unknown"})["ok"])
            self.assertEqual(len(list((self.broker.mailbox/"requests").glob("*.json"))),1)
            self.assertEqual(len(list((self.broker.mailbox/"responses").glob("*.json"))),1)


if __name__=="__main__":unittest.main()
