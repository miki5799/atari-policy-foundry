import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from jaxatari_harness import hf_archive, storage
from jaxatari_harness.sqlite_archive import compress_database, open_sqlite


class RemoteArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.db = self.root / '.runs/game/closed/private/public-history.sqlite'
        self.db.parent.mkdir(parents=True)
        c = sqlite3.connect(self.db)
        c.execute('create table history (n integer)')
        c.execute('insert into history values (42)')
        c.commit(); c.close()
        self.raw = self.db.read_bytes()
        compress_database(self.db, writers_closed=True)
        self.archive = Path(str(self.db) + '.gz')
        self.compressed = self.archive.read_bytes()
        self.manifest = json.loads(Path(str(self.archive)+'.manifest.json').read_text())
        p = patch.object(storage, 'install_root', return_value=self.root)
        p.start(); self.addCleanup(p.stop)
        p = patch.object(hf_archive, 'config', return_value={'enabled':True, 'repo_id':'owner/histories'})
        p.start(); self.addCleanup(p.stop)

    def cli(self, args, **kwargs):
        if args[:2] == ['repos','list']:
            return [{'id':'owner/histories', 'type':'dataset', 'visibility':'private', 'storage':'1 GB'}]
        if args[0] == 'upload':
            self.uploaded = Path(args[2]) / 'public-history.sqlite.gz'
            self.assertEqual(self.uploaded.read_bytes(), self.compressed)
            self.assertEqual(len(list(Path(args[2]).iterdir())), 2)
            return {'url':'https://huggingface.co/datasets/owner/histories/commit/' + 'a'*40}
        if args[0] == 'download':
            dest = Path(args[args.index('--local-dir')+1]) / args[2]
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(self.compressed)
            return str(dest)

    def upload(self):
        return hf_archive.upload_verified(self.archive, self.manifest, game='game',
            run_id='closed', source_commit='b'*40, repository=self.root)

    def test_full_upload_remote_query_and_cleanup(self):
        with patch.object(hf_archive,'cli',side_effect=self.cli):
            result = self.upload()
            self.assertFalse(self.archive.exists())
            self.assertEqual(result['remote']['revision'],'a'*40)
            with open_sqlite(self.db, repository=self.root) as c:
                self.assertEqual(c.execute('select n from history').fetchall(),[(42,)])
                with self.assertRaises(sqlite3.OperationalError):
                    c.execute('delete from history')
        cache = self.root / '.local/jaxatari/sqlite-read-cache'
        self.assertFalse(list(cache.glob('reader-*')))

    def test_verification_failure_preserves_local(self):
        original = self.compressed
        self.compressed = b'corrupt'
        def fake(args, **kwargs):
            if args[0] == 'upload':
                return {'url':'https://hf/commit/'+'a'*40}
            return self.cli(args, **kwargs)
        with patch.object(hf_archive,'cli',side_effect=fake):
            with self.assertRaises(ValueError):
                self.upload()
        self.assertEqual(self.archive.read_bytes(),original)
        marker=json.loads(Path(str(self.archive)+'.manifest.json').read_text())
        self.assertNotIn('remote',marker)

    def test_remote_combined_disk_limit_and_traversal(self):
        with patch.object(hf_archive,'cli',side_effect=self.cli):
            self.upload()
            with self.assertRaises(ValueError):
                with open_sqlite(self.db,repository=self.root,max_bytes=len(self.raw)):
                    pass
        marker=json.loads(Path(str(self.archive)+'.manifest.json').read_text())
        marker['remote']['path']='../../escape'
        with self.assertRaises(ValueError):
            hf_archive.download_verified(marker,self.root/'download')

    def test_private_and_capacity_admission(self):
        with patch.object(hf_archive,'cli',return_value=[
            {'id':'owner/histories','type':'dataset','visibility':'public','storage':'0 B'}]):
            with self.assertRaises(ValueError):
                self.upload()
        with patch.object(hf_archive,'cli',side_effect=self.cli):
            with self.assertRaises(ValueError):
                hf_archive.admission({'repo_id':'owner/histories','ceiling_bytes':1}, 1)
        self.assertTrue(self.archive.exists())


if __name__ == '__main__':
    unittest.main()
