"""Opt-in bounded private telemetry; conservative event slots never refund.

This is resource admission, not an atomic effects journal or an exclusive host
disk reservation. Existing storage/scoring contracts retain their own meaning.
"""
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import threading

from ..foundation_storage import storage_contract as storage
from .telemetry import EventWriter

REVISION = "a3.2-bounded-telemetry.1"
SCAFFOLD_REVISION = "jaxatari-baseline-A3.2-foundation-telemetry.1"
FIELDS = ("telemetry_revision", "telemetry_contract", "telemetry_contract_sha256", "telemetry_source_closure")
MiB = 1024**2


class TelemetryQuotaError(ValueError):
    pass


def identity(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def profile(frames, *, log_bytes=None, event_slots=None, streams=32, custom_transcript_bytes=None):
    if type(frames) is not int or frames <= 0:
        raise ValueError("Positive native-frame budget required")
    # Event volume follows learner activity over wall time, not frames: a 100K-frame,
    # two-hour run wrote 54,601 events, and each admitted event reserves 16 KiB.
    scale = max(1, (frames + 999_999) // 1_000_000)
    log_bytes = 2048 * MiB * min(scale, 8) if log_bytes is None else log_bytes
    event_slots = log_bytes // 16384 if event_slots is None else event_slots
    if type(log_bytes) is not int or not 3*16384 <= log_bytes <= 16*1024*MiB:
        raise ValueError("Explicit bounded telemetry log bytes required")
    if type(event_slots) is not int or not 3 <= event_slots <= 2**31-1:
        raise ValueError("Explicit bounded telemetry event slots required")
    if type(streams) is not int or not 1 <= streams <= 1024:
        raise ValueError("Explicit bounded telemetry streams required")
    selected = {"schema":"foundry-bounded-telemetry-v1", "learning_frame_ceiling":frames,
        "log_bytes":log_bytes, "event_slots":event_slots, "streams":streams,
        "max_event_bytes":16384, "control_bytes":64*1024,
        "native_stdout_bytes":256*MiB, "native_stderr_bytes":16*MiB,
        "admission":"conservative-nonrefundable-worst-case-event-slots",
        "write_failure":"terminal-poison-preserve-accounted-effects",
        "disk_admission":"conservative-current-free-space-not-exclusive-reservation"}
    if custom_transcript_bytes is not None:
        if type(custom_transcript_bytes) is not int or not 4096 <= custom_transcript_bytes <= 512*MiB:
            raise ValueError("Explicit bounded custom learner transcript bytes required")
        selected["custom_transcript_bytes"] = custom_transcript_bytes
    return selected


def validate_contract(selected, frames):
    if not isinstance(selected, dict) or selected != profile(frames, log_bytes=selected.get("log_bytes"),
            event_slots=selected.get("event_slots"), streams=selected.get("streams"),
            custom_transcript_bytes=selected.get("custom_transcript_bytes")):
        raise ValueError("Telemetry contract differs from its explicit bounded profile")
    return selected






def ensure_disk(private, selected, storage_config):
    """Read-only, before auth/allocation and again before private growth."""
    private = Path(private)
    if private.resolve() != private or private.is_symlink():
        raise TelemetryQuotaError("Canonical private telemetry authority required")
    existing = private
    while not existing.exists(): existing = existing.parent
    directory = private / "telemetry-v2"
    if directory.is_symlink(): raise TelemetryQuotaError("Telemetry directory alias refused")
    if directory.exists():
        allowed = {"events.jsonl","budget.json","budget.lock"}
        for item in directory.iterdir():
            if item.name not in allowed or item.is_symlink() or not item.is_file():
                raise TelemetryQuotaError("Unexpected telemetry entry or unresolved state")
        control_size = sum((directory/name).stat().st_size for name in ("budget.json","budget.lock") if (directory/name).exists())
        if control_size > selected["control_bytes"]:
            raise TelemetryQuotaError("Telemetry control byte ceiling exceeded")
    log = directory / "events.jsonl"
    if log.is_symlink(): raise TelemetryQuotaError("Telemetry log alias refused")
    used = log.stat().st_size if log.exists() else 0
    if used > selected["log_bytes"]: raise TelemetryQuotaError("Telemetry physical byte ceiling exceeded")
    db_used = storage.database_size(private)
    db_reserve = storage.DATABASE_HEADROOM
    native_remaining = 0
    for name,key in (("learner-events.jsonl","native_stdout_bytes"),("learner-stderr.log","native_stderr_bytes")):
        path = private/name
        if path.is_symlink(): raise TelemetryQuotaError("Native telemetry alias refused")
        used_native = path.stat().st_size if path.exists() else 0
        if used_native > selected[key]: raise TelemetryQuotaError("Native telemetry byte ceiling exceeded")
        native_remaining += selected[key]-used_native
    if "custom_transcript_bytes" in selected:
        transcript = private / "custom-transcript.jsonl"
        if transcript.is_symlink() or (transcript.exists() and not transcript.is_file()):
            raise TelemetryQuotaError("Custom transcript alias refused")
        remaining = selected["custom_transcript_bytes"] - (transcript.stat().st_size if transcript.exists() else 0)
        if remaining < 0:
            raise TelemetryQuotaError("Custom transcript byte ceiling exceeded")
        native_remaining += remaining
    required = (max(0, storage_config["database_bytes"]-db_used) + db_reserve
        + native_remaining + selected["log_bytes"]-used + selected["control_bytes"])
    free = shutil.disk_usage(existing).free
    if free < required: raise TelemetryQuotaError("Insufficient free disk for declared DB and telemetry headroom")
    return {"required_free_bytes":required,"observed_free_bytes":free,"exclusive_host_reservation":False}




def validate_record(record, selected):
    if not isinstance(record,dict) or record.get("contract") != selected or record.get("contract_sha256") != identity(selected):
        raise TelemetryQuotaError("Original telemetry profile changed")
    for key, maximum in (("streams",selected["streams"]),("admitted_slots",min(selected["event_slots"],selected["log_bytes"]//selected["max_event_bytes"]))):
        if type(record.get(key)) is not int or not 0 <= record[key] <= maximum:
            raise TelemetryQuotaError("Invalid monotone telemetry admission")
    return record


class Lease:
    def __init__(self, resource, count):
        self.resource, self.remaining, self.lock = resource, count, threading.Lock()

    def split(self, count):
        with self.lock:
            if type(count) is not int or count < 1 or self.remaining < count:
                raise TelemetryQuotaError("Pre-admitted event slots exhausted")
            self.remaining -= count
        return Lease(self.resource, count)

    def absorb(self, other):
        if other.resource is not self.resource: raise TelemetryQuotaError("Foreign telemetry admission")
        with other.lock:
            count = other.remaining;other.remaining = 0
        with self.lock: self.remaining += count

    def consume(self, size):
        if size > self.resource.selected["max_event_bytes"]:
            raise TelemetryQuotaError("Encoded metadata event exceeds declared byte ceiling")
        self.split(1)


class FileBudget:
    """Monotone on-disk admission: unused/lost leases remain charged on reopen."""
    def __init__(self, private, selected, storage_config, *, resume=False):
        self.private, self.selected, self.storage_config = Path(private), selected, storage_config
        self.directory = self.private / "telemetry-v2"
        self.lock = threading.RLock()
        if self.private.resolve() != self.private or self.private.is_symlink():
            raise TelemetryQuotaError("Canonical private telemetry authority required")
        ensure_disk(self.private, selected, storage_config)
        if self.directory.exists():
            if not resume: raise TelemetryQuotaError("Existing telemetry requires explicit reopen")
        else:
            if resume: raise TelemetryQuotaError("Missing original telemetry budget")
            self.directory.mkdir(mode=0o700)
        with self.locked():
            state = self.directory / "budget.json"
            if resume:
                record = self.read()
            else:
                if state.exists(): raise TelemetryQuotaError("Existing telemetry admission record")
                record = {"contract":selected,"contract_sha256":identity(selected),"admitted_slots":0,"streams":0}
            if record["streams"] >= selected["streams"]:
                raise TelemetryQuotaError("Telemetry stream quota exhausted")
            record["streams"] += 1
            self.save(record)

    @contextlib.contextmanager
    def locked(self):
        with self.lock:
            if self.directory.is_symlink() or self.directory.resolve() != self.directory:
                raise TelemetryQuotaError("Telemetry directory identity changed")
            path = self.directory / "budget.lock"
            descriptor = os.open(path, os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW, 0o600)
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX)
                if os.fstat(descriptor).st_ino != path.stat().st_ino:
                    raise TelemetryQuotaError("Telemetry lock identity changed")
                yield
            finally:
                original = sys.exc_info()[1]
                cleanup = []
                for action in (lambda: fcntl.flock(descriptor, fcntl.LOCK_UN), lambda: os.close(descriptor)):
                    try: action()
                    except BaseException as error: cleanup.append(error)
                if cleanup:
                    if original is not None:
                        original.add_note("Telemetry lock cleanup: " + ",".join(type(error).__name__ for error in cleanup))
                    else: raise cleanup[0]

    def read(self):
        path = self.directory / "budget.json"
        if path.is_symlink() or not path.is_file() or path.stat().st_size > self.selected["control_bytes"]//2:
            raise TelemetryQuotaError("Original telemetry budget missing or unbounded")
        record = json.loads(path.read_bytes())
        return validate_record(record,self.selected)

    def save(self, record):
        data = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
        if len(data) > self.selected["control_bytes"]//2:
            raise TelemetryQuotaError("Telemetry control record exceeds declared ceiling")
        path = self.directory / "budget.json"; temporary = self.directory / "budget.tmp"
        if path.is_symlink() or temporary.exists(): raise TelemetryQuotaError("Telemetry state alias or unresolved prior temporary file")
        try:
            descriptor = os.open(temporary, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600)
            with os.fdopen(descriptor,"wb") as stream:
                stream.write(data);stream.flush();os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            original = sys.exc_info()[1]
            try: temporary.unlink(missing_ok=True)
            except BaseException as cleanup:
                if original is not None: original.add_note("Telemetry temporary cleanup: " + type(cleanup).__name__)
                else: raise

    def admit(self, count):
        if type(count) is not int or count < 1: raise ValueError("Positive bounded event admission required")
        with self.locked():
            record = self.read(); total = record["admitted_slots"]+count
            if total > self.selected["event_slots"] or total*self.selected["max_event_bytes"] > self.selected["log_bytes"]:
                raise TelemetryQuotaError("Independent telemetry event/byte quota exhausted")
            ensure_disk(self.private, self.selected, self.storage_config)
            record["admitted_slots"] = total;self.save(record)
        return Lease(self, count)

    def append(self, encoded, lease):
        data = encoded.encode();lease.consume(len(data))
        if lease.resource is not self: raise TelemetryQuotaError("Foreign telemetry admission")
        with self.locked():
            record=self.read();path=self.directory/"events.jsonl"
            if path.is_symlink(): raise TelemetryQuotaError("Telemetry log alias refused")
            size=path.stat().st_size if path.exists() else 0
            if size+len(data) > min(self.selected["log_bytes"],record["admitted_slots"]*self.selected["max_event_bytes"]):
                raise TelemetryQuotaError("Physical telemetry bytes exceed admission")
            descriptor=os.open(path,os.O_WRONLY|os.O_APPEND|os.O_CREAT|os.O_NOFOLLOW,0o600)
            with os.fdopen(descriptor,"ab") as stream:
                stream.write(data);stream.flush()

    def snapshot(self):
        with self.locked():
            record=self.read();path=self.directory/"events.jsonl"
            if path.is_symlink(): raise TelemetryQuotaError("Telemetry log alias refused")
            return {"admitted_event_slots":record["admitted_slots"],"charged_max_event_bytes":record["admitted_slots"]*self.selected["max_event_bytes"],
                "streams":record["streams"],"observed_log_bytes":path.stat().st_size if path.exists() else 0,
                "unused_slots_refunded":False}


class BoundedEventWriter(EventWriter):
    def __init__(self, private, selected, storage_config, *, resume=False, **kwargs):
        self.resource = FileBudget(private, selected, storage_config, resume=resume)
        self.lifecycle = self.resource.admit(3)  # open, close, supervisor_finished
        self.local = threading.local()
        super().__init__(self.resource.directory/"events.jsonl", **kwargs)

    def admit(self, count): return self.resource.admit(count)

    def emit(self, *args, admission=None, **kwargs):
        self.local.admission = admission or self.lifecycle
        try: return super().emit(*args, **kwargs)
        finally: del self.local.admission

    def _append(self, encoded):
        self.resource.append(encoded, self.local.admission)
