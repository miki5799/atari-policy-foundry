# Plan: learner design and documentation language — 15 November 2026

A proposal for two open items in [PROJECT_STATE](../../../../PROJECT_STATE.md):
learner design (instructions and tools) and documentation language. Nothing here
is decided or implemented. A recommendation becomes fact when the user accepts it
and the framework guide states it. Code residue is out of scope.

## Basis and limits

- PROJECT_STATE names the learner-design item but records no list of questions,
  and neither do its earlier versions (checked back to `a490e98b`). The questions
  below are derived from guide chapters 01 to 03, the generating source, the
  exploratory lessons, the qualification record and the pilot's capsule. The user
  may hold questions this plan does not see.
- Evidence is source inspection plus compiling the example recipes and rendering
  their capsules from main `23f02191`. No run was started. The pilot is one run
  of one condition (n=1).
- No recommendation rests on an expected performance effect; the lessons leave
  the effect of scaffold open. The criteria are that compared conditions differ
  in one nameable thing, and that the text a learner reads agrees with what the
  broker enforces.

## Decisions requested

| # | Question | Recommendation | Learner sees a change |
|---|---|---|---|
| A1 | Are the five offers a ladder? | Remove `probe`; rights are then three levels, the rest is files | `classic` |
| A2 | Is `instructions` an axis of its own? | Yes, at a fixed offer; keep values and constraint | no |
| A3 | Does the baseline instruction give advice? | No; it stays two sentences | no |
| A4 | What do the journal levels add? | `structured` also carries the request | `journal: structured` |
| D1 | `RUN.md` and `TOOLS.md` disagree on the policy format | Name both formats in `RUN.md` | every autonomous run |
| D2 | Job and worker limits are enforced but unstated | State them in `TOOLS.md`; name `status` for every offer | every autonomous run |
| D3 | Launcher prompt and capsule `AGENTS.md` list different files | Leave the prompt | no |
| B | Documentation language | Living documents in English; dated records untouched | no |

A1 drops a capability and A4 drops an expressible condition; both are scope
decisions for the user. All accepted changes to learner-facing text land in one
commit before the first study run, so that no study spans two capsule texts.

## Part A: learner design

One rule covers the decisions below and belongs in guide chapter 01:

> The capsule states the conditions. Only `instructions` and `journal` ask for a
> way of working. Only the contract grants rights.

### A1. The five offers

With synchronous tests and trajectory feedback, the offers compile to this:

| Offer | Rights | Files added |
|---|---|---|
| `policy-tests` | status, finish, test, read test histories | client, reports |
| `free` | + sessions | `environment.py` |
| `classic` | + checkpoints, `probe` | `predictions.py` |
| `instruments` | checkpoints, no `probe` | + instrument and repair helpers and guides |
| `hypotheses` | same as `instruments` | + hypothesis helper and guide |

Only `probe` keeps the offers from being nested. The broker implements it as a
convenience over the same handles, history and accounting as restore and actions
(`broker.py:402`): one call compares up to eight action sequences from a
checkpoint. The split is deliberate: `test_hypotheses_port.py` asserts that
`probe` works under `classic` and is refused under `instruments`, where
`compare_actions` does the same from public sessions. Six earlier source
declarations list `probe` among their capabilities (v3.0.2, v4, v5.1.2, v5.2
and two OpenCode sources, in `configs/scaffolds/bindings/source-catalog-20261019.json`).

- **Remove `probe` (recommended).** Rights are then exactly three levels (tests,
  sessions, sessions with checkpoints) and above `classic` a step adds files
  only. It follows the direction the guide already states: helpers are ordinary
  Python over public operations. A `classic` learner writes the comparison as a
  short loop of restore and actions. No run in this framework uses `classic`,
  and the crosswalk proposes only `free` and `policy-tests` recipes. It is a
  capability drop and changes a tested property, so the user's call.
- **Leave it.** Right if earlier conditions that had `probe` are to run through
  this framework with their original operations. That is PROJECT_STATE's open
  "Historical runs" item, and it decides between removing and leaving. The guide
  keeps explaining why the offers are no ranking.
- **Admit `probe` wherever checkpoints are admitted.** Also nested and drops
  nothing, but it changes the other half of the tested property and gives
  `instruments` two routes to one result.
- **Split `tools` into access and materials.** The cleanest factorisation, but a
  new schema and a new hash for every recipe. Premature until a study varies
  materials independently of access.

In any case, a comparison between `policy-tests` and an interactive offer sets
`tests.mode: sync` and `feedback: trajectory` on both arms; otherwise the arms
also differ in test mode. This is a note for guide chapter 02.

