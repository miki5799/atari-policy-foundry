"""Bounded, private request, response, and tool evidence for one fresh run."""
import base64
import os

from .context import wire


class TranscriptLimit(ValueError):
    pass


def encoded_payload(payload):
    return base64.b64encode(payload).decode('ascii')


def payload_room(byte_count):
    return 4 * ((byte_count + 2) // 3)


class Transcript:
    def __init__(self, private, limit):
        self.path = private / 'custom-transcript.jsonl'
        self.limit = limit
        self.used = 0
        self.stream = None

    def __enter__(self):
        descriptor = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        self.stream = os.fdopen(descriptor, 'wb')
        return self

    def __exit__(self, *_):
        self.stream.close()

    def require(self, size):
        if self.used + size > self.limit:
            raise TranscriptLimit('custom learner transcript limit reached')

    def append(self, kind, **data):
        record = wire({'kind': kind, **data}) + b'\n'
        self.require(len(record))
        self.stream.write(record)
        self.stream.flush()
        os.fsync(self.stream.fileno())
        self.used += len(record)
