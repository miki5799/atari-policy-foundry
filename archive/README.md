# History & provenance

**The cleanup changes the reading surface; the original research histories remain
available.** This branch descends from coordination `main@3d8b8a1` and replaces
its old runtime, chronological journals and operational logs with a small review
layout. No policy was retrained or evaluated during preparation.

## Find an original state

All **99 original branch tips** are preserved verbatim as
`history/2026-10-08/<original-branch>`. [branches.json](branches.json) records
each full commit ID. The private GitHub repository includes those history
branches alongside the curated default view.

The [12 October preservation manifest](history-20261012.json) maps all **100
pre-publication ordinary heads** to their exact retained refs. Ninety-seven
unchanged tips reuse the 8 October refs; newer coordination, Montezuma diagnostic
and prepared publication tips use `history/2026-10-12/…`. All eight original
tags retain their exact objects. No source branch was deleted or reset.

| Original material | Preserved branch | Useful path at that branch |
|---|---|---|
| Coordination state and consumed panels | `history/2026-10-08/main` | `PROJECT_STATE.md`, `consolidation/CONSUMED_PANELS.json` |
| Current reviewed system-identification scaffold | `history/2026-10-08/v412-20m-three-bindings-20261007` | `research/jaxatari/scaffolds/` |
| Reviewed baseline A3.2 | `history/2026-10-08/jaxatari-baseline-A3.2` | `research/jaxatari/scaffolds/` |
| Original mirror foundry | `history/2026-10-08/consolidation/canonical-foundry-2026-09-07` | `arcade/`, `envs/` |
| Original Seaquest framework | `history/2026-10-08/source/seaquest-framework/main` | `arcade/`, `envs/` |
| Seaquest planner validation | `history/2026-10-08/validate/seaquest-planner-2026-09-07` | `envs/seaquest/validation_2026-09-07/RESULT.md` |
| Evaluator analysis and Frostbite correction | `history/2026-10-08/analysis/v412-20m-evaluator-20261005` | `research/jaxatari/analyses/` |
| Montezuma simulator transfer diagnostics | `history/2026-10-08/eval/montezuma-jax-transfer-20260924` | `research/evaluations/` |

For example, with a clone that includes remote branches:

```sh
git show origin/history/2026-10-08/main:PROJECT_STATE.md
git show origin/history/2026-10-08/main:consolidation/CONSUMED_PANELS.json
```

The two older foundries remain distinct implementations. Source copies in the
current tree are selected reading artifacts with exact per-file manifests;
they do not merge the foundries or replace their frozen execution environments.

## Uncommitted work and local evidence

[working-trees.json](working-trees.json) records snapshots of five dirty
worktrees. Original working files and staging were preserved. Three snapshots
of research work are included in the private history export; two snapshots of
untracked collections stay under local `history-local/2026-10-08/…` branches.
The latter include downloaded paper caches and generated presentation material.
They remain available on the research machine and are not pushed to GitHub.

The 12 October manifest records six dirty worktrees. Four research snapshots
are included in the private export; two collection snapshots remain local.
Unchanged working trees reuse their earlier snapshot. The Montezuma skull
diagnostic's working state and subsequently committed completion are preserved
with their original scope; the selected results remain an 8 October snapshot.

The central raw run store, retained archives, dependency environments, source
checkouts and original Seaquest checkout remain in place. They are excluded
from the review export. Compact result metadata records source hashes, while
operational paths and full transcripts remain local. History branches can
contain original machine paths and manual transcripts.

## Maintenance scope

[hygiene-report.json](hygiene-report.json) records the private-export scan and
its limits. [maintenance.json](maintenance.json) records the final preparation
checks. The original coordination branch receives a maintenance event with
zero new gameplay frames and zero panel consumption.

The completed coordination entry is also exported separately as
`history/2026-10-09/coordination@7d34c82`. The immutable 8 October snapshot above
continues to identify the pre-cleanup state.

Selected [Foundry research material from NUDGE](nudge-foundry/README.md) is
preserved as exact author-file snapshots with original source manifests. NUDGE
and symbolic-ce-repair remain independent repositories. The publication event
is recorded in [publication-20261012.json](publication-20261012.json).

The completed 12 October publication entry is retained separately at
`history/2026-10-12/publication-coordination@c3aa67b`. It includes the latest
consumed-panel ledger and points to the concurrently completed Montezuma
diagnostic at `history/2026-10-12/montezuma-finalized-diagnostic@f142a9f`.
These two additional refs supplement the 116 original export refs; the dated
preservation manifest remains an exact record of its pre-publication inputs.

The original measurement records keep their historical scope. The selected
preview results are a dated metadata snapshot; they do not silently revise
earlier papers, evaluations or incomplete attempts. A later public release
needs the licensing/material review described in [NOTICE.md](../NOTICE.md).
