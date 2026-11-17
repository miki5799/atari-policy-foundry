# Pre-merge review of `work/residue-cleanup-20261115`

Dated record, 15 November 2026. Reviewed: branch `work/residue-cleanup-20261115`
at `a23c5634`, five commits on top of `main` `23f02191`. The branch was read and
executed but not edited. No real game, model or evaluation run was made.

## Verdict

**Merge.** No fix is required before merging.

All three removals are correct: nothing that a current run can reach reads what
was removed. Learner-visible bytes, budget accounting, policy identity and
evaluation are unchanged. One provenance identity changes, as the branch
declares: the recipe hash of every search configuration. Nothing recorded pins
the old hashes.

Merging accepts that hash change. Three things to know before merging are listed
under [What the user must know](#what-the-user-must-know); two optional wording
fixes are listed under [Optional fixes](#optional-fixes).

## What the branch does

| Commit | Change |
|---|---|
| `1e203cb3` (E1) | `policy_process.py` and `policy_worker.py` accept only the `python-bundle` policy contract; the `single-file` branches are deleted. |
| `dcd12933` (E2) | `configuration._search` no longer writes `tools`, `feedback`, `test_mode` and `journal` into a resolved search contract. |
| `22a7d396` (E3) | `broker.py` loses its `self.telemetry is not None` / `is None` guards and one `self.telemetry_contract is not None` guard. |
| `09f89ca7` | The PROJECT_STATE residue item is narrowed to what remains. |
| `a23c5634` | A sentence added to `02-rezepte.md` by E2 is corrected. |

Seven files change, 63 insertions and 68 deletions. No test file changes.

## Correctness

### E1: the worker's `single-file` contract has no remaining caller

The policy contract reaches the worker only as `contract['policy_format']` of a
resolved recipe: directly in `broker.py:96`, `controllers/search.py:112` and
`evaluation.py:33`, and through `FrozenPolicy` in `autonomous.py:132`,
`controllers/search.py:196` and `assessments.py:161`.

- The compiler sets `policy_format='python-bundle'` unconditionally for both
  controllers (`configuration.py:166` and `:176`). It is not a configuration
  field.
- The launcher and the evaluator read only schema-3 recipes
  (`preparation.py:123`, `assessments.py:30`), and the launcher refuses
  reservations without a `source_package` (`launcher.py:24`).
- A scan of all 80 `recipe.json` files under `.runs/` gives 77 with
  `schema_version` 1 and `profile.policy_format = "single-file"`, and 3 with
  `schema_version` 3 and `contract.policy_format = "python-bundle"` (the
  14 November pilot, its evaluation, and the evaluation's `episodes/` copy). The
  branch's numbers are confirmed.
- `configs/scaffolds/bindings/source-catalog-20261019.json` names `single-file`
  ten times. No file in `src/`, `tools/` or `tests/` reads it.
- Neither worker file ships into a capsule (`resources.public_assets` lists
  `policy_bundle.py` only), so no learner-visible byte changes.

Behaviour was compared with a Seatbelt `PolicyProcess` smoke (no simulator) on
`main` and on the branch:

| Case | `main` | branch |
|---|---|---|
| bundle, `Policy()` returning an int | 3 | 3 |
| bundle, `make_policy()` returning `'LEFT'` | 4 | 4 |
| bundle, both factories defined | `make_policy` wins | `make_policy` wins |
| bundle, `Policy()` returning `'FIRE'` | 1 | 1 |
| bundle, no factory | `PolicyError`, category `interface` | same |
| bundle, unknown action name | `PolicyError` | same |
| `single-file`, `Policy()` returning an int | 3 | `ValueError` before spawn |
| `single-file`, `Policy()` returning a name | `PolicyError` | `ValueError` before spawn |
| worker started directly with argv `single-file` | exit 0 | exit 1, `ValueError: Invalid policy contract` |

`python-bundle` behaviour is identical. The removal is a scope decision the user
already made: `main`'s PROJECT_STATE lists "the unused `single-file` policy
format in the policy worker" as residue.

Tracked Python outside `src/` and `tests/` does not depend on the changed worker.
`implementations/baseline-a32` and `implementations/jaxatari-v412-20m` each carry
their own `policy_process.py` and `policy_worker.py` and import them as local
modules. The dated diagnostic scripts under `research/` load
`research/jaxatari/policy_process.py` from a historical source tree by file
path. No tracked file outside `src/` and `tests/` imports
`jaxatari_harness.policies` or `jaxatari_harness.broker`. Historical
`single-file` runs are therefore recovered with their original source, as
AGENTS.md requires, and that source is untouched.

### E2: the four search-contract fields have no reader

Every reader of `tools`, `feedback`, `test_mode` or `journal` in `src/`,
`tools/`, `tests/` and `configs/` was listed by key (`contract[...]`,
`contract.get(...)`, nested `['contract'][...]`, key tuples). For
`controller == 'controlled-search'` each one is unreachable:

| Reader | Why a search contract never reaches it |
|---|---|
| `tool_offers.operations` (`:13`–`:30`) | returns at `:10`–`:12` for controlled search |
| `resources.public_assets` (`:29`–`:36`) | returns at `:24`–`:25` for controlled search |
| `capsule_conditions.instructions`, `tools`, `client_module` | called by `capsules.render` only when `controller == 'autonomous'` |
| `broker.py:70`–`:71` | conditional expression; `contract["feedback"]` and `contract["tools"]` are evaluated only if `autonomous` is true |
| `Journal` (`broker.py:105`) | built only if `'research'` is in the operation table, which the search table never contains |
| `run_metadata._config` (`:137`–`:142`) | copies a key only `if key in contract` |

The search-side code reads other keys: `search_contracts.limits_for` reads
`search_contract`, `test_frames`, `action_repeat`, `selection`,
`generation_tools` and the two budgets; `Evaluations.plan` reads `test_frames`;
`capsule_conditions.document` reads `search_contract` and `objective`. The
search evaluator's derived broker recipe (`search_evaluator.py:86`–`:88`) keeps
`controller == 'controlled-search'` and adds only `panels`.

The two kept fields are read as the final commit says: `test_frames` by
`limits_for` and `Evaluations.plan`; `objective` only by
`capsule_conditions.document` and the `config.json` projection.

Compiling and rendering every configuration on `main` and on the branch:

- 13 run configurations compile (six in `configs/runs/`, seven in
  `docs/framework/beispiele/`). The two evaluation examples are not run
  configurations and are rejected identically on both sides.
- All 11 autonomous configurations: identical contract, identical recipe hash,
  identical rendered capsule (per-file SHA-256).
- Both search configurations: the contract differs by exactly the four removed
  keys, nothing added, nothing changed; the rendered files (`CONDITIONS.md`,
  `SEARCH.md`, `GAME.md`, `SCHEMA.md`) are byte-identical. These four files are
  the whole generator brief (`controllers/search.py:105`–`:108`), so the
  generator's input is unchanged.

`tests/consolidation/test_current_search.py` compiles a search recipe with
`compile_run` and runs `SearchRun` through `open_candidate_evaluator` and a real
`Broker` (fake policy and runtime). It passes on the branch, so the reduced
contract is exercised end to end on synthetic evidence.

### E3: the broker guards were constant

- `Broker.__init__` raises at `broker.py:61`–`:65` unless `telemetry` is a
  `BoundedEventWriter` matching the run's telemetry contract, storage contract
  and private directory. `self.telemetry` is assigned once (`:72`), before any
  capability object is built, and never reassigned; the only other assignments
  named `telemetry` are on `AutonomousRun` and `SearchRun`, not on the broker.
- `bounded_resources` returns `storage_contract.profile(frames)` and
  `telemetry_contract.profile(frames)`; both return a dict or raise, so
  `self.telemetry_contract` is never `None`.
- `Broker` is constructed in three places (`autonomous.py:81`,
  `search_evaluator.py:94`, `tests/consolidation/broker_fixture.py:19`), each
  with such a writer. There is no subclass and no test fake.
- `git diff -w main...work/residue-cleanup-20261115 -- src/jaxatari_harness/broker.py`
  shows only deleted guard lines and three lines rewritten without the removed
  clause (`require_telemetry`, `_foundation_status`, `close`). Everything else
  in the 81 changed lines is re-indentation. The
  `budget_ledger is not None` guards stay, correctly: the ledger is set to
  `None` on close.

Emitted events, admission, settlement and the status dictionary are therefore
unchanged. `telemetry_failure_type` stays in the status at the same position.

## Scope against AGENTS.md

| Dimension | Finding |
|---|---|
| Information access | Unchanged. Autonomous capsules and the search brief are byte-identical; the operation tables are untouched. |
| Budget | Unchanged. The reservation and settlement code in `broker.py` differs only by deleted constant guards. |
| Policy identity | Unchanged. `policy_format` stays in the contract, the freeze code in `policy_bundle.py` is untouched, manifests and hashes are produced as before. |
| Evaluation | Unchanged. `assessments.py`, `evaluation.py` and `scoring.py` are untouched; evaluation recipes derive from the stored parent recipe. |
| Provenance | **Changes for search runs**, declared in commit `dcd12933` and in `02-rezepte.md`: `recipe.json` has four fewer keys, so the recipe hash differs; `config.json` has three fewer keys (`tools`, `feedback`, `test_mode`; `journal` was never projected). `schema_version` stays 3. |

The provenance change is explicit, not silent, and follows from a removal the
user listed as residue. It is nevertheless an identity change, so the merge is
where the user accepts it.

### The recipe hashes

| Configuration | Hash on `main` | Hash on the branch |
|---|---|---|
| `configs/runs/kingkong-search.json` | `05fc738752ea980d2b3663a19aa7da84dfcd7bfc536a8450550520c555f3e7c3` | `a403cf0d990f7e8a30f8e56171827d0722da8db219f4533d1f25c2991805cc98` |
| `docs/framework/beispiele/search.json` | `8a2546b8e594551e596b3b86e64bcfde021dcff165aee794dd2cafe9b6d9a7b8` | `922acdd8f765279fa8b53ad3710a25c9eff60f65173c1d5241d58e3bd0f94a75` |

Where the old hashes were searched, by 12-character prefix:

- Tracked files of `main` and of the branch: no occurrence.
- `.runs/` (all uncompressed files): no occurrence.
- `.local/jaxatari/run-registry.json`: no occurrence.
- `.local/jaxatari/` without `sources/`, `worktrees/`, `venv/` and `upstream/`,
  including `packages/`: no occurrence.

Independently of the two shipped configurations, no schema-3 search recipe
exists at all, so no other search hash is pinned either:

- The registry has 201 rows. Two carry `source_package`, the marker of the
  current launcher: the 14 November pilot and its evaluation, both autonomous.
- Four registry rows are search reservations (`paper-search-baseline-v1-{s,r}-20261018`,
  `core-qual-search-{s,r}-20261020-01`). All have status `reserved`, source
  commits from October, and no `source_package`. The two whose directories exist
  hold schema-1 recipes. The launcher does not adopt them.
- Six recorded recipes under `.runs/` have `controller = "controlled-search"`;
  all are schema 1.

Execution never recompiles: a reservation stores `recipe.json` and its hash,
and `load_reserved` checks the stored file against the stored hash
(`preparation.py:132`). A compiler change cannot invalidate an existing
reservation or run.

One pin exists outside `main`, on an unmerged sibling branch: see the first
point below.

## What the user must know

1. **A sibling branch records the old `search` example hash.**
   `work/plan-learner-docs-20261115`, file
   `research/jaxatari/coordination/learner-docs-plan-20261115/README.md`,
   line 277, lists `search` `8a2546b8e594` among "the recipe hashes of main" as
   an acceptance check for the planned guide translation. After this merge the
   hash of `main` for that example is `922acdd8f765`. The other six hashes in
   that list are unaffected. Whoever runs that check after this merge must
   expect the new value, or the plan is amended on its own branch before it is
   merged.
2. **Two forms of a schema-3 search recipe now exist in the source history.**
   A search recipe compiled from `main` between the redesign merge (`1a3f035f`)
   and this merge carries the four keys and the old hash; compiled after this
   merge it does not. No run was started from the earlier form. `schema_version`
   stays 3 for both. The difference is inert, since no reader uses the keys, but
   two otherwise identical search conditions compiled on different sides have
   different hashes. A study should take all its search runs from sources after
   this merge. The rollback package `preset-core-20261114` is not affected: it
   predates the redesign, uses the earlier configuration fields and rejects both
   search configuration files, on `main` as on the branch.
3. **What is and is not tested.** The suite passes 23/23 on the branch, and it
   covers E2 and E3 through a real `Broker`. It never starts the sandboxed
   worker: every test injects a fake policy factory. E1 rests on source reading
   and on two one-off Seatbelt smokes (the branch author's and the one above),
   not on a retained test. External search remains not live-qualified, as
   PROJECT_STATE already says; this branch changes a path that the first real
   search run will qualify.

## Documentation

- `02-rezepte.md`, "Sonderfall externe Suche": the three new sentences are
  accurate. A resolved search contract has none of the four fields;
  `test_frames` is 100,000 and sets the horizon of each panel episode
  (`Evaluations.plan`), consistent with the "100.000 Policyframes pro
  Testepisode" two sentences later; `objective` is what `CONDITIONS.md` states to
  the generator.
- `06-codekarte.md`, "Eigenheiten": accurate. One imprecision: the remaining
  `single-file` code in `policy_bundle.py` is described as a path "zum
  Einfrieren", but it has three parts: `freeze_single_source`, the `single-file`
  branch of `freeze_policy`, and the `single-file` manifest branch of
  `verify_frozen_policy` (`:191`).
- PROJECT_STATE: the narrowed residue item is accurate. Both remaining checks
  are constant: `capabilities/evaluations.py:268` reads `self.broker.telemetry`
  of the only `Broker` that builds `Evaluations`, and
  `controllers/search_evaluator.py:117` checks both the storage and the
  telemetry contract. The item is longer than before because it carries the
  reason the `policy_bundle.py` path is still open; the same reason is in
  `06-codekarte.md`.
- The commit messages match the code. No attribution trailers.

## Residue left open

Listed in the branch's PROJECT_STATE item:

- The `single-file` code in `policy_bundle.py`. It ships verbatim into every
  autonomous capsule, so removing it changes learner-visible bytes. The branch
  was right to stop here. Until it is decided, `completion.stage_policy` would
  still freeze a `single-file` contract that the worker now refuses; no current
  contract can select it.
- The two constant checks outside `broker.py` named above.
- The names `profile` and `foundation`.

Not listed there:

- `Broker.__init__` keeps the default `telemetry=None`, a default that always
  raises.
- `policy_contract` (argument, worker argv) and the contract field
  `policy_format` now have one legal value. The branch keeps them on purpose:
  removing the field would change every recipe hash. Whether a one-valued
  contract field stays is a provenance decision, not a cleanup.
- `configs/scaffolds/bindings/source-catalog-20261019.json` is read by no code;
  one other binding file refers to it.
- The docstring of `freeze_policy` in `policy_bundle.py` still describes the
  "A2" single-file selection. It is part of the same learner-visible file.

## Optional fixes

Neither blocks the merge. If wanted, as one further commit on
`work/residue-cleanup-20261115`:

1. `docs/framework/06-codekarte.md`, in the bullet beginning "Der Compiler setzt
   für autonome und Suchrezepte": replace
   "`single-file`-Pfad zum Einfrieren" with
   "`single-file`-Pfad zum Einfrieren und Prüfen".
2. `PROJECT_STATE.md`, Residue item: replace
   "The `single-file` freeze path in `policy_bundle.py`" with
   "The `single-file` freeze and verify path in `policy_bundle.py`", and append
   to the list "the always-raising `telemetry=None` default of `Broker`".

## Checks run

- `git diff main...work/residue-cleanup-20261115`, with and without `-w`, and
  all five commit messages; `git diff --check` is clean.
- Reader search by key over `src/`, `tools/`, `tests/`, `configs/` and `docs/`
  on the branch tree.
- `cd tests/consolidation && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=../../src:.
  <installation>/.local/jaxatari/venv/bin/python -m unittest discover` on the
  branch at `a23c5634`: `Ran 23 tests in 15.970s`, `OK`. The reviewed worktree
  was clean before and after.
- Compile and render of all `configs/runs/*.json` and
  `docs/framework/beispiele/*.json` on both trees with the installation
  interpreter, compared by contract, recipe hash and per-file capsule hash. A
  hash is reproduced from the root of either tree with:

  ```
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <installation>/.local/jaxatari/venv/bin/python -c \
    "import json,sys; from jaxatari_harness.configuration import compile_run; \
     print(compile_run(json.load(open(sys.argv[1]))).sha256)" configs/runs/kingkong-search.json
  ```

- The same two search configurations compiled with the sources of the package
  `preset-core-20261114` (commit `e2704cc7`): rejected by its configuration
  validation, which knows other top-level fields.
- `git grep` over tracked Python outside `src/` and `tests/` for
  `PolicyProcess`, `policy_contract`, `policy_worker`, `single-file` and
  `Broker(`.
- Seatbelt `PolicyProcess` smoke on both trees with nine synthetic policies and
  one direct worker start; no simulator.
- Read-only scans of `.runs/**/recipe.json` and of
  `.local/jaxatari/run-registry.json`; hash-prefix search as listed above.
- `git merge-tree` reports that the branch merges into `main` without conflict.
  None of the other `*-20261115` branches touches the same seven files.

## Limits

- 3,565 `.gz` and 918 `.sqlite` files under `.runs/` were not searched for the
  hashes. That no schema-3 search run exists rests on the registry (two
  current-launcher rows, both autonomous, neither hash present) and on the 80
  uncompressed `recipe.json` files.
- Branches other than `main`, the reviewed branch and the `*-20261115` branch
  tips were not searched for the hashes.
- The separate dashboard repository (`dashboard-atari-learner` at `f696fd3`) was
  searched only for the three field names that leave `config.json`; it reads
  none of them. Nothing else outside this repository was checked.
- All evidence is synthetic or from source reading. No real search run, learner
  or evaluation was executed.

## Closing verdict

**Merge `work/residue-cleanup-20261115` at `a23c5634` into `main`.** No fix is
required.

By merging, the user accepts one declared provenance change: a search
configuration resolves to a contract without `tools`, `feedback`, `test_mode`
and `journal`, so its recipe hash changes
(`kingkong-search.json`: `05fc7387…` becomes `a403cf0d…`;
`beispiele/search.json`: `8a2546b8…` becomes `922acdd8…`), and `config.json` of
a new search run no longer carries `tools`, `feedback` and `test_mode`.

To do in connection with the merge:

1. On `work/plan-learner-docs-20261115`, before that branch is merged or its
   acceptance check is run: in
   `research/jaxatari/coordination/learner-docs-plan-20261115/README.md`,
   line 277, the expected hash of `search` is `922acdd8f765`, not
   `8a2546b8e594`.

Optional, as one further commit on the reviewed branch before merging:

2. `docs/framework/06-codekarte.md`: "`single-file`-Pfad zum Einfrieren"
   becomes "`single-file`-Pfad zum Einfrieren und Prüfen".
3. `PROJECT_STATE.md`, Residue item: "The `single-file` freeze path in
   `policy_bundle.py`" becomes "The `single-file` freeze and verify path in
   `policy_bundle.py`", and the list gains "the always-raising `telemetry=None`
   default of `Broker`".
