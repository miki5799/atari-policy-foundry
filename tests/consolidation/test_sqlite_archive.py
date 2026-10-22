import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness import archival, storage
from jaxatari_harness.sqlite_archive import compress_database, open_sqlite
from jaxatari_harness.sqlite_maintenance import archive_closed


class SQLiteArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.run = self.root / '.runs/game/test'
        (self.run / 'private').mkdir(parents=True)
        self.db = self.run / 'private/public-history.sqlite'
        with sqlite3.connect(self.db) as c:
            c.execute('create table history (id integer, body blob)')
            c.execute('insert into history values (1, ?)', (b'payload' * 1000,))
        c.close()
        self.raw = self.db.read_bytes()
        self.patch = patch.object(storage, 'install_root', return_value=self.root)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_terminal_roundtrip_readonly_and_cache_cleanup(self):
        records = archival.compress_terminal(self.run, writers_closed=True)
        self.assertEqual(records[0]['sha256'], hashlib.sha256(self.raw).hexdigest())
        self.assertFalse(self.db.exists())
        with open_sqlite(self.db, repository=self.root) as c:
            self.assertEqual(c.execute('select count(*) from history').fetchone()[0], 1)
            with self.assertRaises(sqlite3.OperationalError):
                c.execute('delete from history')
            self.assertEqual(len(list((self.root/'.local/jaxatari/sqlite-read-cache').glob('reader-*'))), 1)
        self.assertFalse(list((self.root/'.local/jaxatari/sqlite-read-cache').glob('reader-*')))
        self.assertEqual(gzip.decompress(Path(str(self.db)+'.gz').read_bytes()), self.raw)
        self.assertEqual(archival.compress_terminal(self.run, writers_closed=True), [])

    def test_wal_and_unknown_closure_leave_original(self):
        with self.assertRaises(ValueError):
            compress_database(self.db, writers_closed=False)
        wal = Path(str(self.db)+'-wal')
        wal.write_bytes(b'pending changes')
        with self.assertRaises(ValueError):
            compress_database(self.db, writers_closed=True)
        self.assertEqual(self.db.read_bytes(), self.raw)
        self.assertEqual(wal.read_bytes(), b'pending changes')

    def test_conflicting_archive_preserves_original(self):
        Path(str(self.db)+'.gz').write_bytes(gzip.compress(b'other'))
        with self.assertRaises(ValueError):
            compress_database(self.db, writers_closed=True)
        self.assertEqual(self.db.read_bytes(), self.raw)

    def test_bounded_cache_and_identity_failure_cleanup(self):
        compress_database(self.db, writers_closed=True)
        with self.assertRaises(ValueError):
            with open_sqlite(self.db, repository=self.root, max_bytes=1):
                pass
        p=Path(str(self.db)+'.gz.manifest.json')
        value=json.loads(p.read_text()); value['sha256']='bad'; p.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            with open_sqlite(self.db, repository=self.root):
                pass
        self.assertFalse(list((self.root/'.local/jaxatari/sqlite-read-cache').glob('reader-*')))

    def test_backfill_skips_running_even_with_terminal_status_label(self):
        record=dict(run_id='test',current_path=str(self.run),status={'value':'completed'})
        storage.atomic_json(self.root/'.runs/index.json',{'records':[record]})
        report=archive_closed(self.root,apply=True)
        self.assertEqual(report['runs'][0]['status'],'skipped')
        self.assertEqual(self.db.read_bytes(),self.raw)
        storage.atomic_json(self.run/'terminal-report.json',dict(run_id='test',
            lifecycle={'status':'completed','owned_close_succeeded':True},
            scientific_result={'recorded_status':'completed'}))
        with patch('subprocess.run') as call:
            call.return_value.returncode=1;call.return_value.stdout='';call.return_value.stderr=''
            report=archive_closed(self.root,apply=True)
        self.assertEqual(report['runs'][0]['status'],'archived')
        self.assertFalse(self.db.exists())


if __name__ == '__main__':
    unittest.main()
