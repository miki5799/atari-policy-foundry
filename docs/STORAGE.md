# Shared artifacts and local execution

**Git stores research work and essential results. The designated local runner
retains execution state and large raw evidence.**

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

`.local/jaxatari/runs`, `evaluations`, `archives` and the authoritative registry
contain research evidence. They are **not disposable caches**. Retention ZIPs
and `.retention/manifest.json` must be preserved together; a manifest alone
cannot restore excluded files. Portable exports supplement these stores.

`capsules`, `worktrees`, `sources` and `upstream` support specific versions and
runs. Preserve their Git branches and identities instead of versioning duplicate
working directories. Capture unique external source changes separately.

## Development-specific installations

Environments, package installations, JIT caches, dashboard process files,
sockets, locks and temporary views stay local. Sprite/state assets and ownership
markers belong to particular Atari runtimes. Share source/version identities
without copying installation trees or ROMs.

The original Seaquest and external NUDGE/JAXAtari checkouts remain available.
Imports are pinned snapshots, not automatic synchronization.

## Ignore policy

Shared main excludes `.local/`, environments, caches, credentials, temporary
files and bulk generated output. Essential artifacts are exported outside them.
Historical ignore rules keep their old scope. New working branches should adopt
current machine-local exclusions alongside their implementation-specific rules.

All Foundry branches, including former `history-local/` collections, are now
published privately. This does not make historical machine paths portable or
promote provisional results into final claims.
