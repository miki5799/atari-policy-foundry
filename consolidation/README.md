# Canonical foundry branches — 7 September 2026

Current coordination lives on `main`. Read [PROJECT_STATE.md](../PROJECT_STATE.md)
first. This map preserves the import history; the earlier consolidation branch
and FINAL_VERIFICATION.json remain historical snapshots of that operation.

`/Users/mikaelhailu/dev/atari_policy_foundry_mirror` is the canonical Git home for both foundry histories. This completes history and branch consolidation. Shared runtime code reconciliation is deferred: separate branches retain each implementation and its policies exactly.

The Seaquest source checkout `/Users/mikaelhailu/dev/seaquest_counterexample_distillation` remains unchanged and available to existing Claude Code sessions. The import is a snapshot, not automatic synchronization. No original mirror branch or checkout was switched, merged, or removed. No remote push was made.

## Branches to use

| Direction | Canonical branch | Imported/preserved tip |
|---|---|---|
| Mirror Bank Heist | `run/bankheist/2026-08-30` | `567bb8d` |
| Mirror initial scaffold | `main` | `b6b57fb` |
| Framework cumulative main | `source/seaquest-framework/main` | `0d95aaf` |
| Framework Bank Heist | `source/seaquest-framework/run/bankheist/2026-08-31` | `73e9173` |
| Framework Frostbite | `source/seaquest-framework/run/frostbite/2026-08-30` | `877f135` |
| Framework Kangaroo | `source/seaquest-framework/run/kangaroo/2026-08-31` | `0d95aaf` |
| Framework Venture | `source/seaquest-framework/run/venture/2026-08-31` | `0465f24` |
| Mirror Kangaroo capability | `run/kangaroo/2026-08-30` | `7e17952` |
| Mirror Montezuma capability | `run/montezumarevenge/2026-08-30` | `793a94c` |
| Mirror Private Eye | `run/privateeye/2026-08-30` | `d1142b3` |
| Asterix RGB discovery | `source/asterix/pixels-only-discovery` | `d9bd756` |
| Asterix privileged alternative | `source/asterix/privileged-oracle` (also `source/asterix/main`) | `f541d66` |
| Current coordination | `main` | PROJECT_STATE.md and this ledger |
| Prior coordination snapshot | `consolidation/canonical-foundry-2026-09-07` | `cb88731` |
| Seaquest planner frozen validation | `validate/seaquest-planner-2026-09-07` | separate continuation from framework main |
| Primary reproducible discovery protocol | `research/reproducible-discovery-2026-09-07` | separate research continuation |

Asterix’s RGB and privileged histories also have exact separate branches in the mirror; its existing checkout is unchanged. They retain their original capsule layout rather than being ported into the object runtime.

All six framework source tags are copied with the prefix `source/seaquest-framework/`, preserving annotated tag objects as well as peeled commits. [IMPORTED_REFS.json](IMPORTED_REFS.json) gives exact mappings. The four framework run branches above are convenience aliases for the retained result tags; their original source branches were already merged and removed in the preceding cleanup.

The original Seaquest distillation history remains at `source/seaquest-framework/archive/seaquest/original-distillation-2026-08-30`. It is historical evidence, not an active student/teacher priority. Montezuma and Kangaroo stay focused capability experiments with their existing result qualifications. Main research priority is reproducible discovery allowing perception, temporal state, dynamics and policy changes; compression resumes only once a qualified behavior is worth preserving.

## Validation panel coordination

[CONSUMED_PANELS.json](CONSUMED_PANELS.json) preserves the union of historical burnt-panel records, including overwritten records recovered from older commits, plus tracked episode seeds and supplementary journal evidence. Manually inspected NUDGE and RGB discovery records also contribute Seaquest consumption. Its initial scan covers 115 reachable commits from both histories before new validation. Each record names the source commit, path and blob. Different artifacts on the same panel remain separate records.

