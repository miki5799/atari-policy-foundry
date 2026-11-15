# Proposal: consolidated PROJECT_STATE.md (15 November 2026)

Dated record. `PROJECT_STATE.md` is not edited by this note; the user decides
whether to adopt the text below. Source: `main` at `23f02191`, checked against the
tree, the shared `.runs/` evidence, the local package store and Git history.
Two branches pending merge change items: `work/residue-cleanup-20261115`
(`PROJECT_STATE.md` residue item narrowed, `09f89ca7`) and
`work/mod-transfer-note-20261115` (`RESULT.md` for the mod-transfer run,
`c71b0562`). Their items are marked "resolved on branch, pending merge"; the
proposed text assumes both merge. Without them, take the alternative wording given
in the rationale.

## Rules applied

AGENTS.md: PROJECT_STATE is working memory, not a log or decision record; it
holds what is in progress, under discussion and open, and briefly where the project
stands. A resolved item is removed and its outcome moves to the docs (present
tense) or a result note. Details belong in docs or a named temporary file.

## Summary of changes

| Item | Disposition |
|---|---|
| Where the project stands, paragraphs 1-3 (framework description, freeze/evaluation, entry points) | Changed: shortened to a pointer, because the content is settled behavior already in `docs/framework/` |
| Where the project stands, pilot and qualification paragraph | Kept (trimmed wording) |
| In progress | Kept ("Nothing"); rollback sentence moved to the status section |
| Open: known limits | Kept |
| Open: documentation language | Kept; evidence pointer added (pending branches) |
| Open: learner design | Kept; evidence pointer added (pending branch) |
| Open: residue | Changed: resolved on branch, pending merge (partly); narrowed text |
| Open: historical runs | Kept |
| Open: mod transfer | Removed on merge of the result note (resolved on branch, pending merge) |
| Open: compute | Kept |
| Open: out of scope | Kept |
| Research direction | Kept |
| Where to look | Kept; one link added |

## Per-item rationale

### Where the project stands, paragraphs 1-3 - changed

The paragraphs describe settled behavior: the five tool offers, shared test job
path, seed panels, backends, defaults, freeze versus evaluation, maintenance
stage, entry points and run-start route. That is long-term memory, which belongs
in `docs/`. Checked:

- `docs/framework/01`-`06` and `README.md` exist (German); `docs/RUN_STORAGE.md`,
  `docs/RUN_CONFIGURATION.md`, `CONTRIBUTING.md` exist.
- Defaults: `DEFAULT_BUDGET = {'frames': 1_000_000, 'seconds': 7200}` in
  `src/jaxatari_harness/configuration.py:14`; the 3.8 GiB requirement is stated in
  `docs/framework/04-ausfuehrung-und-evidenz.md:74`.
- `tools/run.py`, `tools/evaluate.py` (with `--package`) and
  `tools/maintain_runs.py --pending` exist.
- Not re-derived: the behavioral claims about offers, backends and per-run
  maintenance records. They rest on the framework docs and the 14 November
  verification record; this check did not run or read the implementation for them.

Proposal: keep a short status plus pointers and drop the duplicated detail. If the
user prefers to keep the description in PROJECT_STATE, paragraphs 1-3 are accurate
as far as checked and can stay unchanged.

### Pilot and qualification paragraph - kept

- Commits `1a3f035f`, `a8c73450`, `2ef0a050`, `d2b1f44b`, `23f02191` exist on
  `main`; `7592634e` (earlier overview) exists.
- `research/jaxatari/coordination/redesign-live-qualification-20261114/README.md`
  exists and states the same limits (no live run of the audit labels; OpenCode,
  protected Validation, checkpoint offers, external search and maintenance not
  shown).
- `tests/consolidation` holds 23 test functions (counted with `git grep`). The
  qualification record says the 23-test suite was not rerun after the fixture-only
  correction at the time; `d2b1f44b` states the adoption decision rests on
  synthetic evidence. The "23/23 passes at `2ef0a050`" sentence is carried from
  PROJECT_STATE; this check did not rerun the suite, and the proposal keeps the
  number but the user may want to rerun it before the next update. Changed
  wording only: "fresh starts" kept as listed.
- Limit: no commit after `23f02191` on `main` qualifies any listed item, and no
  run was started since; the list is still current.

### In progress - kept

"Nothing" is correct for `main`. Checked: no active process for the framework
(only unrelated desktop processes), no reservation opened after the adoption.
Pending 15 November branches (`residue-cleanup`, `mod-transfer-note`,
`results-inventory`, `rename-inventory`, `docs-language-inventory`,
`plan-learner-docs`, `docs-code-mismatch`, `link-check`) are unmerged maintenance
and not part of main's working picture until merged. The rollback sentence is
operational memory rather than "in progress", so it moves to the status section.
Verified: merge `1a3f035f` exists; package `preset-core-20261114` exists in the
local package store (`.local/jaxatari/preset-core-20261114`) and preserves main at
`e2704cc7`, the pre-adoption commit, per the qualification record. It is a local
store entry, not a Git tag.

