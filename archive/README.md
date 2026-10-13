# History & provenance

**Current consolidation · 13 October 2026.** All Foundry branches are now
published under their local names, including the formerly excluded
`history-local/` snapshots. [BRANCHES.md](../BRANCHES.md) maps active work;
[CONTRIBUTING.md](../CONTRIBUTING.md) explains shared coordination and local runs.
The dated manifests below retain their original preparation/export scope.
The current [run-artifact collection](../results/runs/README.md) and
[external-source archive](source-workspaces/jaxatari-fidelity/README.md)
close gaps left by the initial reading-only export.

**The original research histories remain available.** The initial publication
preview descended from coordination `main@3d8b8a1` and offered a small review
layout. Shared main now also retains the original coordination/research records;
the retired runtime remains on its preserved implementation/history branches.
No policy was retrained or evaluated during consolidation.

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
| Coordination state and consumed panels | [`history/2026-10-08/main`](https://github.com/miki5799/atari-policy-foundry/tree/3d8b8a1279d9e11393237b028b704de07e48242c) | `PROJECT_STATE.md`, `consolidation/CONSUMED_PANELS.json` |
| Current reviewed system-identification scaffold | [`history/2026-10-08/v412-20m-three-bindings-20261007`](https://github.com/miki5799/atari-policy-foundry/tree/67180a1e0e6458e02dcf59c3c2efeefb858d91ca) | `research/jaxatari/scaffolds/` |
| Reviewed baseline A3.2 | [`history/2026-10-08/jaxatari-baseline-A3.2`](https://github.com/miki5799/atari-policy-foundry/tree/5bf7f669a7a6cdc128c3db3031f3c51c844e436e) | `research/jaxatari/scaffolds/` |
| Original mirror foundry | [`history/2026-10-08/consolidation/canonical-foundry-2026-09-07`](https://github.com/miki5799/atari-policy-foundry/tree/cb88731c1aebf38cb92e871596c57cfd299c522d) | `arcade/`, `envs/` |
| Original Seaquest framework | [`history/2026-10-08/source/seaquest-framework/main`](https://github.com/miki5799/atari-policy-foundry/tree/0d95aafc3ed415c65057d0b72097d030ef4105ae) | `arcade/`, `envs/` |
| Seaquest planner validation | [`history/2026-10-08/validate/seaquest-planner-2026-09-07`](https://github.com/miki5799/atari-policy-foundry/tree/3dca87812d963ea6376bd16daa5a3e1fa652e483) | `envs/seaquest/validation_2026-09-07/RESULT.md` |
| Evaluator analysis and Frostbite correction | [`history/2026-10-08/analysis/v412-20m-evaluator-20261005`](https://github.com/miki5799/atari-policy-foundry/tree/604161f53be51047b1a09b3b32c48945b73bbc1e) | `research/jaxatari/analyses/` |
| Montezuma simulator transfer diagnostics | [`history/2026-10-08/eval/montezuma-jax-transfer-20260924`](https://github.com/miki5799/atari-policy-foundry/tree/4bfc1d5b8b3882c38157bb2fe0121eb23113d97d) | `research/evaluations/` |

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
They were initially retained only on the research machine. The current
all-branch publication also preserves these refs on the private repository.

The 12 October manifest records six dirty worktrees and the original export
decision: four research snapshots were exported, two collection snapshots stayed
local until the current all-branch consolidation.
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