### A2. Instructions and offers

`model` grants nothing and compiles with every offer. `repair` requires
`instruments` or `hypotheses` and `hypothesis` requires `hypotheses`, because
their text points to guides that only those offers ship. The constraint runs one
way: each of those offers also compiles with `instructions: free`, so an
instruction effect is identifiable at a fixed offer.

Recommendation: keep the four values and the constraint, and state in the guide
that instruction comparisons hold the offer fixed.

### A3. The baseline instruction

Under `instructions: free`, `RUN.md` is two sentences: the task and the
submission step. Recommendation: keep it so. Advice on budget use, generalisation
or stopping is a value of `instructions`; advice given to every run cannot be
studied as a condition. The sentences on test length in `CONDITIONS.md` state a
property of the run and stay.

### A4. Journal levels

`notes` is a request without a tool: a paragraph in `RUN.md`. `structured` is a
tool without a request: three operations described in `TOOLS.md`. The levels
differ in two things and neither contains the other.

- **`structured` also carries the request (recommended).** The axis becomes
  ordered: nothing, asked, asked with a tool. `notes` against `structured` then
  isolates the tool. The cell "tool offered, not asked" is no longer
  expressible; dropping it is the user's call.
- **Two fields.** Keeps all four cells at the price of one more field.
- **Leave it.** `structured` then measures whether an unrequested tool is used.

### D1. Policy format

`RUN.md` says "Save your selected policy as policy.py". `TOOLS.md` and
`finish.py` also accept a `policy/` directory, and exactly one of the two must
exist. Guide chapter 06 lists the mismatch. Recommendation: `RUN.md` names both.

### D2. Status and limits

The limits of four active test jobs and two workers are in guide chapter 03 but
not in the capsule, and neither `status` nor `environment.limits()` returns them.
The lessons record a run that stopped at a quota before its budget and a
supervisor whose field names were unpublished. `status` itself is admitted in
every offer, yet `TOOLS.md` names it only under `policy-tests`. It is listed by
`lab.py --help`, and the pilot learner called it under `free` (n=1), so this
second point is consistency, not a blocked path.

Recommendation: `TOOLS.md` states the job and worker limits from the constants
the broker enforces, and names `status` for every offer and
`environment.limits()` for interactive ones. Cost: two or three lines per capsule.

### D3. Reading list

The launcher prompt, shared by both backends, names `AGENTS.md`, `RUN.md`,
`GAME.md` and `TOOLS.md`. The capsule's `AGENTS.md` adds `CONDITIONS.md` and
`SCHEMA.md`. The pilot learner read all six (n=1). The prompt is hash-pinned in
the Codex context qualification, so changing it needs requalification.

Recommendation: no change now. If the adapter is requalified for another reason,
shorten the prompt to "Read AGENTS.md and carry out RUN.md" so one list remains.

### Not design decisions

Whether the game manual helps (it ships with every run; making it a condition
changes information access), whether the instrument, repair and hypothesis
materials help, and how the presentation of the same information matters are
empirical. They belong in
[optional investigations](../../../OPTIONAL_INVESTIGATIONS.md). The
materials stay shipped and unqualified until a study uses them.

## Part B: documentation language

German living documents: `docs/framework/` (seven files, 967 lines, German file
and directory names) and `research/OPTIONAL_INVESTIGATIONS.md` (98 lines). Every
other living document, the code, the capsule text and the commit history are
English. Many dated records under `research/` are German.

### Policy

1. Living documents are English: `AGENTS.md`, `PROJECT_STATE.md`,
   `CONTRIBUTING.md`, the READMEs and everything under `docs/`.
2. Dated records keep their language and are never translated in place. A lesson
   still needed from one is carried into a new English document dated that day.
3. New dated records are English.

Reasons: the documents are the source for a thesis or paper; the guide describes
English identifiers and English capsule text; a new contributor reads one
language from entry point to code. Cost: about 1,065 lines, and a translation can
shift the strength of a claim. Rejected: two parallel languages (they drift),
German throughout (capsule, code and paper are English) and leaving the mix (the
German part is the entry path).

### Paths

The chapters, the example directory and the two pilot examples get English names
(table in Brief 1). `docs/framework/README.md` keeps its path, which
PROJECT_STATE, `README.md` and `CONTRIBUTING.md` link to. The 14 November
qualification record names the old pilot paths and stays unchanged. Renaming
changes no provenance: the pilot's run records identify the recipe by hash, and
the file compiles today to the recorded hash `c18074862f2f…`. No code or test
refers to the paths.

### Order

