"""Post-run maintenance: compress a finished run's files and upload its archives.

Compression covers JSON/JSONL files and the closed SQLite histories. Upload
sends only the resulting gzip files, of all runs given at once in one commit: the
Hub caps commits per repository and hour. A lock on each run directory keeps a
background call and a manual sweep apart.

A run ends without this. It only records where maintenance stands, in the
`maintenance` field of terminal-report.json, which is also published to the
run catalog. A maintenance failure is logged there and never changes a run's
scientific result or status.

Stages: pending -> compressed -> done; `upload` records whether archives were
uploaded or upload is disabled. A run whose lifecycle failed, whose
owned writers did not close, or that produced no successful result is
`not_eligible`: its raw files stay as they are for inspection.
"""
from contextlib import ExitStack, contextmanager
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


@contextmanager
def _locked(directory):
    lock = os.open(directory, os.O_RDONLY)  # a lock on the run directory itself
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield
    finally:
        os.close(lock)


def _error(state, error):
    state['errors'].append({'stage': state['stage'], 'error_type': type(error).__name__,
                            'message': str(error)[:1000], 'at': _now()})


def _save(directory, report, publish):
    report['maintenance']['updated_at'] = _now()
    storage.atomic_json(directory / 'terminal-report.json', report)
    if publish is not None:
        publish(report)


def compress(directory, *, publish=None):
    """Compress one finished run unless already done; return its maintenance field."""
    directory = Path(directory).resolve()
    with _locked(directory):
        report = json.loads((directory / 'terminal-report.json').read_text())
        state = report['maintenance']
        if state['stage'] != 'pending':
            return state
        try:
            report['compression'] = {'status': 'completed',
                                     'files': archival.compress_terminal(directory, writers_closed=True)
                                              + sqlite_archive.compress_sqlite(directory, writers_closed=True)}
            state['stage'] = 'compressed'
        except Exception as error:
            _error(state, error)
        _save(directory, report, publish)
        return state


def upload(directories, *, repository=None, publishers=None):
    """Upload every compressed run among `directories` in one commit and mark it done."""
    from . import hf_archive
    publishers = publishers or {}
    directories = sorted(Path(d).resolve() for d in directories)  # one lock order for all callers
    with ExitStack() as locks:
        rows = []
        for directory in directories:
            locks.enter_context(_locked(directory))
            report = json.loads((directory / 'terminal-report.json').read_text())
            if report['maintenance']['stage'] == 'compressed':
                rows.append((directory, report))
        if not rows:
            return
        try:
            if not hf_archive.config(repository).get('enabled'):
                outcome = {directory: {'status': 'disabled'} for directory, _ in rows}
            else:
                items, owners = [], []
                for directory, _ in rows:
                    reservation = json.loads((directory / 'reservation.json').read_text())
                    for archive, manifest in archival.upload_candidates(directory):
                        items.append((archive, manifest, reservation['game'], reservation['run_id'],
                                      reservation['source_commit']))
                        owners.append(directory)
                outcome = {directory: {'status': 'completed', 'files': []} for directory, _ in rows}
                for owner, row in zip(owners, hf_archive.upload_many(items, repository=repository)):
                    outcome[owner]['files'].append(row)
            for directory, report in rows:
                report['upload'] = outcome[directory]
                report['maintenance']['stage'] = 'done'
        except Exception as error:
            for _, report in rows:
                _error(report['maintenance'], error)
        for directory, report in rows:
            _save(directory, report, publishers.get(directory))


def maintain(directory, *, repository=None, publish=None):
    """Compress and upload one finished run; return its maintenance field."""
    directory = Path(directory).resolve()
    compress(directory, publish=publish)
    upload([directory], repository=repository, publishers={directory: publish})
    return json.loads((directory / 'terminal-report.json').read_text())['maintenance']
