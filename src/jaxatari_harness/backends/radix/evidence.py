"""Bounded, private request, response, and tool evidence for one fresh run."""
import base64
import json
import os
from pathlib import Path
import tempfile

from .context import wire


def write_json(path, data):
    """Write a small JSON file atomically."""
    path = Path(path)
    fd, name = tempfile.mkstemp(prefix='.radix-', dir=path.parent)
    temp = Path(name)
    try:
        with os.fdopen(fd, 'w') as out:
            json.dump(data, out, separators=(',', ':'), allow_nan=False)
            out.write('\n')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


class TranscriptLimit(ValueError):
    pass


def encoded_payload(payload):
    return base64.b64encode(payload).decode('ascii')


def payload_room(byte_count):
    return 4 * ((byte_count + 2) // 3)


class Transcript:
    def __init__(self, private, limit, *, resume=False):
        self.path = private / 'radix-transcript.jsonl'
        self.limit = limit
        self.used = 0
        self.stream = None
        self.resume = resume

    def __enter__(self):
        if not self.resume:
            descriptor = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        else:
            # A resumed run appends; a record torn by the interruption is cut off first.
            descriptor = os.open(self.path, os.O_RDWR | os.O_NOFOLLOW)
            size, end = os.fstat(descriptor).st_size, -1
            while end < 0 and size > 0:  # the last newline, read backwards without loading the file
                start = max(0, size - 1024**2)
                found = os.pread(descriptor, size - start, start).rfind(b'\n')
                end, size = (start + found, size) if found >= 0 else (-1, start)
            os.ftruncate(descriptor, end + 1)
            os.lseek(descriptor, 0, os.SEEK_END)
            self.used = end + 1
        self.stream = os.fdopen(descriptor, 'wb')
        return self

    def __exit__(self, *_):
        self.stream.close()

    def require(self, size):
        if self.used + size > self.limit:
            raise TranscriptLimit('radix harness transcript limit reached')

    def append(self, kind, **data):
        record = wire({'kind': kind, **data}) + b'\n'
        self.require(len(record))
        self.stream.write(record)
        self.stream.flush()
        os.fsync(self.stream.fileno())
        self.used += len(record)