1. Translate the guide and rename its files, with no change of content.
2. Translate the optional investigations the same way.
3. Correct stale statements in a separate commit (two are known, see Brief 1).
4. Write the accepted learner-design decisions into the English guide.

The translation never runs alongside another edit under `docs/framework/`. The
residue work also touches chapters 02 and 06; whichever lands second rebases on
the first. Translating first is cheapest, because it depends on no decision.

## Opus-ready briefs

Each brief is complete when handed over with the render check. Both need the
user's acceptance of the named decisions first; this plan authorises neither.

**Render check.** It compiles the example recipes and one recipe per offer, and
hashes the capsule files from the worktree source. `tools/run.py` selects
committed main and would verify the wrong tree. Pass the examples directory
under its current name.

```sh
PYTHONPATH=src python3 - docs/framework/examples <<'EOF'
import hashlib, json, pathlib, sys
from jaxatari_harness.configuration import compile_run
from jaxatari_harness.capsules import render
configs = {path.name: json.loads(path.read_text())
           for path in sorted(pathlib.Path(sys.argv[1]).glob('*.json'))}
for offer in ('policy-tests', 'free', 'classic', 'instruments', 'hypotheses'):
    configs[offer] = {'task': {'game': 'seaquest'}, 'tools': offer,
                      'objective': {'metric': 'episode_return'}}
for name, config in configs.items():
    if 'task' in config:
        recipe = compile_run(config)
        print(name, recipe.sha256[:12], {file: hashlib.sha256(text.encode()).hexdigest()[:10]
                                         for file, text in sorted(render(recipe).items())})
EOF
```

### Brief 1: translate the framework guide

Needs decision B. Documentation only, so a cheaper model may take it.

**Goal.** The framework guide and the optional investigations read in English,
under English file names, and say exactly what the German says at `23f02191`.

**Files.** `docs/framework/` and `research/OPTIONAL_INVESTIGATIONS.md`, plus the
inbound links in `CONTRIBUTING.md`, `tools/README.md`,
`docs/CORE_CONSOLIDATION.md`, `docs/RUN_CONFIGURATION.md`,
`docs/SUPPORTED_CONDITIONS.md` and `docs/RUN_STORAGE.md` (the last links to the
anchor `#starts-und-reservierungen`). Rename with `git mv`;
`docs/framework/README.md` keeps its path:

| Now | Then |
|---|---|
| `01-forschungsmodell.md` | `01-research-model.md` |
| `02-rezepte.md` | `02-recipes.md` |
| `03-learner-werkzeuge.md` | `03-learner-tools.md` |
| `04-ausfuehrung-und-evidenz.md` | `04-execution-and-evidence.md` |
| `05-betrieb-und-portierung.md` | `05-operation-and-porting.md` |
| `06-codekarte.md` | `06-code-map.md` |
| `beispiele/` | `examples/` |
| `portierung-pilot.json`, `portierung-pilot-evaluation.json` | `porting-pilot.json`, `porting-pilot-evaluation.json` |

**Terms.** Rezept: recipe. Vertrag: contract. Angebot: offer. Abgabe:
submission. Lernziel: objective. Lernbudget: learning budget. Policytest: policy
test. Historie: history. Quellpaket: source package. Portierung: porting.
Vorhersage: prediction. Beleg: evidence. Learner, capsule, broker, start, panel,
freeze, assessment and all field names stay as they are.

**Commits.** One for the guide with its renames and links, one for the optional
investigations, then one that corrects two stale statements and nothing else:
the guide README says qualification with a real learner is open, though the
[pilot of 14 November](../redesign-live-qualification-20261114/README.md) is
recorded; the optional investigations name fixed default test lengths of 12K and
100K frames, though learners choose the length by default since `22755af6`.

**Acceptance checks.**

- The JSON examples are pure renames (`git diff -M --stat main` shows 100%
  similarity).
- The render check gives the recipe hashes of main: `free` `1b4a6a0885e3`,
  `fresh-classic` `fd7d13f807b8`, `hypotheses` `c594df7ece06`, `opencode-native`
  `29ba24f83fc8`, pilot `c18074862f2f`, `scalar` `aba96eeddefd`, `search`
  `8a2546b8e594`.
- Per chapter, the numbers and the backticked spans of the English text equal
  those of the German text after normalising number separators, apart from the
  renamed paths. Negations and limits are compared sentence by sentence.
- Every relative link and heading anchor in `README.md`, `CONTRIBUTING.md`,
  `tools/README.md` and `docs/` resolves, and no German path name remains
  outside dated records.

