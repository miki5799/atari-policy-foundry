# Inventory of the names `profile` and `foundation` (15 November 2026)

Dated record, read-only. Nothing was renamed. Source: `main` at `23f02191`,
searched with case-insensitive whole-word (`profile`) and substring (`foundation`)
greps over `src/`, `tools/`, `tests/`, `configs/`, living documents under `docs/`,
the top-level documents, and (for retained evidence) `.runs/` and the shared run
registry. PROJECT_STATE lists both names as residue.

Classes: **I** internal identifier, **R** recorded-contract field or value
(persisted in a recipe, run record or registry), **L** learner-visible byte
(capsule or prompt content), **D** documentation or diagnostic text.

## Summary

- No occurrence of either name was found in learner-visible bytes. The prompt
  (`PROMPT` in `foundation_codex_context.py`) and the capsule templates and
  conditions under `src/` and `configs/` contain neither word. Renaming either
  name does not by itself change what a learner reads.
- `profile` is mostly an internal variable or a legitimate term (macOS sandbox
  profile). The one residue the project note means is the local variable in
  `tools/run.py`; renaming it has no hash or record effect.
- `foundation` has one recorded-contract value (`learner.context = "foundation"`)
  that enters the recipe and therefore the recipe hash, plus one registry record
  key (`foundation_config`). Those two are the only renames with a scientific/
  provenance blast radius. The package, module, helper and string names are
  internal.

## `profile`

88 whole-word matches: 52 are one data field in a historical config, 36 are in
`src/`, `tools/`, `tests/`.

| Location | Meaning | Class | Notes |
|---|---|---|---|
| `tools/run.py:59-60` | `profile = recipe.contract` | I | The residue named in PROJECT_STATE. The variable holds the resolved experiment contract; `docs/framework/06-codekarte.md:59` explains the misnomer. |
| `tests/consolidation/test_current_search.py:220,232,235,251`, `test_final_process_failures.py:19,21` | local variable holding a recipe contract | I | Same misnomer in tests. |
| `src/.../recipes.py:31` `recorded_contract` | reads `record['profile']` of historical result records that predate `contract` | R | Read path for old recorded results ("without upgrading its recipe"). Used by `run_metadata.py:72,416`. This is a recorded field of retained evidence, not residue. |
| `foundation_storage/storage_contract.py:21,36`, `foundation_telemetry/telemetry_contract.py:33,57,108`; callers `runtime_resources.py:9`, `tests/consolidation/test_budget_ledger.py:19` | function `profile(frames)` returning the bounded resource limits for a frame budget | I | The returned dict (keys, `schema='foundry-bounded-storage-v3'`) is what is hashed (`storage_contract.identity`) and recorded; the function name is not. Error text "explicit bounded profile" (`telemetry_contract.py:58`, `:108`) is diagnostic. |
| `policies/policy_process.py:73,76`, `policy_worker.py:18,26,30` | macOS `sandbox_init` profile string | I | Term of the platform API; not residue. |
| `backends/opencode/runtime.py:136-143,245-247,281` | sandbox profile file `learner.sb`; descriptor keys `"profile"` and `"profile_sha256"` | I / R | The descriptor is written to the run's host directory and its file hash enters the manifest (`:281`), so renaming the *keys* changes recorded bytes for OpenCode runs. Platform term; not residue. |
| `backends/learner_runtime.py:3,51,91` | comment and failure message ("exact-profile", "Python/profile preflight failed") | D | Wording left from the retired profile concept. Message is private diagnostic text. |
| `policies/policy_bundle.py:138`, `foundation_telemetry/__init__.py:5` | docstrings ("selected profile's final entry", "admit a profile") | D | Retired-concept wording. |
| `configs/scaffolds/bindings/game-profile-bindings-20261019.json` (52 lines, key `"profile"`) | per-scaffold source profile file name | R (historical) | Referenced by no file in `src/`, `tools/`, `tests/` or `docs/` (checked by grep for the file and for `source-v1`). Historical binding data; renaming would falsify it. |
| `docs/RUN_STORAGE.md:5` | "No manual package build, installation, route or profile approval" | D | Names a retired mechanism (AGENTS.md: profile admissions are retired). |
| `docs/framework/06-codekarte.md:59-61` | the note explaining the `tools/run.py` variable | D | Becomes obsolete if the variable is renamed. |