| Game | Historically consumed held-out seeds | Other recorded/explicitly documented use |
|---|---|---|
| Bank Heist | 1000–1039 | probe 0–4, search 10–19 |
| Frostbite | 1000–1019 | probe 0–4, search 10–19 |
| Kangaroo | 1000–1019 | consult run tools and journals for diagnostics |
| Montezuma | 1000–1019 | 0–4, 10–49; reusable panels include guard-censored episodes |
| Private Eye | 1000–1019 | fresh comparison 20–99; journals also document probe/search use |
| Venture | 1000–1019 | consult run tools and journals for diagnostics |
| Seaquest | historical distillation 100–119 conservatively consumed | planner 0–4, 10–19; NUDGE 0–19; RGB 20–24, 50–59, 400–403; 1000–1019 now completed and consumed on the validation branch |

Before any validation, consult this canonical record **and newer reservation/results records on the validation branches**, including when executing in the retained source checkout. A branch-local empty `panels.json` does not make seeds fresh. A crashed, partial, censored, or previously inspected run consumes its seeds for later adaptive work. Document and commit the reservation before evaluation; append outcomes without removing earlier records. Do not run concurrent validations on the same game/panel. The Seaquest reservation is now appended to this record (freeze `8820856`, reservation commit `7e2eae8`); the validation branch recorded it before rollout. Its completed-result event is appended separately: all 20 episodes terminated naturally, median 96,560, IQM 96,623, mean 98,845.5. Before/after dependency hashes matched. This is a warm object-policy capability result, not an independent RGB discovery replication.

The historical scan cannot certify absence of unrecorded or external runs. Missing raw original Seaquest distillation output is documented in the previous archive; the report/protocol is retained and its panel conservatively excluded. Independent discovery runs can share a prespecified final panel for fair comparison only if candidates freeze independently before any result is disclosed; after disclosure it is consumed for future adaptation.

## Deferred runtime reconciliation

The mirror Bank Heist and framework main share base `4938aa44ce4e15f290a9c8f9cce23b791b8f1bbf`, with 21 and 33 unique commits respectively. Nine shared-runtime paths differ: `arcade/compare.py`, `forensics.py`, `games.py`, `life.py`, `newenv.py`, `object_env.py`, `probes.py`, `tests/test_substrate.py`, and `timeline.py`.

Framework history includes death-animation/nearest-object diagnostics, timeline and reward/clearance instruments, and run retrospectives. Mirror history includes sequential single-worker evaluation, staged option search and reusable checkpoint branch panels. Montezuma also has dependency-complete freeze work on its own branch. These changes require behavioral review before combination; copying one `arcade/` directory over another would discard work. Each branch continues to use its matching runtime and policy set.

The two initial main-line `arcade.promote` versions are identical and freeze only the policy file, burning the panel after completion. That inherited limitation was addressed by a pinned-file wrapper with pre-execution reservation for the isolated Seaquest validation; historical freezes are not silently upgraded by the import.

For continued source work, first commit there as usual, then fetch its heads/tags into the same namespace from the mirror. A normal fetch refuses non-fast-forward branches/tag replacements; preserve a dated snapshot and review any rewrite instead of forcing over history. Never switch the retained source checkout just to update the mirror. New work can use worktrees under `/Users/mikaelhailu/dev/_atari_foundry_worktrees/`.

## Current validated result and next research step

Seaquest primary result is committed at `3dca878` on
`validate/seaquest-planner-2026-09-07`, path
`envs/seaquest/validation_2026-09-07/RESULT.md`. The discovery protocol and
operations are on `research/reproducible-discovery-2026-09-07`, paths
`research/discovery/PROTOCOL.md` and `research/discovery/OPERATIONS.md`.
Use `git show <branch>:<path>` from any checkout for these documents.
The discovery kit is preparation, not a completed comparison; choose the common
batch budget before dispatch. Historical student/teacher arms remain archived.
