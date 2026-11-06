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


@contextmanager
def capacity(repository=None):
    root = storage.install_root(repository) / '.local/jaxatari'
    if _ACTIVE_CAPACITY.get() == root:
        yield
        return
    path = root / 'operations.json'
    settings = json.loads(path.read_text()) if path.is_file() else {}
    count = settings.get('max_parallel_runs', 1)
    if type(count) is not int or count < 1:
        raise ValueError('max_parallel_runs must be a positive integer')
    handles = []
    selected = None
    try:
        handles = [(root / ('run-slot-' + str(i) + '.lock')).open('a+') for i in range(count)]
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
        token = _ACTIVE_CAPACITY.set(root)
        try:
            yield
        finally:
            _ACTIVE_CAPACITY.reset(token)
    finally:
        for handle in handles:
            handle.close()
