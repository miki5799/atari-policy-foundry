# Current paper scaffolds on one source

Installed entry: `python3 tools/run_scaffold.py paper --profiles`.
The `paper.py` commands below can be passed after `tools/run_scaffold.py paper`.
Source commit: `393103abec904160477d7af1774167aa7024caa6`. Paths below are relative to its scaffold source.

This implementation combines the current autonomous information experiments and
controlled S/R search on the existing Foundation Broker/runtime. It does not
merge the original foundries, rich v4 tooling, OpenCode, or the older fixed-C4
regime bridge. Historical run files and source pins remain unchanged.

## Components

- Shared execution: `common/broker.py`, durable storage, evaluation workers,
  scoring, telemetry and run storage. InformationBoundary is optional and enforced
  at request admission and final public response projection, not just in prompts.
- Autonomous controller: `prepare.py` and `common/supervisor.py`.
- Controlled search: `../studies/feedback-pilot-v1/search_driver.py` and its existing
  StudyEvaluator. The generator receives no tools. A/V/F and selection stay private.
- Named contracts: `common/paper_profiles.py`; user-facing recipe entry: `paper.py`.

The five current profiles are deliberately King Kong / Codex GPT-6.1-Sol xhigh.
They are not a claim that historical results used identical regimes.

| Profile | Development | Information and selection |
| --- | --- | --- |
| autonomous-blind | 100K frames, 7200s, exploration2/A4/B4 | Neutral evaluation response, no history; submitted current policy |
| autonomous-scalar | same | Scalar evaluation response, no history; submitted current policy |
| autonomous-trajectory | same | Evaluation response plus own allowed history; submitted current policy |
| search-independent | K4, 200K frames, 7200s, A2/V3 | Fresh independent generation inputs; private best V mean, lowest-slot tie |
| search-revision | same | Own previous code and A mean; same private selection |

All profiles use F2 with 200K frames per final episode. Existing exact deadlines,
invalid-candidate handling, fold admission and accounting remain in their original
controllers. Autonomous current-policy submission is not best-of-history. Search
revision input is an experimental distinction, not operational Resume.

## Recipe interface

`paper.py --profiles` and `--describe <profile>` only inspect contracts.
`paper.py --recipe <file> --check` validates without creating a run, reserving
panels, reading provider credentials or starting a model/game. Check is default.

Autonomous JSON fields (no additional keys): `schema_version` (1), `profile`,
`game` (kingkong), `run_id`, `development_folds`. Folds must be explicitly assigned
by the study coordinator; recipes do not choose them. Model, reasoning, time,
frames, telemetry and held finish are set by the profile, not inherited from the
old game defaults. `--reserve` uses the existing reservation path without launch;
`--start` uses the existing supervisor. These actions require the normal study
contract and fresh-start checks; profile selection is not experiment authorization.

Search fields: `schema_version` (1), `profile`, `plan` (a file path, relative to
recipe if not absolute). The full existing private plan/receipt/source pins are
still required. Profile and frozen arm must match. `--start` additionally passes
`--approved-plan-sha256`, `--authorized-study-plan-sha256`, `--approval-reference`
to the existing exact plan guard. No new seed allocator or weakened approval path
is introduced. No `--reserve` for search.

Autonomous configs bind the resolved paper profile and its hash, checked after
JSON serialization and at supervisor reservation matching. Other supported legacy
configurations retain their existing contract and are not falsely labelled as one
of these exact profiles. Search writes `experiment-recipe.json` next to its frozen
plan before child execution. Shared source closures include the profile code.

## Completion is not archival

The Broker's finish handshake and supervisor evaluation/result determine scientific
completion; the Search controller's finished state determines search completion.
Archive readiness is separate. This consolidation introduces no kernel fork guard,
no global process baseline, no Resume option and no new definition of success.
Existing deferred automatic compression remains a known operational limitation;
it must not turn a valid scientific result into a failure or manufacture closure.

## Compatibility

Current Foundation and autonomous Information can share this source; current S/R
search shares it as well. The old `search-information` route selects C4 with a
100K budget and has different briefs/panels, so it deliberately keeps its separate
historical successor. Standard v4 remains separate. A source consolidation requires
fresh source-bound plans for future runs, never rewriting an old executed plan.

No model calls or game episodes are needed to validate this refactor: boundary
fixtures verify tool admission and feedback projection; controlled search fixtures
verify slot order, feedback availability and selection; profile fixtures verify
configuration and read-only checking. Historical source qualification is not
retroactively assigned to this new commit.
