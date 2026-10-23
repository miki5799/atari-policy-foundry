# Dashboard storage integration — 23 October 2026

Adjacent `dashboard-atari-learner`, branch
`fix/relocated-replay-links-20261023`, commit
`1cf09bc6cbaa50b8c767091fa87e3ba68f764636`.

Both designs rejected valid retained videos because the current catalog key
differs from the old media key. Their player/layout now accept the server-resolved
fixed local replay route. Server manifest/path/symlink/range validation remains.
All55 ready catalog records resolve to existing files. Live Seaquest A3 byte-range
request returned206; both Classic and Research workspace decoded160×210 video,
readyState4, duration708.733s and advancing playback time. Screenshots remain in
the local chat visualization directory; no media was generated or copied.

Remote-only history manifests now preserve the existing archived annotation.
Only bounded16KiB local metadata is read, with schema/filename/verified-locator
checks. No remote downloader or simulator dependency was added. Live API after
activation labels old A3 and new Seaquest broad8/free histories archived; retained
A3 training events still supply12 tests, while broad8/free has no small test feed.

The analysis in the dashboard's
`docs/STORAGE_INTEGRATION_REVIEW_20261023.md` covers migration8c3937b8 and subsequent
changes through Foundry57f0f46f. Existing catalog/alias/dismissal/retained-artifact,
gzip metadata and52fba54 heartbeat adapters already cover the reviewed cases.
Remaining work is a compact durable development-score feed before archival
(one-off backfill through the scoped archive reader, outside polling), and
publication of already verified core replay artifacts into the dashboard-owned
media manifest. `tools/run_dashboard/export_core_replay.py` already produces
diagnostic1x/8x media; the old exporter is not a universal core adapter. Do not
silently label a selected diagnostic episode as the final median representative.

Validation: both-design replay regression, existing view/Classic checks and
seven targeted Python checks passed. Coverage includes local URL boundaries,
incomplete panels, remote annotation/no DB opening, local SQLite read-only,
catalog media/dismissal aliases, gzip final metadata, shared installation and
hidden direct links. No full suite or simulation repeated.

Only the dashboard service was restarted, PID47986→63766, port8765; the stale
PID21543 metadata was corrected. Run files, preferences, policies, final results,
runtime pins and consumption reservations remain unchanged. Zero evaluations,
game frames, model calls, archive downloads or viewing exports. Local commits
only, no push.
