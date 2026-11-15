# Living documents against the code on main: mismatch record

15 November 2026. Dated record; leave unchanged or remove as a whole. Nothing
was fixed. Code state: local `main` at `23f02191` (this branch has no other
changes to code or documents).

## Scope and method

Documents read: `README.md`, `CONTRIBUTING.md`, `tools/README.md`,
`docs/RUN_STORAGE.md`, `docs/RUN_CONFIGURATION.md`, `docs/SUPPORTED_CONDITIONS.md`,
`docs/CORE_CONSOLIDATION.md`, `docs/PAPER_SCAFFOLDS.md`, `docs/OBJECT_RUN_GUIDE.md`,
`docs/OPTIONAL_INVESTIGATIONS.md`, `docs/EXPLORATORY_LESSONS.md` and the German
chapters `docs/framework/README.md` and `01`–`06` (read as written, not translated).
Compared against `src/jaxatari_harness/**`, `tools/*.py`, `configs/**` and
`tests/consolidation/`.

Checks that executed code (no game, model, learner or evaluation run, no
reservation): compiled every `docs/framework/beispiele/*.json`,
`configs/runs/*.json` and `configs/evaluations/*.json` with `compile_run` /
`validate_evaluation` (all accept); compiled a minimal free and a search recipe
for each of the nine documented game ids; exported capsules for six example
recipes and compared the file lists with `03-learner-werkzeuge.md`; probed
`objective.frames` / `evaluation.frames` alignment; checked every local Markdown
link in the scoped documents (none broken); confirmed the pinned `32f24def` and
`39b456b3` objects cited by documents exist.

Excluded because already known: the framework guide README stating that live
qualification is open although the pilot is recorded
(`docs/framework/README.md:54-56`), and `docs/OPTIONAL_INVESTIGATIONS.md:38-40`
naming fixed 12K/100K test lengths while the code default is `"chosen"`
(`configuration.py:155-156`).

## Mismatches

Severity: **medium** = a reader acting on the document reaches a failure or a
wrong belief about what runs; **low** = incomplete, imprecise or stale wording
with no wrong action.

| # | Document (file:line) | Code (file:line) | Evidence | Severity |
|---|---|---|---|---|
| 1 | `docs/framework/02-rezepte.md:56-59` lists `asterix` among "die vorhandenen Spielkennungen"; `CONTRIBUTING.md:13-15` says a game needs metadata, a manual and an observation schema | `configuration.py:211-213` and `resources.py:21-25` require `configs/games/<game>/GAME.md` and `SCHEMA.md` | `configs/games/asterix/` holds only `game.json`. `compile_run` for `asterix` (free and search) raises `required capsule resource unavailable: GAME.md for asterix`; the other eight ids compile. The chapter's caveat covers practical qualification, not that the id cannot be compiled at all | medium |
| 2 | `docs/OBJECT_RUN_GUIDE.md:56` sends the reader to PROJECT_STATE.md "for the result branch and consumed-panel record" | `PROJECT_STATE.md` (whole file) | PROJECT_STATE.md contains no result branch and no consumed-panel record (`grep consum` finds nothing); `docs/RUN_STORAGE.md:110` says the consumed-panel ledger now lives only in Git history | medium |
| 3 | `docs/OBJECT_RUN_GUIDE.md:11-12` "main's legacy promote command alone is insufficient" | no `promote` in `src/`, `tools/`, `configs/` (`grep -rIl promote` matches only the guide) | There is no promote command on main to be insufficient; the freeze path on main is `autonomous.py:126-142` | low |
| 4 | `docs/OBJECT_RUN_GUIDE.md:62-93` (Instruments table, `Probe`, `arcade.probes`, `forensics`, `frames.window`, `measure.paired_compare`, `ProbeEnvironment.ram()`, `envs/<env>/MECHANICS.md`, `JOURNAL.md`, `python -m arcade.mechanics`) | none on main: `git ls-files` has no `arcade/`, `envs/` or `MECHANICS.md` | The tooling exists only on other branches (for example `run/frostbite/2026-09-07-object-policy` carries `arcade/`). The guide (`:14-16`) says to read "the selected environment's" files but never states that these paths are branch-local. No living document links the guide (only `archive/coordination-20261013/SOURCE_MANIFEST.json` names it) | low |
| 5 | `CONTRIBUTING.md:49-50`: "Update the coordination pointer and consumption ledger when the work changes them" | `coordination/README.md:1-12`; `docs/RUN_STORAGE.md:110` | The only coordination files are two dated read-only snapshots (`coordination/local-*-snapshot-20261013.json`); the ledger is "in Git history". There is no ledger to update; the live record is `.local/jaxatari/run-registry.json` | medium |
| 6 | `tools/README.md:9-26` lists the maintenance tools | `tools/archive_run.py:2`, `tools/sqlite_runs.py:2` (docstrings) | Two of the nine scripts in `tools/` are not mentioned: `archive_run.py` (review and finalize neutral native contexts) and `sqlite_runs.py` (archive closed runs, query history). `docs/RUN_STORAGE.md` also does not name them | low |
| 7 | `docs/RUN_STORAGE.md:18-20` snapshot contents: `src/jaxatari_harness/`, `configs/games/`, `configs/learners/`, `configs/scaffolds/templates/` and the two CLI files | `runtime_package.py:97-98` roots also include `configs/methods/`; `:101` and `:165-166` accept `configs/methods/catalog.json` as an alternative marker | `configs/methods/` does not exist in the tree, so no file is exported from it, but the code still selects and checks for it. Doc and code differ by a retired path | low |
| 8 | `docs/RUN_STORAGE.md:44-45` "normally uses `.local/jaxatari/venv/bin/python`; `--python` can explicitly select another"; `docs/framework/05-betrieb-und-portierung.md:76` | `launcher.py:34-37`; `tools/run.py:27` (help: "default current interpreter") | Without `--python`, the dispatcher uses the venv interpreter and silently falls back to the current interpreter when the venv file is absent (`launcher.py:35,37`); an explicit `--python` that is missing is an error. Neither document states the fallback; the CLI help describes only the fallback | low |
| 9 | `docs/framework/04-ausfuehrung-und-evidenz.md:73-75` "rund 3,8 GiB: 1,5 GiB Datenbank und 2 GiB Telemetrie" | `storage_contract.py:14,32`; `telemetry_contract.py:46-51,96-98` | The two named parts sum to 3.5 GiB. The check adds database headroom (64 MiB), native stdout/stderr ceilings (256 + 16 MiB) and control bytes; the total for 1M frames is about 3.83 GiB. The figure 3.8 is right, its breakdown is incomplete (also in `PROJECT_STATE.md` "about 3.8 GiB", which gives no breakdown) | low |
| 10 | `docs/framework/02-rezepte.md:89` describes `fresh-classic.json` as "Neue Train-Episoden, Checkpoints und explizites Repeat" | `tool_offers.py:26-27`; `configuration.py:187-188` | The file contains no repeat field and the compiler has none (action repeat is fixed 4, `:203`; `repeat` is an operation granted automatically to `classic`/`instruments`/`hypotheses` under `starts.mode: fresh`). "explizites Repeat" reads as a recipe setting that does not exist; "Repeat-Zugang" would match the code | low |
| 11 | `docs/framework/04-ausfuehrung-und-evidenz.md:70-72` "Alle Learner erhalten denselben öffentlichen Status: verbleibende Sekunden, verrechnete und abgeschlossene Frames, Framebudget, Entwicklungsfolds sowie History-Bytes" (contradicted by `:88` in the same chapter) | `capabilities/information.py:40-41`; `broker.py:216-222` | `Broker.public_status` returns the seven fields, but for `policy-tests` the feedback projection replaces `status` with `{'seconds_remaining': ...}` only. The seven-field status reaches interactive offers (`broker.py:420,451`), not policy-test learners. `:88` states the policy-tests case correctly | medium |
| 12 | `docs/framework/06-codekarte.md:9` launcher/`tools/run.py`: "registrierte Ausführung, gegebenenfalls nachgelagerte Evaluation" | `launcher.py:73` ("Evaluation is a separate, explicitly configured step (tools/evaluate.py)"); `terminal.py` (no evaluation call) | A run ends with the freeze; `run.py` never starts an evaluation. `README`, `PROJECT_STATE.md`, `04:117-119` and `05:87-99` say so. The code map still describes an optional chained evaluation | low |

