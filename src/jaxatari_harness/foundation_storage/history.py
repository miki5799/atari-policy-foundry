"""Public experiment history in SQLite, without native experiment logic.

Rows are committed in batches and when the broker closes. History is never
evicted, and lost state is never reconstructed.
"""
import json
from pathlib import Path
import secrets
import sqlite3
import zlib


class HistoryError(ValueError):
    """Fixed public storage errors; adapters may supply their protocol type."""


class PublicHistory:
    MAX_HISTORY_BYTES = 512 * 1024**2
    MAX_ROW_BYTES = 1024**2
    PAGE_SIZE = 128

    def __init__(self, private, *, storage_contract=None, connection=None,
                 error_type=HistoryError):
        self.private = Path(private)
        self.storage_contract = storage_contract
        self.error_type = error_type
        if storage_contract:
            self.MAX_HISTORY_BYTES = storage_contract['history_bytes']
        self.private.mkdir(parents=True, exist_ok=True)
        self.db = connection if connection is not None else sqlite3.connect(self.private / 'public-history.sqlite')
        self.db.execute('CREATE TABLE IF NOT EXISTS history (branch TEXT, depth INTEGER, body BLOB, PRIMARY KEY(branch, depth)) WITHOUT ROWID')
        self.db.execute('CREATE TABLE IF NOT EXISTS branches (id TEXT PRIMARY KEY, parent TEXT, fork INTEGER, depth INTEGER)')
        self.db.execute('CREATE TABLE IF NOT EXISTS evaluations (id TEXT PRIMARY KEY, body TEXT)')
        self.db.commit()
        self.branches = {}
        self.pending_rows = 0
        self.history_bytes = self.history_rows = self.largest_compressed_row_bytes = 0
        self.public_history_native_frames = 0

    def reload(self):
        """Branches and quota counters of the rows already stored (a resumed run)."""
        for token, parent, fork, depth in self.db.execute('SELECT id,parent,fork,depth FROM branches'):
            self.branches[token] = dict(parent=parent, fork=fork, depth=depth)
        self.history_bytes = 256 * len(self.branches)
        for (body,) in self.db.execute('SELECT body FROM history'):
            self.history_bytes += len(body)
            self.history_rows += 1
            self.public_history_native_frames += json.loads(zlib.decompress(body)).get('native_frames', 0)
            self.largest_compressed_row_bytes = max(self.largest_compressed_row_bytes, len(body))

    def _integer(self, value, name, low=0, high=2**31-1):
        if type(value) is not int or not low <= value <= high:
            raise self.error_type('invalid ' + name)
        return value

    def require_reset_capacity(self):
        limits = self.storage_contract
        if limits and (self.history_rows >= limits['history_rows'] or len(self.branches) >= limits['history_branches']):
            raise self.error_type('declared record row or branch quota reached')
        if self.history_bytes + self.MAX_ROW_BYTES > self.MAX_HISTORY_BYTES:
            raise self.error_type('public history storage quota exhausted')

    def require_step_capacity(self, actions):
        if self.history_bytes + self.MAX_ROW_BYTES > self.MAX_HISTORY_BYTES:
            raise self.error_type('history quota nearly full; use a smaller chunk')
        limits = self.storage_contract
        if limits and self.history_rows + len(actions) > limits['history_rows']:
            raise self.error_type('declared record row quota reached; use a smaller chunk')

    def _branch(self, parent=None, depth=-1):
        limits = self.storage_contract
        if limits and len(self.branches) >= limits['history_branches']:
            raise self.error_type('declared record branch quota reached')
        while parent is not None and depth <= self.branches[parent]['fork']:
            parent = self.branches[parent]['parent']
        if self.history_bytes + 256 > self.MAX_HISTORY_BYTES:
            raise self.error_type('public history storage quota exhausted')
        token = secrets.token_hex(16)
        self.branches[token] = dict(parent=parent, fork=depth, depth=depth)
        self.db.execute('INSERT INTO branches VALUES(?,?,?,?)', (token, parent, depth, depth))
        self.history_bytes += 256
        return token

    def _append(self, branch, depth, row):
        limits = self.storage_contract
        if limits and self.history_rows >= limits['history_rows']:
            raise self.error_type('declared record row quota reached')
        raw = json.dumps(row, allow_nan=False, separators=(',', ':')).encode()
        if len(raw) > self.MAX_ROW_BYTES:
            raise self.error_type('public history row exceeds storage limit')
        body = zlib.compress(raw)
        if self.history_bytes + len(body) > self.MAX_HISTORY_BYTES:
            raise self.error_type('public history storage quota exhausted')
        self.db.execute('INSERT INTO history VALUES(?,?,?)', (branch, depth, body))
        self.history_bytes += len(body)
        self.history_rows += 1
        self.public_history_native_frames += row.get('native_frames', 0)
        self.largest_compressed_row_bytes = max(self.largest_compressed_row_bytes, len(body))
        self.branches[branch]['depth'] = depth
        self.db.execute('UPDATE branches SET depth=? WHERE id=?', (depth, branch))
        self.pending_rows += 1
        if self.pending_rows >= 256:  # batch commits instead of one fsync per step
            self.db.commit()
            self.pending_rows = 0

    def history(self, view, start=0, count=128, fields=None):
        try:
            branch, depth = view.split(':')
            depth = int(depth)
            if not 0 <= depth <= self.branches[branch]['depth']:
                raise ValueError()
        except (AttributeError, ValueError, KeyError):
            raise self.error_type('unknown public history') from None
        self._integer(start, 'history start')
        self._integer(count, 'history page', 1, self.PAGE_SIZE)
        if fields is not None and (not isinstance(fields, list) or any(not isinstance(f, str) for f in fields)):
            raise self.error_type('history fields must be names')
        end = min(depth + 1, start + count)
        rows = []
        upper = end
        while branch is not None and upper > start:
            segment = self.branches[branch]
            lower = max(start, segment['fork'] + 1)
            for index, body in self.db.execute(
                    'SELECT depth,body FROM history WHERE branch=? AND depth>=? AND depth<? ORDER BY depth',
                    (branch, lower, upper)):
                row = json.loads(zlib.decompress(body))
                if fields is not None:
                    row = {k: v for k, v in row.items() if k in fields}
                rows.append({'index': index, **row})
            upper = min(upper, segment['fork'] + 1)
            branch = segment['parent']
        rows.sort(key=lambda row: row['index'])
        return dict(rows=rows, next_start=end if end <= depth else None, total=depth+1)

    def close(self, *, commit=True):
        """Commit remaining rows, or roll back after a failed broker start."""
        if self.db is not None:
            try:
                if commit:
                    self.db.commit()
                else:
                    self.db.rollback()
            finally:
                self.db.close()
                self.db = None