### Candidate renames for `profile`

1. **`tools/run.py` `profile` → `contract`** (and the two test fixtures, and drop
   the `06-codekarte.md` note). Blast radius: three files, five lines; no recipe
   hash, recorded contract or learner byte. The tree's source identity changes as
   for any commit. Safe.
2. **`storage_contract.profile` / `telemetry_contract.profile` → `limits`**.
   Blast radius: two definitions, three callers, one test, two messages. The
   returned dict is unchanged, so storage and telemetry identities and recorded
   limits are unchanged. Safe if the dict is not touched. Optional: the name
   describes the concept ("bounded limits") better than the retired "profile".
3. **Docstrings and messages** (`learner_runtime.py`, `policy_bundle.py`,
   `foundation_telemetry/__init__.py`, `RUN_STORAGE.md`): wording only. Safe.
4. **Do not rename**: `recorded_contract`'s `record['profile']` read path
   (**changes how retained records are read**), the sandbox profile terms, the
   OpenCode descriptor keys (**would change recorded descriptor bytes and the
   manifest hash for OpenCode runs**), and the 2026-10-19 bindings file.

## `foundation`

About 55 matches in `src/`, `tools/`, `tests/`, `configs/`; four living documents.
The word denotes the Codex learner path and the bounded storage/telemetry that
the earlier "A3.2 Foundation" scaffold introduced.

| Location | Meaning | Class | Notes |
|---|---|---|---|
| `configuration.py:110-111`; `preparation.py:61,138`; `.runs/seaquest/seaquest-redesign-pilot-20261114-01/recipe.json`, `…-eval-20261114-01/recipe.json` | contract value `learner.context = "foundation"` (the only allowed Codex value) and its use as a gate | **R** | Written into `contract['context']`, so it is part of the canonical recipe JSON and the recipe SHA-256; persisted in the two retained redesign runs. User-facing as a config option (`docs/framework/02-rezepte.md:46`). |
| `preparation.py:60-80,102,140`; `backends/factory.py:10`; `backends/codex.py:56,62,78,86` | `foundation_config` record key and `foundation_config` argument | **R** (key) / I (argument) | The key is stored in the shared run registry (2 entries) and read back at start (`preparation.py:140`). Renaming it changes the reservation schema; existing reservations would not start without a fallback. The registry is authoritative and is never reconstructed. |
| `foundation_storage/` (package), `foundation_telemetry/` (package); imports in `broker.py`, `autonomous.py`, `capabilities/experiments.py`, `runtime_resources.py`, `preparation.py`, `backends/codex.py`, `controllers/search_generation.py`, `controllers/search_evaluator.py`, `tests/consolidation/{broker_fixture,test_budget_ledger,test_current_search}.py` | import paths | I | 13 importing files. Paths are inputs of `identity.snapshot()` (all package `*.py` are hashed by path), so any move changes `core_source_identity`; a rename between reservation and start would trip the "runtime changed after reservation" check (`preparation.py:138-141`). That check also fires for any other source change. |
| `backends/foundation_codex_context.py` (module), `from . import foundation_codex_context as context`, `search_generation.py:168`, `tests/.../test_experiment_contract.py:333` (patch target) | module path | I | Same as above; a test patches the dotted path. |
| `foundation_codex_context.py:13` `KIND = "isolated-codex-foundation-telemetry-9e4"` | context kind label | I (no other reference in `src/`, `tools/`, `tests/`) | Whether it is serialised into private qualification output is not established here; check before changing. Embeds the `9e4` source commit as part of the name. |
| `telemetry_contract.py:20` `SCAFFOLD_REVISION = "…foundation-telemetry.1"` | revision label | I (no other reference found) | Same caution as `KIND`. |
| `configs/learners/shared/f597c68c7f16-learner_context.py:16` `REVISION = "jaxatari-baseline-A3.2-foundation.1"` | revision label in the pinned adapter | **R** (pinned asset) | The file name and `ADAPTER_SHA256` (`foundation_codex_context.py:17`) are its content hash, and the qualification JSON (`17060f391b86-…`) references the adapter hash. Editing the string changes the hash, the file name, the pin and the qualification; this reopens a qualified learner-context identity. The adapter is a trusted/private asset, not capsule content. |
| Error and note strings (`broker.py:65`, `preparation.py:80,141`, `foundation_codex_context.py:43,137,156`, `codex.py:1,210,230`) | "Foundation …" in exceptions and notes | D | Private diagnostics. |
| `broker.py:214,231` `_foundation_status` | status helper | I | Output keys of the status it merges were not inspected for this note; check before renaming that they do not carry the word. |
| `docs/framework/02-rezepte.md:46`, `05-betrieb-und-portierung.md:78`, `06-codekarte.md:50`; `PROJECT_STATE.md:67` | doc mentions (`"foundation"` value, "Foundation-Authentifizierungsumgebung", package list) | D | Update with any rename. |