**Scope guards.** No edit under `research/`, `results/`, `archive/` or
`implementations/`. No change to `src/`, `tests/`, `configs/` or the content of
a JSON example. No claim added, removed, strengthened or weakened in the
translation commits. Do not edit `PROJECT_STATE.md`; report that its "(German)"
note and its "Documentation language" item are outdated.

**Escalate.** A German sentence whose meaning is unclear or contradicts the
source; any further stale statement (list it, do not fix it); any reference to
the old paths from code or run records.

### Brief 2: learner-facing text and the offer ladder

Needs decisions A1, A4, D1 and D2. Each change and each check below carries its
decision; implement and check only the accepted ones. Runs after Brief 1, so
that the guide is edited once and in English; if decision B is declined, edit
the German chapters under their current names.

**Goal.** Rights form three nested levels (A1), the journal levels are ordered
(A4), and `RUN.md` and `TOOLS.md` agree with what the broker enforces (D1, D2).
The guide states the result as present-tense fact.

**Files.** `src/jaxatari_harness/tool_offers.py`, `capsule_conditions.py`,
`broker.py` and `capabilities/journal.py`;
`tests/consolidation/test_experiment_contract.py` and `test_hypotheses_port.py`;
guide chapters 01, 02, 03 and 06.

**Changes.**

- A1: remove the `probe` operation: its entry in `tool_offers.py`, the broker
  method with its admission count and dispatch branch, its mention among the
  measured operations in `journal.py`, its line in `TOOLS.md`, and its uses in
  `test_hypotheses_port.py`. In chapter 01, remove broker probes from the
  `classic` row of the offer table and replace the paragraph on why the offers
  are no ranking by the three levels and their files; drop the `probe` row in
  chapter 03; add to chapter 02 that a comparison of `policy-tests` with
  an interactive offer sets `tests.mode: sync` and `feedback: trajectory` on
  both arms.
- A4: emit the journal request for `structured` as well, worded for the tool.
  Proposed: "Keep a research journal with the journal operations in TOOLS.md.
  Before a measurement, declare the question and your prediction. Afterward,
  record the observed result and the decision it informs."
- D1: `RUN.md` reads "Save your selected policy as policy.py or as a policy/
  directory (see TOOLS.md), then run `python finish.py`." Remove the matching
  note from chapter 06.
- D2: `TOOLS.md` states the limits on active test jobs and workers, names
  `python lab.py status` for every offer and `environment.limits()` for
  interactive offers. The numbers come from `Evaluations.WORKERS` and
  `Evaluations.MAX_ACTIVE_JOBS` (`capabilities/evaluations.py`, importable
  without the simulator and without loading a capsule module), not typed into
  the text.
- Guide only, chapter 01: the rule "The capsule states the conditions. Only
  `instructions` and `journal` ask for a way of working. Only the contract
  grants rights."; that instruction comparisons hold the offer fixed, because
  `repair` and `hypothesis` require the offers that ship their guides while
  every offer also runs with `instructions: free`; that the baseline `RUN.md`
  states only the task and the submission step. Chapter 03: that the capsule's
  `AGENTS.md` is the reading list and the launcher prompt names four of its six
  files.

**Acceptance checks.**

- All: render check before and after. Every recipe hash is unchanged. Capsule
  files differ only in `RUN.md` (A4, D1) and `TOOLS.md` (A1, D2), plus
  `run_conditions.py` for `classic` (A1). Attach the diff of the rendered texts
  to the report; the user confirms the wording.
- A1: a new assertion in `test_experiment_contract.py`: with synchronous tests
  and trajectory feedback, the operations of each offer contain those of the
  offer before it, and `classic`, `instruments` and `hypotheses` have the same
  operations. No reference to the `probe` operation remains in `src/`, `tests/`,
  `configs/scaffolds/templates/` or the guide.
- `tests/consolidation` passes with the installation interpreter, as described
  in `CONTRIBUTING.md`.

**Scope guards.** No contract field, schema version or recipe hash changes. No
change to the launcher prompt or any hash-pinned asset, to `GAME.md` or
`SCHEMA.md`, to feedback projections, budgets, accounting or the value of any
limit. No real learner, simulator or evaluation run. Do not edit
`PROJECT_STATE.md`; report that its "Learner design" item is ready to close and
that its sentence on three access levels then holds without qualification.

**Escalate.** Any use of the `probe` operation outside the files above (the
dated `configs/scaffolds/bindings/source-catalog-20261019.json` lists it for
earlier sources and stays as it is), or evidence that it does more than restore
and actions (A1 would then drop more than a convenience
and must stop). Any wish to reword learner-facing text beyond the sentences
above. A test that fails for a reason other than the change. Whether the changed
capsule text needs a live check before the first study is the user's decision.
