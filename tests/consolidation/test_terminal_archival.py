import gzip
from pathlib import Path
import tempfile
import unittest
from jaxatari_harness.archival import compress_terminal

class TerminalArchivalTests(unittest.TestCase):
    def test_closed_roundtrip_and_control_preservation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            payload = b'{"events": [1,2,3]}\n' * 1000
            (root/'events.jsonl').write_bytes(payload)
            (root/'policy-sources').mkdir()
            (root/'policy-sources/settings.json').write_bytes(b'{}')
            (root/'status.json').write_text('{"status":"completed"}')
            with self.assertRaises(ValueError):
                compress_terminal(root, writers_closed=False)
            records = compress_terminal(root, writers_closed=True)
            self.assertEqual(len(records), 1)
            self.assertFalse((root/'events.jsonl').exists())
            self.assertEqual(gzip.decompress((root/'events.jsonl.gz').read_bytes()), payload)
            self.assertTrue((root/'status.json').exists())
            self.assertEqual((root/'policy-sources/settings.json').read_bytes(), b'{}')
            self.assertEqual(compress_terminal(root, writers_closed=True), [])

    def test_conflicting_archive_preserves_original(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'events.json').write_bytes(b'original')
            (root/'events.json.gz').write_bytes(gzip.compress(b'other'))
            with self.assertRaises(ValueError):
                compress_terminal(root, writers_closed=True)
            self.assertEqual((root/'events.json').read_bytes(), b'original')
            self.assertEqual(gzip.decompress((root/'events.json.gz').read_bytes()), b'other')
