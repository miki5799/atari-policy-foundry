"""Local capacity and writer ownership, independent of research conditions."""
from contextlib import contextmanager
from contextvars import ContextVar
import fcntl
import json
from pathlib import Path
import time

from . import storage

_ACTIVE_CAPACITY = ContextVar("run_capacity", default=None)


@contextmanager
def run_lease(directory):
    """A second execute must fail before it can write status or failure data."""
    with (Path(directory) / '.execution.lock').open('a+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError('Run already has an execution owner') from error
        yield


SLOTS = {'run': ('run-slot', 'max_parallel_runs'),
         'evaluation': ('evaluation-slot', 'max_parallel_evaluations')}


def slot_files(kind='run', repository=None):
    """Lock files of the local slots for learning runs or for local evaluations; each kind has its own."""
    root = storage.install_root(repository) / '.local/jaxatari'
    prefix, key = SLOTS[kind]
    path = root / 'operations.json'
    count = (json.loads(path.read_text()) if path.is_file() else {}).get(key, 1)
    if type(count) is not int or count < 1:
        raise ValueError(key + ' must be a positive integer')
    root.mkdir(parents=True, exist_ok=True)
    return [root / f'{prefix}-{i}.lock' for i in range(count)]


def free_slots(kind='run', repository=None):
    free = 0
    for slot in slot_files(kind, repository):
        with slot.open('a+') as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                continue
            fcntl.flock(handle, fcntl.LOCK_UN)
            free += 1
    return free


@contextmanager
def capacity(repository=None, kind='run'):
    files = slot_files(kind, repository)
    if _ACTIVE_CAPACITY.get() == files[0]:
        yield
        return
    handles = []
    selected = None
    try:
        handles = [f.open('a+') for f in files]
        while selected is None:
            for handle in handles:
                try:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    selected = handle
                    break
                except BlockingIOError:
                    pass
            if selected is None:
                time.sleep(0.25)
        token = _ACTIVE_CAPACITY.set(files[0])
        try:
            yield
        finally:
            _ACTIVE_CAPACITY.reset(token)
    finally:
        for handle in handles:
            handle.close()
