# SQLite archival — 22 October 2026

Implementation 80df7574 adds verified byte-preserving gzip archival of closed
public-history and budget-ledger SQLite files, a bounded on-demand read-only
reader, and standard-start postprocessing. Existing installed execution sources
and in-flight queues are unchanged. The shared outer dispatcher is updated.

52 files in 51 closed runs: 5.239 GiB before, 2.117 GiB after, 3.123 GiB saved.
Every archived file was streamed back and its logical SHA-256 checked before
original removal. Per-database manifests are retained beside gzip archives.
Many of the 51 runs only needed the small remaining budget database archived;
this is not 51 newly completed learner runs.

Nine skipped records: five historical runs with SQLite sidecars, three historical
learning records without a qualifying terminal closure, and the unclosed Seaquest
broad8 rollout run. No checkpoint or forced closure was performed. Older already
compressed databases were not recompressed. RESULT.json names all decisions.

Five focused tests cover roundtrip/query-only access/cache cleanup, refusal with
WAL or unconfirmed closure, archive conflict preservation, cache size/identity
failure, and terminal-receipt selection. Two existing terminal-archival tests
pass. Standard profile inspection passes. No learning or evaluation was launched.

The reader supports logical original paths and historical gzip without manifests.
New archive SHA-256 is checked during bounded inflation. Cache copies are deleted
after query or error; interrupted copies are removed at next lease. Original
SQLite bytes, including page layout, are preserved. Dashboard periodic polling
retains its existing archived-history behavior; explicit history analysis uses
tools/sqlite_runs.py query or sqlite_archive.open_sqlite.

Detailed operation: docs/RUN_STORAGE.md.
