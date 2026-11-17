# Branch triage, 15 November 2026

Dated record. It documents one pruning step and a classification of every
remaining local branch at that time. It is not maintained; later branch changes
belong in a new record. Working branch: `work/branch-triage-20261115`, from local
`main` at `23f02191`. No game, model or evaluation run was made, nothing was
fetched or pushed, and the remote `github-review` was not touched. Measurements
were taken between 16:00 and 16:30 CET. The branches dispatched today belong to
live sessions, and their tips may have moved since.

Supporting files in [branch-triage-20261115/](branch-triage-20261115/):

- `deleted-refs.txt`: the nine deleted branches with full tip SHAs.
- `unreachable-recorded-commits.txt`: 103 commits that records cite but no ref,
  reflog or worktree HEAD reaches.
- `missing-history-refs.txt`: the 39 of the 99 history refs of 8 October that
  no longer exist.
- `rows.json`: the per-branch measurements the appendix is rendered from.
- `triage.py` and `table.py`: the read-only scripts that produced the
  measurements and the appendix.

## Headline

Nine merged branches were deleted. Of the 126 unmerged branches that remain,
only today's ten are pending work:

- 56 are second names for refs already kept under `history/2026-10-08/`.
- 59 carry commits that `main`'s records, or its live code, cite by SHA.
- 10 are today's dispatched work.
- 1 (`work/sqlite-archive-20261022`) is patch-equivalent to `main` and cited nowhere.

The cheap reduction is to drop the 56 aliases and to replace the other names
with annotated archive tags. Ten of those branches carry capabilities that
are not on `main` (Pi backend, search arm B, the C4 bridge, intervention
adapters, the fork guard). Two more have no module of their name on `main`. Tagging keeps their code but leaves them off `main`;
whether that is acceptable is the user's decision.

**More urgent than the branch count:** 103 cited commits are reachable from no
ref. 89 of them belong to 39 history refs of 8 October that no longer exist. A
`git gc` or `git maintenance` run could delete them. See
[Findings outside the branch count](#findings-outside-the-branch-count).

## Scope and counts

At the start of the session the repository held:

- 216 local branches: `main`, 73 `history/…`, 3 `history-local/…` and 139 others;
- 162 worktree registrations;
- 10 tags;
- 141 remote-tracking refs of `github-review`, which were not refreshed.

The task estimated about 65 unmerged branches. That is the number of unmerged
`work/*` branches. Counting every unmerged branch outside `history/` and
`history-local/` gives 126, and the task's own example groups (`donkeykong-*`,
`seaquest-*`, history snapshots) cover the other 61. This record therefore
classifies all 126 and treats the 76 history refs as one group that is kept.