### Open: known limits - kept

Each limit is stated in the qualification record (mean-only results, feedback axis
only for policy tests, identical-interpreter evaluation requirement, stderr
warning and sandbox denial with unestablished causes, README lines 54-56). Nothing
resolved it. The dispersion and replicate limit is a scope decision for the first
study, so it stays open.

### Open: documentation language - kept

Still undecided: `docs/framework/` is German and `CONTRIBUTING.md` and the rest are
English. Related evidence on pending branches: `docs-language-inventory-20261115`
(inventory) and `plan-learner-docs-20261115` (plan). Neither decides. After they
merge, the item may point at them; the decision remains the user's.

### Open: learner design - kept

Unresolved. `plan-learner-docs-20261115` (pending) plans the open decisions; no
decision recorded in the framework guide yet.

### Open: residue - changed (resolved on branch, pending merge)

Checked on `main`: `single-file` is still accepted in
`src/jaxatari_harness/policies/policy_process.py:56` and
`policy_bundle.py:129,144`; `learner.context = "foundation"` is a recorded value
in `configuration.py:110-111`, `preparation.py:61,138`; `profile` is still a local
variable in `tools/run.py:59`. On `work/residue-cleanup-20261115`: the worker
accepts only `python-bundle` (`1e203cb3`), unread learner fields are dropped from
the search contract (`dcd12933`), always-true broker guards are deleted
(`22a7d396`), and the item is narrowed (`09f89ca7`) to the `single-file` freeze
path in `policy_bundle.py`, two always-true checks outside the broker, and the two
names. The proposed text uses the branch's narrowed wording, with the added fact
from `rename-inventory-20261115` (pending): `profile` is an internal variable
with no record effect, while `foundation` has one recorded value
(`learner.context`) and one registry key that change recipe and provenance, so
renaming it is a contract decision to raise with the user. Alternative if the
branch is not merged: keep the current item unchanged. Note: the branch edit
touches learner-visible bytes only through the `single-file` path, which it leaves
open as a decision.

### Open: historical runs - kept

Unchanged: the crosswalk exists
(`research/jaxatari/coordination/framework-redesign-20261112/CROSSWALK.jsonl`);
no historical condition was run through the framework.

### Open: Frostbite / Ms. Pac-Man mod transfer - removed on merge

Checked: `.runs/_diagnostics/frostbite-mspacman-mod-transfer-20261027-01` exists
and `queue-status.json` still reads `"state": "running"` (last written
28 October); no such process exists. The item's open task, "a short result note
beside the data", is done on `work/mod-transfer-note-20261115`
(`research/jaxatari/evaluations/frostbite-mspacman-mod-transfer-20261027/RESULT.md`,
`c71b0562`). On merge the outcome lives in that note and the item is removed. The
note does not edit the run directory, so the stale `queue-status.json` stays;
the note records that it is a stale pre-stop snapshot. Alternative if the branch
is not merged: keep the item as is.

### Open: compute - kept

`research/jaxatari/analyses/batched-evaluator-20261027/` and
`external-compute-20261028/` exist. No implementation commit since; execution is
still local.

### Open: out of scope - kept

Scope statements, not facts to check. Sticky actions: `docs/framework/04` still
describes sticky off during the prelude; no change on main.

### Research direction - kept

A direction statement, not tied to a checkable event. Still accurate: no study is
reserved after the adoption.

### Where to look - kept, link added

All targets exist (`docs/EXPLORATORY_LESSONS.md`, `results/README.md`,
`research/jaxatari/studies/`, `analyses/`, `BRANCHES.md`,
`implementations/README.md`, commit `7592634e`). Added after merge: the pending
`results-inventory-20261115` analysis (dated record of result, analysis, study and
evaluation records) as the entry for those directories. `BRANCHES.md` was not
reviewed for staleness.

## Limits of this check

- Behavioral claims in the status section were not re-derived from code; only
  existence, defaults and links were checked.
- Tests, runs and evaluations were not executed.
- Pending branches were read via `git diff main...<branch>`; their contents may
  change before merge.
- `.runs/` was inspected read-only in the main checkout.

## Proposed text (assumes both branches merge)

