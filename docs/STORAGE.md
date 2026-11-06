# Shared artifacts and local execution

**Git stores research work and essential results. The designated local runner
retains execution state; closed history databases are archived on Hugging Face.**

| Material | Shared destination | Local or development-specific material |
|---|---|---|
| Scaffold, broker, adapters, prompts, schemas, configuration | Matching implementation branch | Installed environments and exported capsules |
| Frozen policies and final episode results | `results/runs/`, identities and source checksums | Development histories, private events and model transcripts |
| Frozen learner models, memory, learning reports and stop records | `results/learning-notes/`, exact bytes and freeze/source identities | In-progress notes and unbounded conversation/event streams |
| Reports, manuscripts and explanatory figures | `research/`, `paper/`, `docs/`, `assets/`, indexed archives | Build caches and duplicate exports |
| External simulator changes | `archive/source-workspaces/`, exact bases, patches and source selections | Full source checkouts and installed runtimes |
| Seed consumption and coordination | `consolidation/CONSUMED_PANELS.json` and dated read-only registry/ledger snapshots | Authoritative `.local/jaxatari/run-registry.json`, locks and process state |
| Evaluation diagnostics | Topic branch, report and essential trace summaries | Replay dumps, cloned-state blobs and large traces |
| Selected explanatory media | Small original clips and images under `results/`, with hashes and source report | Unselected recordings and large render/replay stores |
| Paper-score analyses | Authored scripts, reference metadata, selected tables | Downloaded papers and inspection caches; earlier collections remain in history |

## Preserve locally

The installation-wide `.runs/` root contains the migrated original run,
study and diagnostic evidence. It is **not a disposable cache** and is ignored
by Git. See [RUN_STORAGE.md](RUN_STORAGE.md) for its catalog, resolver,
supported writers and migration evidence. Old recorded `.local/` and temporary
paths resolve through the relocation sidecar; do not recreate those stores.
The authoritative registry remains under `.local/jaxatari`. Retention ZIPs
and `.retention/manifest.json` must be preserved together; a manifest alone
cannot restore excluded files. Portable exports supplement these stores.

After closure, history databases are compressed and uploaded to the private
Hugging Face dataset `miki5799/jaxatari-run-histories`. Verified uploads replace
local histories with manifests; policies, results and configuration remain local.
The SQLite reader downloads histories temporarily when needed; see
[RUN_STORAGE.md](RUN_STORAGE.md#lifecycle-and-closure).

Immutable automatic snapshots, explicitly tagged packages and the shared
`upstream` installation support execution. Old pinned `sources` remain only
for existing/historical runs. Worktrees are temporary code checkouts, not run owners. Preserve their
Git branches and identities instead of versioning duplicate
working directories. Capture unique external source changes separately.

## Development-specific installations

Environments, package installations, JIT caches, dashboard process files,
sockets, locks and temporary views stay local. Sprite/state assets and ownership
markers belong to particular Atari runtimes. Share source/version identities
without copying installation trees or ROMs.

The original Seaquest and external NUDGE/JAXAtari checkouts remain available.
Imports are pinned snapshots, not automatic synchronization.

## Ignore policy

Shared main excludes `.runs/`, `.local/`, environments, caches, credentials, temporary
files and bulk generated output. Essential artifacts are exported outside them.
Historical ignore rules keep their old scope. New working branches should adopt
current machine-local exclusions alongside their implementation-specific rules.

All Foundry branches, including former `history-local/` collections, are now
published privately. This does not make historical machine paths portable or
promote provisional results into final claims.