### Candidate renames for `foundation`

Candidate names are suggestions; the choice is the user's. "Codex learner" for the
context value, "bounded" for storage/telemetry describe the content.

1. **Internal strings and messages** ("Foundation …" exceptions/notes, docstrings,
   `_foundation_status`): wording only. Safe.
2. **Packages `foundation_storage` → `bounded_storage`, `foundation_telemetry` →
   `bounded_telemetry`** and **module `foundation_codex_context` →
   `codex_context`**: pure import renames over about 13 source files, tests and
   the code map. No recipe hash, recorded field or learner byte. Changes
   `core_source_identity` (paths are hashed) as any commit does, and the pinned
   `--package preset-core-20261114` keeps the old names. No run may be reserved
   under one source and started under another.
3. **Argument/variable `foundation_config` (code only)**: internal, but its
   serialised key is item 5.
4. **`KIND`, `SCAFFOLD_REVISION`**: **possibly recorded** in private qualification
   output; verify before changing; keep the `9e4` provenance if the label is
   renamed.
5. **Registry key `foundation_config`**: **changes the recorded reservation
   schema** in the shared registry. Needs a reader that accepts both keys for
   existing reservations; the registry is never rewritten or reconstructed.
6. **Contract value `learner.context = "foundation"`**: **changes recipe hashes**
   of every Codex run, invalidates the recorded recipes of the two retained
   redesign runs against the new code unless the old value is still accepted,
   and changes the user-facing config and `02-rezepte.md`. Since it is the only
   allowed value, an alternative with no hash effect is to leave the value and
   describe it in the documentation as the name of the single Codex learner
   context. Changing it is an experimental-contract decision for the user.
7. **Adapter `REVISION` string in `f597c68c7f16-learner_context.py`**: **changes a
   pinned asset hash, its file name and the qualification record**; not worth a
   rename on its own.

## Recommended order, if the user wants any rename

First the no-effect group (`profile` items 1-3 and `foundation` items 1-2), in one
commit with updated docs and a repeat of the synthetic suite
(`tests/consolidation`); then, only if wanted, the registry key with a dual reader;
leave the contract value, the adapter, the OpenCode descriptor keys, the historical
bindings and `recorded_contract` unchanged unless the user decides that provenance
cost is acceptable.

## Limits

Static search only; no test or run was executed. Matches were classified from
reading the surrounding lines, not by tracing every serialisation path: the status
keys of `_foundation_status`, the use of `KIND` and `SCAFFOLD_REVISION` in
private output, and what the qualification JSON binds beyond the adapter hash were
not examined. The old branches and `history/` refs, `archive/`, and dated reports
were not searched. Counts are from the greps above and may differ by a few from a
different regex.