```markdown
# Project state

Working memory: what is in progress, under discussion and open, and where the
project stands. Maintenance rules are in [AGENTS.md](AGENTS.md). Settled behavior
is documented under [docs/](docs/); evidence stays at its own paths.

## Where the project stands

The framework runs one experiment contract per run: a grouped configuration
resolves to explicit conditions, and the same contract drives the learner capsule,
the broker's permissions and the run record. The behavior is described in the
[framework guide](docs/framework/README.md) (German), the
[run storage](docs/RUN_STORAGE.md) and the
[verification record with historical crosswalk](research/jaxatari/coordination/framework-redesign-20261112/README.md);
working rules are in [CONTRIBUTING.md](CONTRIBUTING.md). New starts use
`tools/run.py` on an immutable snapshot of committed local main; evaluation
(`tools/evaluate.py`) and maintenance (`tools/maintain_runs.py --pending`) are
separate steps. Historical runs keep their original contracts and results; none
was migrated or restarted.

The redesign is adopted on `main` (merge `1a3f035f`, PR #8). Rollback is
`git revert -m 1 1a3f035f`, or `--package preset-core-20261114` per run.

The Seaquest/free/Codex pilot completes learning, freeze and independent
fresh-seed evaluation. See the [14 November qualification record](research/jaxatari/coordination/redesign-live-qualification-20261114/README.md)
for source identities, checks and limits. The later private audit-label fix
(`a8c73450`) is accepted on synthetic evidence: it adds two bounded labels to a
private telemetry event and changes no contract field, accounting or learner
view. The full synthetic suite (`tests/consolidation`, 23/23) passes at
`2ef0a050`. Not live-qualified: the audit labels themselves (so "every
dispatched operation was permitted" is not yet shown on a real run), OpenCode,
checkpoint offers, fresh starts, protected Validation with scalar feedback,
external search and maintenance (compression and upload). The first real run
that uses each of these qualifies it.

## In progress

Nothing.

## Open

- **Known limits carried into the first study.** Results report a mean with
  per-episode returns but no dispersion and no replicate concept; a single
  run's mean is not a condition's score. Feedback is a real axis only for
  `policy-tests`; the five offers are three access levels (tests; sessions;
  sessions with checkpoints) plus shipped materials. Evaluation requires the
  parent run's exact interpreter and packages, so no installation upgrade may
  fall between a study's learning runs and its evaluations. The CLI stderr of
  the pilot shows an auxiliary-model metadata warning and one sandbox denial
  whose causes are not established.
- **Documentation language.** The framework guide is German, most other documents
  are English. Not yet decided; translation is deferred.
- **Learner design.** Test length and evaluation are settled. Remaining questions
  on instructions and tools are unsettled; decisions go into the framework guide.
- **Residue.** The `single-file` freeze path in `policy_bundle.py` (the worker
  accepts only `python-bundle`; the file ships into every autonomous capsule,
  so removing the path changes learner-visible bytes and needs a decision),
  two always-true telemetry checks outside the broker
  (`capabilities/evaluations.py`, `controllers/search_evaluator.py`), and the
  names `profile` (in `tools/run.py`, internal only) and `foundation` (for the
  Codex learner context; one recorded contract value and one registry key, so a
  rename is a contract decision).
- **Historical runs.** The crosswalk maps retained runs to new configurations and
  marks divergences. Running or migrating historical conditions through this
  framework has not started.
- **Compute.** Execution is local only. The
  [batched evaluator](research/jaxatari/analyses/batched-evaluator-20261027/REPORT.md)
  and [external compute](research/jaxatari/analyses/external-compute-20261028/REPORT.md)
  analyses are unimplemented proposals.
- **Out of scope for now.** A direct LLM transport, further agent backends, new
  search strategies and Pi. Sticky actions during the start prelude are lower
  priority than the rest of the consolidation.

## Research direction

The framework exists to compare conditions under which an agent discovers a
policy: freely interacting versus testing whole policies, how much feedback it
receives, journaling and context, learning from fixed versus freshly drawn starts,
autonomous learning versus externally controlled search, and transfer of frozen
policies to modified games. All existing runs are exploratory and establish no
controlled comparison. Which studies come next, and at what run counts, is not
decided; local compute bounds the number of runs. Studies live outside the
framework and reference its run contracts.

## Where to look

- [Lessons from the exploratory runs](docs/EXPLORATORY_LESSONS.md).
- [Results](results/README.md) (exploratory, dated), [JAXAtari studies](research/jaxatari/studies/)
  and [analyses](research/jaxatari/analyses/). Consult only for their question and
  recorded scope.
- [Branch map](BRANCHES.md), [source selections](implementations/README.md).
- The earlier chronological overview is in Git at
  `7592634e6c79566ac249a192a1e16cd647f3c932:PROJECT_STATE.md`. Its routes and
  launch snapshots are historical.
```

The mod-transfer outcome (eight of nine cells finished, Ms. Pac-Man
`random_ghost_navigation` incomplete, run stopped and not continued) is carried by
`research/jaxatari/evaluations/frostbite-mspacman-mod-transfer-20261027/RESULT.md`
once merged, and is deliberately not restated in PROJECT_STATE.
