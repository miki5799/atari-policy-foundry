"""Post-run maintenance: compress a finished run's files and upload its archives.

Compression covers JSON/JSONL files and the closed SQLite histories; upload
sends only the resulting gzip files, in one commit per run. One maintenance call
runs at a time per run, so a background call and a manual sweep do not race.

A run ends without this. It only records where maintenance stands, in the
`maintenance` field of terminal-report.json, which is also published to the
run catalog. A maintenance failure is logged there and never changes a run's
scientific result or status.

Stages: pending -> compressed -> done; `upload` records whether archives were
uploaded or upload is disabled. A run whose lifecycle failed, whose
owned writers did not close, or that produced no successful result is
`not_eligible`: its raw files stay as they are for inspection.
"""
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path

from . import archival, sqlite_archive, storage

TERMINAL = ('done', 'not_eligible')


def _now():
    return datetime.now(timezone.utc).isoformat()


def initial(*, lifecycle_succeeded, closed, result):
    """The maintenance field a run writes when it ends."""
    status = (result or {}).get('status', (result or {}).get('gameplay_status'))
    if not lifecycle_succeeded:
        reason = 'lifecycle failed; raw files kept'
    elif not closed:
        reason = 'owned writers did not close; raw files kept'
    elif status not in ('completed', 'completed_with_limitations'):
        reason = 'run produced no successful result; raw files kept'
    else:
        return {'stage': 'pending', 'errors': [], 'updated_at': _now()}
    return {'stage': 'not_eligible', 'reason': reason, 'errors': [], 'updated_at': _now()}


def maintain(directory, *, repository=None, publish=None, upload=True):
    """Advance one finished run as far as possible; return its maintenance field."""
    directory = Path(directory).resolve()
    lock = os.open(directory, os.O_RDONLY)  # a lock on the run directory itself
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _maintain(directory, repository=repository, publish=publish, upload=upload)
    finally:
        os.close(lock)


def _maintain(directory, *, repository, publish, upload):
    path = directory / 'terminal-report.json'
    report = json.loads(path.read_text())
    state = report['maintenance']
    if state['stage'] in TERMINAL:
        return state
    try:
        if state['stage'] == 'pending':
            report['compression'] = {'status': 'completed',
                                     'files': archival.compress_terminal(directory, writers_closed=True)
                                              + sqlite_archive.compress_sqlite(directory, writers_closed=True)}
            state['stage'] = 'compressed'
        if state['stage'] == 'compressed' and upload:
            reservation = json.loads((directory / 'reservation.json').read_text())
            report['upload'] = archival.upload_terminal(directory, reservation, repository=repository)
            state['stage'] = 'done'
    except Exception as error:
        state['errors'].append({'stage': state['stage'], 'error_type': type(error).__name__,
                                'message': str(error)[:1000], 'at': _now()})
    state['updated_at'] = _now()
    storage.atomic_json(path, report)
    if publish is not None:
        publish(report)
    return state