## Checked and consistent

Compiler fields, defaults, ranges and combination rules in
`02-rezepte.md:24-80` (including the 100,000-start limit, `tests.mode` defaults,
multiple-of-4 frame rules, OpenCode-only fields, the pinned simulator commit and
default model names); evaluation fields and the 108,000 default cap; search
contract numbers (four opportunities, A 2 / V 3, 900 s, 100,000 frames,
2,001,000-frame example); capsule file lists per offer; `lab.py` call and CLI
surface; worker, job, session, checkpoint, bundle-size and action-chunk limits in
`03` (including the helper function names in `03:121,156-170` against `configs/scaffolds/templates/*.py`); seed namespace (100,000,000) and 4,096 block; run-id pattern; evidence
layout and freeze fields; telemetry label fields; scoring field names;
`run.py`, `evaluate.py`, `maintain_runs.py`, `sync_branches.py`, `export_run_artifacts.py`, `export_learning_notes.py` flags; registry,
snapshot and package paths and the tag rule; `max_parallel_runs` default;
maintenance stages; README results claims against `results/*/result.json`
(five games with 20 natural endings, Kangaroo one horizon-limited episode).

## Limits

- Documents outside the listed scope (`PROJECT_STATE.md`, `AGENTS.md`, `research/**`,
  `results/**` pages, `paper/`, `archive/`, the crosswalk) were read only where a
  scoped document points to them.
- Sentences about runtime behavior that only a real run shows (sandbox, learner
  backends, OpenCode snapshot, upload) were compared with the code, not exercised.
- `tests/consolidation` was run with a system Python without `jax`: 19 of 20
  collected tests pass and `test_startup_accounting` fails to import. That is an
  interpreter limitation of this check (`CONTRIBUTING.md:25-26` names the
  installation interpreter), not a finding. The 23 test functions match the "23/23"
  in PROJECT_STATE.md by count only.
- `docs/RUN_STORAGE.md:115-116` names retention ZIPs with `.retention/manifest.json`; no code or tool in the tree produces or reads that path, so it was not compared (it may describe an operational practice).
- Claims about remote repositories (`sync_branches.py` target, `github-review`
  naming) were not tested.
