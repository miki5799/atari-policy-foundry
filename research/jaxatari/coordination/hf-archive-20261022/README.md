# Private Hugging Face history archive

Dataset: https://huggingface.co/datasets/miki5799/jaxatari-run-histories (private).
Implementation: ac170b0f on main, using the authenticated official hf CLI.
The original INITIALIZATION.json records the earlier metadata-only initialization;
it does not describe the now connected storage adapter.

Pilot: seedaccess-mspacman-fixed0-free-20261021-01. Full remote readback passed,
local gzip was removed, then an original-path query downloaded the pinned archive
and returned 241225 history rows. Temporary download and inflated SQLite were removed.
Original config, recipe, reservation, result and terminal-report hashes were unchanged.
PILOT_UPLOAD.json and PILOT_QUERY.json retain the actual evidence.

BASELINE.json freezes 148 local history archives and their allocated bytes;
ELIGIBLE_RUN_IDS.json freezes 149 eligible records (148 existing gzip histories and one still-uncompressed history).
Only those records are processed in this bulk operation. Already running and
ambiguous historical runs are excluded. No new model calls, frames or reservations.

Each upload is fully downloaded from its exact commit and checked before local
eviction. Each retained local *.sqlite.gz.manifest.json contains a pinned remote
reference and compressed/logical identities. Policies and scientific results remain
local. Small budget ledgers remain local. See docs/RUN_STORAGE.md for commands.

Completion: 149 histories offloaded (one pilot, 148 bulk), zero transfer errors.
All local gzip/raw histories in this frozen selection are absent and all 149 local
manifests retain verified exact-commit remote references. RESULT.json records totals
and the 13 excluded records (eight lacking closure proof, five with SQLite sidecars).
BULK_RESULT.json records each bulk transfer; REMOTE_REFERENCES.json retains locators.

Space: the 148 preexisting gzip archives occupied 17,338,212,352 allocated bytes
(16.147 GiB; BASELINE.json is authoritative). The remaining closed run additionally
removed 105,037,824 bytes of initially uncompressed SQLite data. Its initial physical
allocation was not separately captured, so the physical saving is at least 16.147
GiB, approximately 16.2 GiB including that database. This excludes the earlier SQLite
compression savings and does not infer attribution from whole-disk free-space changes.

Nine targeted tests passed (four HF adapter tests and five existing SQLite tests).
The real pilot independently exercised remote-only reading after local eviction.
The existing standard starter completion hook now invokes this remote-enabled path;
already-running queues and installed execution pins were not rewritten.
