# Storage cleanup and new-run routing — 14 September 2026

Implementation: `storage-retention-20260914@590c506`, based on
`opencode-sol-recovery-20260913@e390452`. Full cleanup receipts, source, tests,
archive readers and restore instructions are committed there under
`research/jaxatari/storage-20260914/README.md`.

Project `.local` allocated file blocks decreased from 12.55 to 5.20 GiB
(7.36 GiB / 58.6%). Removed 26 npm caches, consolidated 26 byte-verified
package trees, and archived 2,191 large files across 28 terminal run roots.
All archived originals were decompressed and SHA256-verified before removal.
Final policy, freeze, status and central results were checked unchanged.
Four historical nonterminal records were excluded from run archiving. Existing
uncommitted work and every branch/worktree were preserved. APFS shared blocks
and snapshots can make actual volume reclaim differ from these file-block totals.

New OpenCode/reimagined runs should be freshly prepared from the implementation
revision: shared pinned dependencies, byte-exact compressed content references,
single-copy public responses, verified post-run archiving, central default run
location. This is not a runtime replacement for already frozen runs. Other scaffold
versions require an explicit forward port or a declared historical storage choice.
No information rights, policy criteria, folds, frames or game semantics changed.

Readers: `storage.py read|verify|restore|archive RUN_ROOT`; for content references,
`evidence_reader.py RUN_ROOT host/responses/ID.request.json --body` or `--expand`.
Tools are under the implementation branch's `research/jaxatari/scaffolds/common/`.
A missing original may be recorded in `RUN_ROOT/.retention/manifest.json`.
Keep that manifest and its ZIP archives together. Missing raw paths do not mean
missing evidence or fresh seeds. Old supervisors do not cooperate with the new
archive lock: independently verify stopped writers before offline maintenance.

Measured replay: 251 historical requests, 188.21 MB ->14.41 MB logical storage,
92.34% reduction, all original request hashes matched. This is a storage replay,
not a new game outcome or token-cost measurement. 79 common Python tests (5 skipped),
15 integration tests and JS checks passed; real native catalogue/isolation checks
also passed with zero models and zero game frames. No hard storage quota or
history eviction introduced. History databases remain a possible future optimization.

Wave2 and its automation remain paused. No new evaluation or consumed panel.
Main's previous storage audit is a historical pre-cleanup snapshot.