After the session: 208 local branches (216 − 9 deleted + this record's branch)
and 160 worktree registrations (162 − 1 removed − 2 pruned + this record's
worktree). The ref dump was taken after this record's branch was created. A
second dump of all `refs/heads` and `refs/tags`, taken after deletion, differs
from it only in the nine deleted heads.

## Phase 1: merged branches pruned

Candidates were `git branch --merged main` without `main`, `history/` and
`history-local/`: 13 branches. Each was re-checked with
`git merge-base --is-ancestor <b> main`, and its reflog was read for its creation
date. None of the nine deleted branches had an upstream. Deletion used
`git branch -d` only.

### Deleted

| Branch | Tip (restore with `git branch <name> <sha>`) | Worktree |
|---|---|---|
| `work/dashboard-learner-telemetry-20261022` | `bb3fd4448c24374a721bc503912adf025a50f175` | none |
| `work/dashboard-storage-integration-20261023` | `2969f41286ef43cdf164bd6860cea7204e469864` | none |
| `work/experiment-design-comparison-20261020` | `e42b6aa328121764490136ceb7d999d58082a27c` | none |
| `work/run-storage-inventory-20261019` | `7c164469f9dc005253a342b1b957ff114071eb5d` | none |
| `work/run-storage-migration-20261019` | `dbe5f475c3451f6650fff33d4bc7957241e2965c` | none |
| `work/runtime-dead-code-cleanup` | `17f0461bf6010986f1dd2cb87e6f97224187c1df` | none |
| `work/runtime-recipe-consolidation` | `b2b52ba81f3fba652a30414717c12fe99662410e` | none |
| `work/simple-run-config-20261026` | `af46c937a3f8d904a341081b365a94f47c9f68f5` | none |
| `work/paper-harness-research-20261016` | `86c06deb88b5cafe92303698e40efeffe006664d` | `~/.codex/worktrees/paper-harness-research/…` |

Before that last worktree was removed, three checks were made:

- `git status --porcelain --ignored` was empty, so not even ignored files were present.
- `lsof` showed no process using the path.
- The worktree was removed with `git worktree remove`, without `--force`.

Every deleted tip is an ancestor of `main`, so all of their commits stay
reachable. Three dated records on `main` name deleted branches:

- the `RESULT.md` files of `runtime-dead-code-cleanup-20261106` and `runtime-recipe-consolidation-20261106`;
- `scaffold-porting-matrix-20261019/RECENT.md`.

Each of these records also gives the commit, so the records were left unchanged.

### Skipped

| Branch | Reason |
|---|---|
| `work/custom-harness-20261115`, `work/link-check-20261115` | Created on 15 November (per reflog); excluded by the task. |
| `work/redesign-core-20261111` | Merged (PR #8) and porcelain-clean. However, its worktree `~/.codex/worktrees/recipe-simplification/…` is the working directory of live `claude` and shell processes, and it holds `.claude/scheduled_tasks.lock` from today. Delete it after that session ends. |
| `work/harness-open-points-audit-20261014` | Merged and porcelain-clean. Its worktree `.local/harness-open-points-audit-20261014` holds 17 MB of ignored files that `git worktree remove` deletes without warning: `.local/tmp/pdfs/`, which contains downloaded papers and extracted table images (Agent57, Muesli, EfficientZero, Go-Explore). Its other ignored directory, `o13-return-actual-analysis-20261016/outputs/`, is byte-identical to blobs in `e7f66048` on `work/harness-research-20261014`, so that directory is not unique. **User decision:** keep or move the PDFs, then delete the branch. |
| 7 merged `history/…` refs | Never touched. |

`git worktree prune` removed two registrations whose directories no longer
existed: `/private/tmp/jaxatari-runtime-packaging-20261023` and
`/private/tmp/jaxatari-sqlite-archive-20261022`. Their branches are unmerged and
were kept; see G6.

One side effect: the squash probe (below) creates temporary commit objects with
`git commit-tree`. No ref points to them, and `git gc` removes them.

## Phase 2: method

Every unmerged branch was measured by script (`triage.py`) without writing to
the index of any live worktree (`git --no-optional-locks`). For each branch:

- **Tip and lineage:** tip SHA and date, creation date from the reflog, ahead and behind counts against `main`, and the other heads and tags that contain the tip.
- **Patch equivalence:** `git cherry main <b>`, giving the number of patches not on main (+) and already on main (−).
- **Squash probe:** a synthetic commit with the branch tree on top of the merge base, checked with `git cherry`. "On main" means that the whole branch diff exists on `main` as one patch.
- **No-op merge:** `git merge-tree --write-tree main <b>` compared with `main^{tree}`. No branch was a no-op merge.
- **Same-tip refs:** whether a `history/` ref, a remote-tracking ref or a tag has the same tip.
- **Worktree:** path, and whether it is dirty.
- **Recorded commits:** every 40-hex string in tracked `json`, `jsonl`, `md`, `txt`, `py`, `yaml` and `toml` files on `main`, plus the source fields of `.runs/index.json` and `.local/jaxatari/run-registry.json`, both read only. The strings were resolved against the object store.
  - 672 of them resolve to commits.
  - 276 of these commits are reachable only through unmerged non-history branches.
  - 103 are reachable from nothing.
  - The appendix column "Recorded commits (via / only via)" counts, per branch, how many of the 276 the branch reaches, and how many it alone reaches.
  - A branch with a non-zero count cannot be deleted without making a cited SHA unreachable.

`triage.py` produced the base fields of `rows.json`. The citation scan ran as a
shell pipeline (`git grep` → `git cat-file --batch-check` →
`git rev-list`/`for-each-ref --contains`), and its counts were added to
`rows.json` as `recorded_reach` and `recorded_unique`. A file-content comparison
was added as `am_files` and `am_differ_main`. It counts the files a branch adds
or modifies and how many of them differ on `main` today. The comparison is used
only where noted, because later edits on `main` make it strict.

The appendix gives two labels per branch:

- **Class** says whether the branch must be retained, and why:
  - HISTORICAL: cited provenance or an alias of a history ref;
  - SUPERSEDED: patch-equivalent to `main`;
  - UNFINISHED;
  - OPEN;
  - REVIEWED.
- **Work state** says whether the work finished and whether its capability is
  on `main`. Its sources:
  - the item statuses in the harness program's `status.json`;
  - the status column of `scaffold-porting-matrix-20261019/RECENT.md`;
  - the list of gaps on `main` in `runtime-source-compatibility-20261107/RESULT.md`;
  - `PROJECT_STATE.md`;
  - a name check of `src/` on `main`.

  "Not established" means that no record settles the question. Review state
  comes only from records. One branch has a review record (G8).

Quotations from German records are translated and marked "(translated)".

## Why there are so many branches and worktrees

The 160 worktrees come from five mechanisms:

| Location | Count | What produced it |
|---|---|---|
| `.local/jaxatari/sources/<sha>` (detached) | 45 | Immutable run-source snapshots, one per source commit used by runs ([RUN_STORAGE.md](../../../docs/RUN_STORAGE.md)). They are not branches and are out of scope here. Run records cite these paths. |
| `.local/jaxatari/worktrees/<name>` | 35 | September to early October practice: one branch and one worktree per scaffold version, game and run variant. The run index and registry cite files under these paths more than 2,000 times (fields `path`, `metadata_path`, `source`, …). |
| `.local/<task>` | 60 | Mainly the 14–20 October programs: a coordinator dispatched one branch and worktree per task. The harness program's `status.json` names 34 such branches for 27 items O01–O27; other branches came from follow-up tasks. Six of the 60 are older G1 worktrees. |
| `~/dev/_atari_foundry_worktrees/` | 15 | Today's scheduler: one worktree per dispatched worker task (12), plus three older G1 branches checked out there. |
| `~/.codex/worktrees/`, main checkout | 5 | Codex task worktrees and `main`. |

Three reasons make the branch count larger than the amount of distinct work:

1. **Double naming on 8 and 13 October.** The 99 branch tips of 8 October were
   copied to `history/2026-10-08/<name>` ([archive/README.md](../../../archive/README.md)).
   On 13 October the original names were published as well. The 56 G1 branches
   are therefore second names for identical tips, and they also exist as
   `github-review/<same name>`.
2. **Source pinning.** A reservation, run config or evaluation records the exact
   source commit that ran. Each method or study variant was committed on its own
   branch so that it could be pinned. The branch was never meant to merge.
   Records and evidence were imported into `main` instead. Some of the code was
   later re-implemented on `main`, but not all of it (see G3–G5).
3. **Stacking.** Program branches are built on each other. For example,
   `work/harness-foundation-20261015` is contained in 30 other branches and
   `work/paper-feedback-core-20261016` in 10. Many names point into one lineage.

## Groups

The appendix gives every branch with its measurements. Recommendations below
are proposals. Deleting an unmerged branch needs `git branch -D` and is the
user's decision. Precedent for archiving exists: the annotated tags
`archive/2026-10-23/<branch>` record "Archive completed development branch …
before branch cleanup".

### G1. Legacy run and scaffold branches (56): HISTORICAL, redundant name

- **What:** run, scaffold, baseline and per-game branches from 30 August to 7
  October (`run/*`, `source/seaquest-framework/*`, `jaxatari-scaffold-*`,
  `jaxatari-baseline-*`, `mspacman-*`, `frostbite-*`, `donkeykong-*`,
  `kingkong-*`, `ocatari-*`, `opencode-*`, `seaquest-v4.1.2`, `seaquest-v4.1.4`,
  and seven others).
- **Evidence:** for all 56, the tip equals both
  `history/2026-10-08/<same name>` and `github-review/<same name>`, the latter
  as last fetched. The five `source/seaquest-framework/*` tips also equal tags.
  `git cherry` shows their own patches are not on `main`; 12 early commits are
  shared through patch equivalence. No commit cited by records depends on these
  names, because the history refs reach all of them.
- **Code and documents that use the names:**

  | File | Use | Effect if the name is dropped |
  |---|---|---|
  | [CONTRIBUTING.md](../../../CONTRIBUTING.md) | `research/reproducible-discovery-2026-09-07:research/discovery/OPERATIONS.md` as a Git revision path | Breaks; repoint to the `history/2026-10-08/` name. |
  | [implementations/README.md](../../../implementations/README.md), `implementations/baseline-a32/README.md`, `implementations/jaxatari-v412-20m/README.md` | `name@sha` labels | Cosmetic; the SHA still resolves. |
  | `tools/prepare_results.py`, `configs/scaffolds/bindings/game-profile-bindings-20261019.json` | Names as labels in output or config | None; Git does not resolve them. |
  | `tools/sync_branches.py` | Compares local refs with the remote and pushes changed ones; never deletes remote refs | None; the remote copies stay. |
- **State:** 40 of the 56 have worktrees: 31 under `.local/jaxatari/worktrees/`,
  6 under `.local/` and 3 under `_atari_foundry_worktrees/`.
  - `mspacman-v5.1` is dirty: 2 staged deletions of
    `research/jaxatari/runs/jaxatari-mspacman-v51-sol-xhigh-20260908-01/COMPARISON_V4.md`
    and `comparison-evidence.json`.
  - `stash@{0}` was made on this branch.
  - Three worktrees hold 48 KB of ignored pool-check and preflight remnants.
- **Recommendation:** drop the 56 aliases. Nothing is lost, because the
  history ref and the remote hold the same commit. Do it in this order:
  1. Repoint `CONTRIBUTING.md`.
  2. For each of the 40 worktrees, run `git -C <wt> switch --detach` instead of
     `git worktree remove`. This keeps the paths that run records cite and leaves
     the files in place.
  3. Delete the names with `git branch -D`.
  4. Decide the dirty `mspacman-v5.1` worktree and its stash separately.

### G2. Seaquest 100M trio (3): HISTORICAL

`seaquest-v4.1.4-100m`, `-100m-restart` and `-continuation` equal their
`history/2026-10-08/` tips plus one commit each from 19 October: "Remove Seaquest
100M run exports at user request". These three commits are cited in
`run-storage-inventory-20261019`. **Recommendation:** an archive tag per branch,
or keep them. The only new content is the removal.

### G3. Harness development program, 14–16 October (38): HISTORICAL

- **Branches:** `work/harness-*` (29), `work/kingkong-*` (7) and
  `work/seaquest-{vertical-shark-repair,quantized-motion}-*` (2).
- **What:** the harness program's branches. Its `status.json` on `main` names
  34 of them under `work_branches` for 27 items O01–O27. It reads
  "complete-under-amended-original-six-closeout" with `current_work` "None"
  (16 October), and records O02 as an unmet original question. The program's
  reports, analyses and diagnostics are on `main`.
- **Code:** never merged, and not patch-equivalent (squash probe negative for
  all 38).
- **Carried to `main`:** for most of the 38, no record settles whether the
  capability exists on `main`; the appendix says "not established". Two cases
  are clear:
  - **Pi backend (4 branches): not on `main`.** `src/jaxatari_harness/backends/`
    has Codex and OpenCode only, and `PROJECT_STATE.md` lists Pi as out of
    scope for now.
  - **Workspace seal and controlled production resume (2 branches): no module
    of either name** exists in `main`'s `src/`. That is a name check, not a
    verification.
- **Why kept:** all 38 reach commits that records on `main` cite (appendix).
  Examples:
  - `051b2502` (O13 outer controller), also the source of the run family
    `journal-operational-loading-gate`;
  - `7252985f` (game checkpoint);
  - `5eef3127` (King Kong alias closure).

  `main`'s live code also depends on one of these commits:
  `src/jaxatari_harness/backends/foundation_codex_context.py` pins
  `SOURCE_COMMIT = "9e4afc04…"`. That commit is reachable only through 19
  branches: 7 in G3 and 12 in G4.
- **Exception:** `work/kingkong-freshness-audit-20261015` is close to superseded.
  68 of the 70 files it adds or changes are identical on `main`. The two
  differences are `PROJECT_STATE.md` and `review_frozen_inputs.py`, which is
  missing from `main`.
- **Recommendation:** archive, then delete the names. Do not plain-delete.
  - A minimal set of tags at the lineage leaves keeps every commit reachable.
  - One tag per branch, as on 23 October, also keeps every name findable.
  - The Pi branches are the user's scope decision: tagging keeps the code but
    not the capability on `main`.

### G4. Paper study, run storage and core consolidation, 16–20 October (13): HISTORICAL, one UNFINISHED

- **Branches:** `work/paper-*` (8), `work/run-storage-*` (3),
  `work/run-automatic-finish-foundation-20261019` and
  `work/jaxatari-core-consolidation-20261019`.
- **What:** the causal-harness paper study. Its `STATUS.md` on `main` reads
  "STOP: alle zugewiesenen Versuche terminal" ("all assigned attempts terminal",
  translated). The porting matrix (`RECENT.md`) maps every branch to its
  features and lists each feature as implemented.
- **Run families pinned to commits on these branches:**
  - `controlled-search-R/S/B` pin `cb583b68`, `3df505d5`, `5987841a` and `8d115e34`;
  - `paper-local-*` pins `cb583b68`;
  - `c67ed5a9`, reachable only from `work/jaxatari-core-consolidation-20261019`, is
    the run source most often cited in the run index (4,871 path references).
- **Carried to `main` (7 November compatibility record, gap 3):**
  - **Only partly carried.** Today's search accepts only arms S and R
    (`search_contracts.py`). The B arm of `paper-feedback-core` and
    `paper-sbr-reservation`, the C4 bridge of `paper-regime-bridge` and the
    300 s/F8 rules are not on `main`.
  - **Carried:** the S/R-K4 path of `paper-independent-revision`,
    `paper-search-storage` and `paper-scaffold-consolidation`, and the
    blind, scalar and trajectory information arms (`capabilities/information.py`).
  - **Core consolidation:** `work/jaxatari-core-consolidation-20261019` reached
    `main` by copy for `src/`. Its `src/` differs from `main@33b228a7`
    (23 October) in 15 files with 6 deleted lines. Other directories were not
    compared.
- **Unfinished:** the matrix describes `work/run-automatic-finish-foundation-20261019`
  (fork guard) as "Primitive implementiert, nicht in produktive Starts
  integriert" ("primitive implemented, not integrated into productive starts",
  translated). No `spawn_fork_guarded` exists on `main`.
- **Recommendation:** as G3, archive-tag first, then delete the names.
  - Several detached source snapshots under `.local/jaxatari/sources/` also pin
    these commits, but a worktree HEAD is not a durable anchor.
  - Whether arm B, the C4 bridge, F8 and the fork guard stay off `main` is the
    user's decision.

### G5. Evaluation and diagnostic runners, 20–27 October (3): HISTORICAL

| Branch | Pinned by | Work state |
|---|---|---|
| `eval/frozen-noop-20261020` | `runner_commit` `51727f8a` in `studies/experiment-design-v1/analyses/startup-noops-20261020/RESERVATION.json` | Done. Results are on `main`; the runner `tools/evaluate_frozen_noops.py` is not. |
| `work/kangaroo-mod-transfer-20261027` | `57b56171`, `a539784a` and `7864612c` in the Kangaroo transfer records | Done. The intervention adapter is not on `main` (7 November record, gap 6). |
| `work/frostbite-mspacman-mod-transfer-20261027` | `1f115357` in `evaluations/frostbite-mspacman-mod-transfer-20261027/` | Stopped after 8 of 9 cells (`PROJECT_STATE.md`). Adapter not on `main`. |

Each pinning commit is reachable only from its own branch. The
`frostbite-mspacman-mod-transfer` worktree is in
`~/.codex/worktrees/kangaroo-mod-transfer/`. **Recommendation:** archive tag,
then delete the name. Re-running these evaluations needs these runners or a port
of them.

### G6. Patch-equivalent to main (2): SUPERSEDED

- `work/runtime-packaging-20261023`: `git cherry` 0 + / 2 −.
- `work/sqlite-archive-20261022`: 0 + / 1 −, and the squash probe is on `main`.

Their worktrees in `/private/tmp` were gone, and the registrations were pruned
today. `426119a3`, the runtime-packaging tip, is cited by
`coordination/runtime-packaging-20261023/RESULT.md`. **Recommendation:** delete
`work/sqlite-archive-20261022`. Tag `work/runtime-packaging-20261023` first so
that the cited SHA stays reachable, then delete it.

### G7. Publication design exploration (1): UNFINISHED

`publication/supervisor-review-20261008` adds two commits of 13 October on top of
`history/2026-10-13/pre-consolidation/publication/supervisor-review-20261008`,
which is on `main`: "Prototype a paper spread …" and "Explore a bolder paper
identity …". The tip `27effc9f` appears only in two inventory or matrix files.
No record treats it as a result. **Recommendation:** the user decides whether
the design direction matters. If it does not, archive-tag and delete.

### G8. Dispatched today (10): OPEN, one REVIEWED

`work/residue-cleanup-20261115` is **reviewed and ready to merge**.
`work/review-residue-20261115` is the review: its record
`analyses/review-residue-cleanup-20261115.md` gives the verdict "Merge. No fix
is required" at `a23c5634`, which was the tip when measured. The other eight
branches are single-record proposals or inventories awaiting review:

- `docs-code-mismatch`
- `docs-language-inventory`
- `mod-transfer-note`
- `plan-learner-docs`
- `project-state-proposal`
- `rename-inventory`
- `results-inventory`
- `study-roadmap`

The `study-roadmap` worktree is dirty (1 file). None of these were touched.
Merging is the user's.

### History refs (76): HISTORICAL, kept

Of the 73 `history/` and 3 `history-local/` refs, 7 are ancestors of `main`.
All are left unchanged by rule. Each of the 73 `history/` refs has a
remote-tracking ref of the same name. None of the 3 `history-local/` refs has
one.

## Findings outside the branch count

These predate this session and were not changed.

1. **39 of the 99 history refs of 8 October no longer exist.**
   [archive/README.md](../../../archive/README.md) still says all 99 tips are
   preserved as `history/2026-10-08/<branch>`, but 62 remain. The 39 missing
   refs are listed with tips in `missing-history-refs.txt`.
   - **34 were removed together with their manifest entries.** On 29 October,
     commits `320184d4` ("Remove superseded scaffolds to reduce the maintained
     research surface") and `7592634e` ("Remove superseded run evidence while
     preserving game support") deleted their entries from
     `archive/branches.json` and `archive/history-20261012.json`. The commit
     messages do not mention deleting the refs.
   - **Five are still listed in the manifests:** `jaxatari-frostbite`,
     `jaxatari-kangaroo`, `jaxatari-kangaroo-sol-high`, `jaxatari-pong` and
     `mspacman-v3.0.1`.
   - **29 of the 39 tips (28 distinct commits) are unreachable.** The other 10
     are still contained in a kept ref. `2d92b6d8` (`mspacman-v3.0.1`) survives
     only in the `HEAD` reflog. `stash@{1}` was made on that branch.
   - No remote-tracking ref of any of the 39 exists. Whether GitHub still has
     them was not checked.
2. **103 cited commits are unreachable.** They are listed in
   `unreachable-recorded-commits.txt`: 2 are from August, 81 from September and
   20 from October. The latest committer date is 14 October.
   - 89 of the 103 are ancestors of the 28 unreachable missing-history tips.
   - The other 14 descend from five tips: four "Preserve … working state"
     snapshot commits (8, 12, 13 and 13 October) and one video commit (14
     October).
   - Across the 103 there are 27 independent tips (`git merge-base --independent`).
     One ref per tip is enough to anchor all of them.
   - The commits are cited in `coordination/` (43), `paper/` (36),
     `local-ledger-snapshot-20261013.json` (12) and elsewhere.
   - Unreachable objects older than two weeks are eligible for pruning. Any
     `git gc` or `git maintenance` run could delete them. The manifest entries
     were removed 17 days ago; when the refs themselves were deleted is not
     recorded.
   - Today's deletions did not contribute. All nine deleted tips are ancestors
     of `main`. The earliest deleted branch was created on 16 October, after the
     latest of the 103 commits.
3. **Every non-alias branch but one is a provenance anchor.** Of the 60
   non-alias branches from before today (G2–G7), 59 reach cited commits. The
   exception is `work/sqlite-archive-20261022`. Plain deletion of the 59 would
   make cited SHAs unreachable, including the `SOURCE_COMMIT` that `main`'s
   live code pins. This is why the recommendations say "tag, then delete".

## What the user can act on

| Priority | Item | Branches or refs | Proposed action | Needs |
|---|---|---|---|---|
| 1 | Unreachable cited commits | 27 independent tips (103 commits) | No `git gc`, `git prune` or `git maintenance` until anchored. Then restore the five refs still listed in the manifest at their recorded tips, and anchor the other tips with one ref each (or one bundle). | user: refs/tags |
| 2 | Missing history refs | 39 | Decide whether the 34 removed on 29 October were meant to go. Correct the "99 preserved" sentence in `archive/README.md` accordingly. | user |
| 3 | Capabilities not on `main` | Pi (4), search arm B / C4 / F8 (3), intervention adapters (2), fork guard (1), workspace seal and production resume (2, name check only) | Decide whether archiving without porting is acceptable. It is a scope decision. | user |
| 4 | G1 aliases | 56 | Repoint `CONTRIBUTING.md`, detach the 40 worktrees, then `git branch -D` | user approval |
| 5 | G3, G4, G5 and G2 | 57 | Annotated tag `archive/2026-11-15/<name>` per branch, then delete the names | user approval |
| 6 | G6 | 2 | Delete `sqlite-archive`; tag, then delete `runtime-packaging` | user approval |
| 7 | G7 | 1 | Keep, or tag and delete | user |
| 8 | G8 | 10 | Merge `residue-cleanup` (reviewed); review the other 8 | user merge |
| 9 | Phase 1 skips | 2 | `git branch -d redesign-core` after its session ends; `harness-open-points-audit` after the PDFs are moved | user: PDFs |
| — | History refs | 76 | Keep | none |

If all proposals are accepted, branches outside `history/` and `history-local/`
go from 132 to about 14: `main` and today's work.

- **One tag per branch:** about 60 annotated archive tags (G2–G7) hold the
  rest, and every name stays findable.
- **Leaves only:** 41 tags, one per lineage leaf (a branch no other branch
  contains), still keep every commit reachable, but some names are lost.

Tags have no worktrees and do not show up in `git branch`.

## Limits

- "Not on `main`" for Pi, arm B, C4, F8, the intervention adapters and the fork
  guard comes from records and `src/` checks. "No module of that name" is a name
  check only. For the remaining G3 branches, whether the capability is on
  `main` is not established.
- Review state is only what records say. Git cannot show review.
- Remote state is as last fetched. The GitHub repository was not queried. To
  check, run:
  `git ls-remote github-review 'refs/heads/history/*'`.
- The citation scan covers tracked text files on `main` plus two run catalogs.
  Citations elsewhere were not scanned, so the counts are lower bounds. This
  includes the dashboard repository, the per-run files under `.runs/` and other
  branches' records.
- `history/` refs were audited only against the 8 October list
  (`archive/branches.json` at `fee7a134`) and the current manifests.

## Appendix: every unmerged branch

Columns:

- **Ahead / behind:** commit counts against `main`.
- **`git cherry` + / −:** patches not on `main` and patches already on `main`.
- **Squash probe:** whether the branch's whole diff exists on `main`.
- **Contained in:** the number of other non-history heads and tags whose history
  includes this tip; 0 marks a lineage leaf.
- **Recorded commits:** cited commits reachable through this branch (*via*), and
  cited commits reachable through no other branch (*only via*).

### G1. Legacy run and scaffold branches (aliases of history refs) (56)

| Branch | Tip | Tip date | Ahead / behind main | `git cherry` + / − | Squash probe | Contained in other heads/tags | Recorded commits (via / only via) | Worktree | Class | Work state |
|---|---|---|---|---|---|---|---|---|---|---|
| `analysis/v412-20m-evaluator-20261005` | `604161f5` | 2026-10-08 | 75 / 651 | 63 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/evaluator-analysis-20261005` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `consolidation/canonical-foundry-2026-09-07` | `cb88731c` | 2026-09-07 | 24 / 652 | 24 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/canonical` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `donkeykong-a2-20260928` | `99dd6735` | 2026-09-28 | 51 / 651 | 39 / 12 | not on main | 43 | 0 / 0 | `.local/donkeykong-a2` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `donkeykong-ocatari-v0-20260928` | `4180512d` | 2026-09-28 | 29 / 653 | 29 / 0 | not on main | 0 | 0 / 0 | `.local/donkeykong-ocatari` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `donkeykong-v4-20260928` | `f00d4e95` | 2026-09-28 | 52 / 651 | 40 / 12 | not on main | 0 | 0 / 0 | `.local/donkeykong-v4` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `donkeykong-v412-20260928` | `0cafd392` | 2026-09-28 | 58 / 651 | 46 / 12 | not on main | 0 | 0 / 0 | `.local/donkeykong-v412` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `feat/run-dashboard-20261001` | `5ef21f5e` | 2026-10-05 | 20 / 438 | 20 / 0 | not on main | 0 | 0 / 0 | `.local/run-dashboard` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `frostbite-v4` | `a779a5ee` | 2026-09-08 | 49 / 651 | 37 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/frostbite-v4` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `frostbite-v4.1.2` | `fd49d475` | 2026-09-15 | 58 / 651 | 46 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/frostbite-v4.1.2` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `frostbite-v4.1.4` | `6c79d7f4` | 2026-09-16 | 61 / 651 | 49 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/frostbite-v4.1.4` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari` | `8f3d70f3` | 2026-09-07 | 36 / 651 | 24 / 12 | not on main | 0 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari-baseline-A2` | `ae47b81d` | 2026-09-24 | 50 / 651 | 38 / 12 | not on main | 47 | 0 / 0 | `.local/jaxatari/worktrees/jaxatari-baseline-A2` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari-baseline-A3` | `09843443` | 2026-10-05 | 53 / 651 | 41 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/jaxatari-baseline-A3` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari-baseline-A3.1` | `45a5d440` | 2026-10-05 | 56 / 651 | 44 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/jaxatari-baseline-A3.1` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari-baseline-A3.2` | `5bf7f669` | 2026-10-06 | 56 / 651 | 44 / 12 | not on main | 40 | 0 / 0 | `.local/jaxatari/worktrees/jaxatari-baseline-A3.2` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari-scaffold-v4` | `98577979` | 2026-09-08 | 43 / 651 | 31 / 12 | not on main | 88 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari-scaffold-v4.1.2` | `8076d878` | 2026-10-05 | 58 / 651 | 46 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/jaxatari-scaffold-v4.1.2` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari-scaffold-v4.1.2-20M` | `046f7cd9` | 2026-10-05 | 66 / 651 | 54 / 12 | not on main | 8 | 0 / 0 | `.local/jaxatari/worktrees/jaxatari-scaffold-v4.1.2-20M` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari-scaffold-v4.1.4` | `523a1016` | 2026-10-05 | 64 / 651 | 52 / 12 | not on main | 1 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari-scaffold-v5.1` | `c98f62d4` | 2026-09-08 | 46 / 651 | 34 / 12 | not on main | 4 | 0 / 0 | `.local/jaxatari/worktrees/jaxatari-scaffold-v5.1` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari-scaffold-v5.1.2` | `ba74edb9` | 2026-09-08 | 47 / 651 | 35 / 12 | not on main | 1 | 0 / 0 | `.local/jaxatari/worktrees/jaxatari-scaffold-v5.1.2` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `jaxatari-scaffold-v5.2` | `6b164317` | 2026-09-08 | 47 / 651 | 35 / 12 | not on main | 1 | 0 / 0 | `.local/jaxatari/worktrees/jaxatari-scaffold-v5.2` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `kangaroo-v5.1` | `17e1e95d` | 2026-09-08 | 50 / 651 | 38 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/kangaroo-v5.1` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `kingkong-v4` | `bf18096a` | 2026-09-24 | 51 / 651 | 39 / 12 | not on main | 1 | 0 / 0 | `.local/jaxatari/worktrees/kingkong-v4` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `kingkong-v4.1.2-20261002` | `59d9c152` | 2026-10-02 | 59 / 651 | 47 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/kingkong-v4.1.2-20261002` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `maintenance/jaxatari-system-assets-20260928` | `a5a6f762` | 2026-09-28 | 51 / 651 | 39 / 12 | not on main | 0 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `mspacman-opencode-integrated-20260912` | `9f7292a7` | 2026-09-12 | 48 / 651 | 36 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/mspacman-opencode-integrated-20260912` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `mspacman-opencode-reimagined-20260912` | `73f2f88f` | 2026-09-12 | 48 / 651 | 36 / 12 | not on main | 3 | 0 / 0 | `.local/jaxatari/worktrees/mspacman-opencode-reimagined-20260912` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `mspacman-opencode-v4-20260912` | `5d9ba0db` | 2026-09-12 | 48 / 651 | 36 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/mspacman-opencode-v4-20260912` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `mspacman-v4` | `889495c3` | 2026-09-08 | 49 / 651 | 37 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/mspacman-v4` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `mspacman-v4-replicate-20260911` | `7c0d394b` | 2026-09-11 | 48 / 651 | 36 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/mspacman-v4-replicate-20260911` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `mspacman-v4-sticky-ablation-20260911` | `94313d0a` | 2026-09-11 | 52 / 651 | 40 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/mspacman-v4-sticky-ablation-20260911` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `mspacman-v5.1` | `8856d86b` | 2026-09-09 | 49 / 651 | 37 / 12 | not on main | 1 | 0 / 0 | `.local/jaxatari/worktrees/mspacman-v5.1` (dirty 2) | HISTORICAL (alias) | closed; content held by history ref |
| `mspacman-v5.1.2` | `7fd075c7` | 2026-09-08 | 48 / 651 | 36 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/mspacman-v5.1.2` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `mspacman-v5.2` | `767db3c6` | 2026-09-08 | 48 / 651 | 36 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/mspacman-v5.2` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `ocatari-kingkong-v0-20260928` | `8a4f190e` | 2026-09-28 | 28 / 653 | 28 / 0 | not on main | 1 | 0 / 0 | `.local/ocatari-kingkong-v0` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `ocatari-scaffold-v0` | `0a4aed68` | 2026-09-07 | 25 / 653 | 25 / 0 | not on main | 5 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `ocatari-scaffold-vo-empty` | `f3667456` | 2026-09-07 | 26 / 653 | 26 / 0 | not on main | 4 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `opencode-scaffold-optimization-20260912` | `2722a5b5` | 2026-09-13 | 55 / 651 | 43 / 12 | not on main | 2 | 0 / 0 | `.local/jaxatari/worktrees/opencode-scaffold-optimization-20260912` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `opencode-sol-recovery-20260913` | `e390452d` | 2026-09-13 | 57 / 651 | 45 / 12 | not on main | 1 | 0 / 0 | `.local/jaxatari/worktrees/opencode-sol-recovery-20260913` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `research/reproducible-discovery-2026-09-07` | `e31bc53c` | 2026-09-07 | 20 / 652 | 20 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/discovery` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `run/bankheist/2026-08-30` | `567bb8de` | 2026-08-31 | 18 / 652 | 18 / 0 | not on main | 2 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `run/frostbite/2026-09-07-object-policy` | `68c8591d` | 2026-09-07 | 28 / 653 | 28 / 0 | not on main | 0 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `run/kangaroo/2026-08-30` | `7e179521` | 2026-08-31 | 4 / 652 | 4 / 0 | not on main | 0 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `run/kangaroo/2026-09-07-object-policy` | `aeddc989` | 2026-09-08 | 29 / 653 | 29 / 0 | not on main | 0 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `run/privateeye/2026-08-30` | `d1142b3b` | 2026-08-30 | 5 / 653 | 5 / 0 | not on main | 0 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `seaquest-v4.1.2` | `3582b969` | 2026-09-15 | 64 / 651 | 52 / 12 | not on main | 10 | 0 / 0 | `.local/jaxatari/worktrees/seaquest-v4.1.2` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `seaquest-v4.1.4` | `b0ea1b01` | 2026-09-16 | 61 / 651 | 49 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/seaquest-v4.1.4` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `source/seaquest-framework/main` | `0d95aafc` | 2026-08-31 | 33 / 655 | 31 / 0 | not on main | 3 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `source/seaquest-framework/run/bankheist/2026-08-31` | `73e91739` | 2026-08-31 | 5 / 662 | 5 / 0 | not on main | 5 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `source/seaquest-framework/run/frostbite/2026-08-30` | `877f135d` | 2026-08-30 | 7 / 655 | 7 / 0 | not on main | 5 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `source/seaquest-framework/run/kangaroo/2026-08-31` | `0d95aafc` | 2026-08-31 | 33 / 655 | 31 / 0 | not on main | 3 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `source/seaquest-framework/run/venture/2026-08-31` | `0465f24d` | 2026-08-31 | 7 / 662 | 7 / 0 | not on main | 5 | 0 / 0 | none | HISTORICAL (alias) | closed; content held by history ref |
| `storage-retention-20260914` | `590c506f` | 2026-09-14 | 58 / 651 | 46 / 12 | not on main | 0 | 0 / 0 | `.local/jaxatari/worktrees/storage-retention-20260914` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `v412-20m-three-bindings-20261007` | `67180a1e` | 2026-10-07 | 68 / 651 | 56 / 12 | not on main | 7 | 0 / 0 | `.local/jaxatari/worktrees/v412-20m-three-bindings-20261007` (clean) | HISTORICAL (alias) | closed; content held by history ref |
| `validate/seaquest-planner-2026-09-07` | `3dca8781` | 2026-09-07 | 36 / 655 | 34 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/seaquest-validation` (clean) | HISTORICAL (alias) | closed; content held by history ref |

### G2. Seaquest 100M trio (history tip plus one export-removal commit) (3)

| Branch | Tip | Tip date | Ahead / behind main | `git cherry` + / − | Squash probe | Contained in other heads/tags | Recorded commits (via / only via) | Worktree | Class | Work state |
|---|---|---|---|---|---|---|---|---|---|---|
| `seaquest-v4.1.4-100m` | `0101d872` | 2026-10-19 | 62 / 651 | 50 / 12 | not on main | 0 | 1 / 1 | `.local/jaxatari/worktrees/seaquest-v4.1.4-100m` (clean) | HISTORICAL | closed; adds export removal only |
| `seaquest-v4.1.4-100m-restart` | `114bc8d3` | 2026-10-19 | 66 / 651 | 54 / 12 | not on main | 0 | 1 / 1 | `.local/jaxatari/worktrees/seaquest-v4.1.4-100m-restart` (clean) | HISTORICAL | closed; adds export removal only |
| `seaquest-v4.1.4-continuation` | `9abc5706` | 2026-10-19 | 65 / 651 | 53 / 12 | not on main | 0 | 1 / 1 | `.local/jaxatari/worktrees/seaquest-v4.1.4-continuation` (clean) | HISTORICAL | closed; adds export removal only |

### G3. Harness development program, 14 to 16 October (38)

| Branch | Tip | Tip date | Ahead / behind main | `git cherry` + / − | Squash probe | Contained in other heads/tags | Recorded commits (via / only via) | Worktree | Class | Work state |
|---|---|---|---|---|---|---|---|---|---|---|
| `work/harness-a2-launcher-20261014` | `9a454a8f` | 2026-10-14 | 52 / 651 | 40 / 12 | not on main | 0 | 2 / 2 | `.local/harness-a2-launcher-20261014` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-capabilities-20261015` | `73a90e5f` | 2026-10-15 | 75 / 651 | 63 / 12 | not on main | 0 | 15 / 4 | `.local/harness-capabilities-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-context-20261014` | `8ed1c87f` | 2026-10-16 | 70 / 651 | 58 / 12 | not on main | 0 | 9 / 7 | `.local/harness-context-20261014` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-controlled-learning-20261015` | `19958a02` | 2026-10-16 | 95 / 651 | 83 / 12 | not on main | 0 | 32 / 12 | `.local/harness-controlled-learning-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-foundation-20261015` | `1d7cc0a4` | 2026-10-15 | 71 / 651 | 59 / 12 | not on main | 30 | 11 / 0 | `.local/harness-foundation-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-foundation-pi-20261016` | `fd486b41` | 2026-10-16 | 73 / 651 | 61 / 12 | not on main | 0 | 13 / 1 | `.local/harness-foundation-pi-20261016` (clean) | HISTORICAL | done; Pi backend not on main (out of scope) |
| `work/harness-foundation-pi-conformance-20261016` | `d7b40cd8` | 2026-10-16 | 80 / 651 | 68 / 12 | not on main | 0 | 18 / 6 | `.local/harness-foundation-pi-conformance-20261016` (clean) | HISTORICAL | done; Pi backend not on main (out of scope) |
| `work/harness-game-checkpoint-20261016` | `7252985f` | 2026-10-16 | 86 / 651 | 74 / 12 | not on main | 0 | 25 / 6 | `.local/harness-game-checkpoint-20261016` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-journal-completion-20261016` | `898ed748` | 2026-10-16 | 86 / 651 | 74 / 12 | not on main | 12 | 22 / 0 | `.local/harness-journal-contract-20261016` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-journal-contract-20261016` | `edb8e4fb` | 2026-10-16 | 80 / 651 | 68 / 12 | not on main | 14 | 18 / 0 | none | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-natural-closure-20261015` | `1c14c368` | 2026-10-15 | 80 / 651 | 68 / 12 | not on main | 1 | 14 / 0 | `.local/harness-natural-closure-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-o13-outer-20261016` | `051b2502` | 2026-10-16 | 79 / 651 | 67 / 12 | not on main | 0 | 10 / 6 | `.local/harness-o13-outer-20261016` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-o13-return-20261016` | `d95bf311` | 2026-10-16 | 82 / 651 | 70 / 12 | not on main | 0 | 13 / 9 | `.local/harness-o13-return-20261016` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-o14-qualification-20261015` | `b50f5097` | 2026-10-15 | 75 / 651 | 63 / 12 | not on main | 0 | 14 / 6 | `.local/harness-o14-qualification-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-o20-foundation-20261016` | `a03f3cf7` | 2026-10-16 | 88 / 651 | 76 / 12 | not on main | 0 | 24 / 4 | `.local/harness-o20-foundation-20261016` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-operations-20261014` | `fdbf5610` | 2026-10-15 | 80 / 651 | 68 / 12 | not on main | 0 | 4 / 4 | `.local/harness-operations-20261014` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-pi-adapter-20261014` | `7b4f7a75` | 2026-10-15 | 78 / 651 | 66 / 12 | not on main | 1 | 2 / 0 | `.local/harness-pi-adapter-20261014` (clean) | HISTORICAL | done; Pi backend not on main (out of scope) |
| `work/harness-pi-events-20261015` | `87e8df50` | 2026-10-15 | 84 / 651 | 72 / 12 | not on main | 0 | 8 / 6 | `.local/harness-pi-events-20261015` (clean) | HISTORICAL | done; Pi backend not on main (out of scope) |
| `work/harness-pong-binding-20261016` | `298ba9ae` | 2026-10-16 | 89 / 651 | 76 / 13 | not on main | 0 | 26 / 12 | `.local/harness-pong-binding-20261016` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-pong-contract-20261016` | `9771b646` | 2026-10-16 | 78 / 651 | 66 / 12 | not on main | 0 | 16 / 2 | `.local/harness-pong-contract-20261016` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-production-resume-20261015` | `e90acd90` | 2026-10-15 | 88 / 651 | 76 / 12 | not on main | 0 | 21 / 7 | `.local/harness-production-resume-20261015` (clean) | HISTORICAL | done; no module of that name on main |
| `work/harness-recovery-integration-20261014` | `35d043b0` | 2026-10-15 | 68 / 651 | 56 / 12 | not on main | 36 | 8 / 0 | `.local/harness-recovery-integration-20261014` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-research-20261014` | `8f9ccfb0` | 2026-10-16 | 58 / 326 | 53 / 5 | not on main | 0 | 48 / 48 | `.local/harness-research-20261014` (clean) | HISTORICAL | done; journal pilot closed, O02 left unmet |
| `work/harness-scoring-20261015` | `0e7c8b3a` | 2026-10-15 | 61 / 651 | 49 / 12 | not on main | 0 | 3 / 1 | `.local/harness-scoring-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-session-recovery-20261014` | `c75ee1fb` | 2026-10-14 | 62 / 651 | 50 / 12 | not on main | 37 | 3 / 0 | `.local/harness-session-recovery-20261014` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-storage-a32-20261015` | `4827d46c` | 2026-10-15 | 70 / 651 | 58 / 12 | not on main | 34 | 10 / 0 | `.local/harness-storage-a32-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-telemetry-20261015` | `5540c491` | 2026-10-15 | 75 / 651 | 63 / 12 | not on main | 0 | 15 / 5 | `.local/harness-telemetry-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-telemetry-foundation-20261015` | `02de758a` | 2026-10-15 | 75 / 651 | 63 / 12 | not on main | 0 | 15 / 1 | `.local/harness-telemetry-foundation-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/harness-workspace-seal-20261016` | `703d4d24` | 2026-10-16 | 86 / 651 | 74 / 12 | not on main | 0 | 25 / 5 | `.local/harness-workspace-seal-20261016` (clean) | HISTORICAL | done; no module of that name on main |
| `work/kingkong-alias-closure-20261015` | `5eef3127` | 2026-10-15 | 75 / 651 | 63 / 12 | not on main | 0 | 15 / 2 | `.local/kingkong-alias-closure-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/kingkong-followup-errors-20261016` | `ee0c6c8a` | 2026-10-16 | 88 / 651 | 76 / 12 | not on main | 0 | 26 / 4 | `.local/kingkong-followup-errors-20261016` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/kingkong-followup-root-20261016` | `ba34e166` | 2026-10-16 | 84 / 651 | 72 / 12 | not on main | 0 | 23 / 1 | `.local/kingkong-followup-root-20261016` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/kingkong-freshness-audit-20261015` | `edfc4663` | 2026-10-16 | 16 / 296 | 16 / 0 | not on main | 0 | 13 / 13 | `.local/harness-kingkong-freshness-20261015` (clean) | HISTORICAL (68/70 files on main) | done; 68/70 files on main |
| `work/kingkong-policy-followup-20261016` | `37e3bc79` | 2026-10-16 | 86 / 651 | 74 / 12 | not on main | 0 | 23 / 3 | `.local/kingkong-policy-followup-20261016` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/kingkong-root-driver-20261015` | `87585956` | 2026-10-15 | 80 / 651 | 68 / 12 | not on main | 3 | 20 / 0 | `.local/kingkong-root-driver-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/kingkong-variation-20261015` | `d57e45f9` | 2026-10-15 | 74 / 651 | 62 / 12 | not on main | 4 | 14 / 0 | `.local/kingkong-variation-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/seaquest-quantized-motion-20261015` | `2156b921` | 2026-10-15 | 74 / 651 | 62 / 12 | not on main | 0 | 5 / 4 | `.local/seaquest-quantized-motion-20261015` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |
| `work/seaquest-vertical-shark-repair-20261014` | `40786dfb` | 2026-10-15 | 70 / 651 | 58 / 12 | not on main | 3 | 1 / 0 | `.local/seaquest-vertical-shark-repair-20261014` (clean) | HISTORICAL | done; program closed 16 Oct; code on main not established |

### G4. Paper study, run storage and core consolidation, 16 to 20 October (13)

| Branch | Tip | Tip date | Ahead / behind main | `git cherry` + / − | Squash probe | Contained in other heads/tags | Recorded commits (via / only via) | Worktree | Class | Work state |
|---|---|---|---|---|---|---|---|---|---|---|
| `work/jaxatari-core-consolidation-20261019` | `ee4e6b10` | 2026-10-20 | 127 / 651 | 115 / 12 | not on main | 0 | 42 / 2 | `.local/jaxatari-core-consolidation-20261019` (clean) | HISTORICAL (content on main by copy) | done; src/ on main by copy (at 33b228a7) |
| `work/paper-blind-scalar-20261018` | `441b6743` | 2026-10-18 | 105 / 651 | 93 / 12 | not on main | 1 | 38 / 0 | `.local/paper-blind-scalar-20261018` (clean) | HISTORICAL | done (study stopped); info arms on main, C4 base not |
| `work/paper-feedback-core-20261016` | `cb583b68` | 2026-10-17 | 101 / 651 | 89 / 12 | not on main | 10 | 35 / 0 | `.local/paper-feedback-core-20261016` (clean) | HISTORICAL | done (study stopped); search arm B not on main |
| `work/paper-independent-revision-20261018` | `5987841a` | 2026-10-18 | 103 / 651 | 91 / 12 | not on main | 5 | 36 / 0 | `.local/paper-independent-revision-20261018` (clean) | HISTORICAL | done (study stopped); S/R-K4 on main |
| `work/paper-info-ablation-20261018` | `73f652fe` | 2026-10-18 | 104 / 651 | 92 / 12 | not on main | 2 | 37 / 0 | `.local/paper-info-ablation-20261018` (clean) | HISTORICAL | done (study stopped); info arms on main, C4 base not |
| `work/paper-regime-bridge-20261017` | `8d115e34` | 2026-10-17 | 102 / 651 | 90 / 12 | not on main | 3 | 36 / 0 | `.local/paper-regime-bridge-20261017` (clean) | HISTORICAL | done (study stopped); C4 bridge not on main |
| `work/paper-sbr-reservation-20261017` | `c0739933` | 2026-10-17 | 100 / 651 | 88 / 12 | not on main | 0 | 35 / 2 | `.local/paper-sbr-reservation-20261017` (clean) | HISTORICAL | done (study stopped); search arm B not on main |
| `work/paper-scaffold-consolidation-20261019` | `393103ab` | 2026-10-19 | 109 / 651 | 97 / 12 | not on main | 1 | 40 / 0 | `.local/paper-scaffold-consolidation-20261019` (clean) | HISTORICAL | done; S/R-K4 profiles on main |
| `work/paper-search-storage-20261019` | `3df505d5` | 2026-10-19 | 104 / 651 | 92 / 12 | not on main | 4 | 37 / 0 | `.local/paper-search-storage-20261019` (clean) | HISTORICAL | done (study stopped); S/R-K4 on main |
| `work/run-automatic-finish-foundation-20261019` | `6dfa3afb` | 2026-10-19 | 109 / 651 | 97 / 12 | not on main | 0 | 40 / 1 | `.local/run-automatic-finish-20261019` (clean) | HISTORICAL (unintegrated prototype) | UNFINISHED: fork guard not integrated, not on main |
| `work/run-storage-foundation-20261019` | `b45e7ffe` | 2026-10-19 | 108 / 651 | 96 / 12 | not on main | 3 | 39 / 0 | `.local/run-storage-foundation-20261019` (clean) | HISTORICAL | done; storage successor (matrix: implemented) |
| `work/run-storage-information-20261019` | `9269083b` | 2026-10-19 | 109 / 651 | 97 / 12 | not on main | 0 | 40 / 2 | `.local/run-storage-information-20261019` (clean) | HISTORICAL | done; info arms on main, C4 base not |
| `work/run-storage-standard-20261019` | `62443a57` | 2026-10-19 | 69 / 651 | 57 / 12 | not on main | 0 | 2 / 2 | `.local/run-storage-standard-20261019` (clean) | HISTORICAL | done; storage successor (matrix: implemented) |

### G5. Evaluation and diagnostic runners, 20 to 27 October (3)

| Branch | Tip | Tip date | Ahead / behind main | `git cherry` + / − | Squash probe | Contained in other heads/tags | Recorded commits (via / only via) | Worktree | Class | Work state |
|---|---|---|---|---|---|---|---|---|---|---|
| `eval/frozen-noop-20261020` | `51727f8a` | 2026-10-20 | 1 / 111 | 1 / 0 | not on main | 0 | 1 / 1 | `.local/noop-eval-20261020` (clean) | HISTORICAL | done; results on main, runner not on main |
| `work/frostbite-mspacman-mod-transfer-20261027` | `1f115357` | 2026-10-27 | 1 / 61 | 1 / 0 | not on main | 0 | 1 / 1 | `~/.codex/worktrees/kangaroo-mod-transfer/atari_policy_foundry_mirror` (clean) | HISTORICAL | stopped (8 of 9 cells); adapter not on main |
| `work/kangaroo-mod-transfer-20261027` | `a11c4cc6` | 2026-10-27 | 5 / 68 | 5 / 0 | not on main | 0 | 3 / 3 | none | HISTORICAL | done; intervention adapter not on main |

### G6. Patch-equivalent to main (2)

| Branch | Tip | Tip date | Ahead / behind main | `git cherry` + / − | Squash probe | Contained in other heads/tags | Recorded commits (via / only via) | Worktree | Class | Work state |
|---|---|---|---|---|---|---|---|---|---|---|
| `work/runtime-packaging-20261023` | `426119a3` | 2026-10-23 | 2 / 82 | 0 / 2 | not on main | 0 | 1 / 1 | none | SUPERSEDED (patch-equivalent) | done; patches on main |
| `work/sqlite-archive-20261022` | `acd46c73` | 2026-10-22 | 1 / 92 | 0 / 1 | on main | 0 | 0 / 0 | none | SUPERSEDED (patch-equivalent) | done; patches on main |

### G7. Publication design exploration (1)

| Branch | Tip | Tip date | Ahead / behind main | `git cherry` + / − | Squash probe | Contained in other heads/tags | Recorded commits (via / only via) | Worktree | Class | Work state |
|---|---|---|---|---|---|---|---|---|---|---|
| `publication/supervisor-review-20261008` | `27effc9f` | 2026-10-13 | 2 / 355 | 2 / 0 | not on main | 0 | 1 / 1 | `.local/publication-review-20261008` (clean) | UNFINISHED (abandoned exploration) | UNFINISHED exploration |

### G8. Dispatched today (15 November), in flight (10)

| Branch | Tip | Tip date | Ahead / behind main | `git cherry` + / − | Squash probe | Contained in other heads/tags | Recorded commits (via / only via) | Worktree | Class | Work state |
|---|---|---|---|---|---|---|---|---|---|---|
| `work/docs-code-mismatch-20261115` | `544b21ff` | 2026-11-15 | 2 / 0 | 2 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/docs-code-mismatch` (clean) | OPEN for review | open |
| `work/docs-language-inventory-20261115` | `bf3f0d48` | 2026-11-15 | 1 / 0 | 1 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/docs-language-inventory` (clean) | OPEN for review | open |
| `work/mod-transfer-note-20261115` | `c71b0562` | 2026-11-15 | 1 / 0 | 1 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/mod-transfer-note` (clean) | OPEN for review | open |
| `work/plan-learner-docs-20261115` | `5c0317a3` | 2026-11-15 | 3 / 0 | 3 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/plan-learner-docs` (clean) | OPEN for review | open |
| `work/project-state-proposal-20261115` | `e3a0e501` | 2026-11-15 | 1 / 0 | 1 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/project-state-proposal` (clean) | OPEN for review | open |
| `work/rename-inventory-20261115` | `eab52506` | 2026-11-15 | 1 / 0 | 1 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/rename-inventory` (clean) | OPEN for review | open |
| `work/residue-cleanup-20261115` | `a23c5634` | 2026-11-15 | 5 / 0 | 5 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/residue-cleanup` (clean) | REVIEWED, ready to merge | reviewed: merge |
| `work/results-inventory-20261115` | `997e7aab` | 2026-11-15 | 1 / 0 | 1 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/results-inventory` (clean) | OPEN for review | open |
| `work/review-residue-20261115` | `46ac6bc3` | 2026-11-15 | 1 / 0 | 1 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/review-residue` (clean) | OPEN for review | open |
| `work/study-roadmap-20261115` | `cadd0882` | 2026-11-15 | 1 / 0 | 1 / 0 | not on main | 0 | 0 / 0 | `~/dev/_atari_foundry_worktrees/study-roadmap` (dirty 1) | OPEN for review | open |

