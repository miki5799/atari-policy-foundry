# Supported research conditions

These are method presets, not separate execution paths. A task chooses its game;
learner, budget, randomness/distributions and independent final evaluation are
resolved separately. Historical parameter presets remain selectable so their
conditions are explicit; they do not require another implementation.

This inventory is the acceptance boundary for consolidation. It maps 105
maintained declarations from source `7592634e6c79566ac249a192a1e16cd647f3c932`
to 32 shared method declarations. The previous catalog's 104 entries comprised
99 retained research entries plus five excluded Pi/technical-qualification
entries; six additional maintained source files were outside that catalog.

The machine-readable [migration inventory](../tests/consolidation/fixtures/method_inventory.json)
records every former profile, source identity, semantic-contract digest and,
where the old exporter supported it, the exact public capsule file hashes.
It is test evidence, never a launcher registry or compatibility map.
Tests compare tools, panels, information, contexts, working rules and completion;
new agreed default budgets are tested separately from original-byte parity.

## Tools and policy contracts

| Public API | Experiment space | Submitted policy |
|---|---|---|
| `baseline-a2` | Evaluation, interaction sessions and public history; no explicit clone/restore | Single Python file |
| `sessions-v3` | Sessions, asynchronous evaluation, checkpoints/restore and probes | Single Python file |
| `classic-v4` | Sessions/checkpoints, predictions and probes | Single Python file |
| `instruments-v412` | Sessions/checkpoints, instruments and repair cases | Python bundle |
| `hypotheses-v414` | Instruments/repair plus explicit hypothesis experiments | Python bundle |

Free and rollout presets further restrict interaction through an explicit
interaction contract; rollout cannot silently gain arbitrary session access.
Information arms restrict results through an explicit information contract.
Journals and termination/submission rules are method instructions/obligations,
not implied by the agent backend name.

## Complete retained preset map

Validation entries below give protected-fold count × starts per fold.
The linked instruction file is the base AGENTS/brief component; each declaration
also identifies RUN/TOOLS/public-client resources and sparse game overrides.
The migration inventory covers those overrides, including manual/schema variants.

| Preset / contract | API; learner/context | Information and instructions | Policy; selection | Validation and completion |
|---|---|---|---|---|
| [a2](../configs/methods/a2.json) | `baseline-a2`; codex / original | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [a3](../configs/methods/a3.json) | `baseline-a2`; codex / original | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [a31](../configs/methods/a31.json) | `baseline-a2`; codex / original | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [a32](../configs/methods/a32.json) | `baseline-a2`; codex / isolated | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [a32-deterministic](../configs/methods/a32-deterministic.json) | `baseline-a2`; codex / isolated | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | required none |
| [evaluate-blind](../configs/methods/evaluate-blind.json) | `baseline-a2`; codex / persistent isolated + completion | blind; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; current-submitted-policy | validation-a: 1×4; validation-b: 1×4; required validation-a×1, validation-b×1 |
| [evaluate-scalar](../configs/methods/evaluate-scalar.json) | `baseline-a2`; codex / persistent isolated + completion | scalar; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; current-submitted-policy | validation-a: 1×4; validation-b: 1×4; required validation-a×1, validation-b×1 |
| [evaluate-trajectory](../configs/methods/evaluate-trajectory.json) | `baseline-a2`; codex / persistent isolated + completion | trajectory; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; current-submitted-policy | validation-a: 1×4; validation-b: 1×4; required validation-a×1, validation-b×1 |
| [foundation-voluntary-journal](../configs/methods/foundation-voluntary-journal.json) | `baseline-a2`; codex / persistent isolated | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [free](../configs/methods/free.json) | `baseline-a2`; codex / isolated | free; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [free-broad8](../configs/methods/free-broad8.json) | `baseline-a2`; codex / isolated | free; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | required none |
| [free-deterministic](../configs/methods/free-deterministic.json) | `baseline-a2`; codex / isolated | free; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | required none |
| [free-fixed0](../configs/methods/free-fixed0.json) | `baseline-a2`; codex / isolated | free; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | required none |
| [opencode-journal](../configs/methods/opencode-journal.json) | `classic-v4`; opencode / integrated | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-82c4260f5a4d.md) | single-file; learner-submitted | model-validation: 2×4; promotion: 2×4; required none |
| [opencode-journal-compact](../configs/methods/opencode-journal-compact.json) | `classic-v4`; opencode / compact | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-82c4260f5a4d.md) | single-file; learner-submitted | model-validation: 2×4; promotion: 2×4; required none |
| [opencode-journal-full](../configs/methods/opencode-journal-full.json) | `classic-v4`; opencode / full | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-82c4260f5a4d.md) | single-file; learner-submitted | model-validation: 2×4; promotion: 2×4; required none |
| [opencode-native](../configs/methods/opencode-native.json) | `classic-v4`; opencode / legacy | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-08d3825c168b.md) | single-file; learner-submitted | model-validation: 2×4; promotion: 2×4; required model-validation×1, promotion×1; artifacts MODEL.md, FRONTIERS.md; stop conditional |
| [opencode-shell](../configs/methods/opencode-shell.json) | `classic-v4`; opencode / legacy | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-08d3825c168b.md) | single-file; learner-submitted | model-validation: 2×4; promotion: 2×4; required model-validation×1, promotion×1; artifacts MODEL.md, FRONTIERS.md; stop conditional |
| [rollout](../configs/methods/rollout.json) | `baseline-a2`; codex / isolated | rollout; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [rollout-broad8](../configs/methods/rollout-broad8.json) | `baseline-a2`; codex / isolated | rollout; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | required none |
| [rollout-deterministic](../configs/methods/rollout-deterministic.json) | `baseline-a2`; codex / isolated | rollout; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | required none |
| [rollout-fixed0](../configs/methods/rollout-fixed0.json) | `baseline-a2`; codex / isolated | rollout; [instructions](../configs/scaffolds/templates/AGENTS-3f5337e6a578.md) | single-file; learner-submitted | required none |
| [search-independent](../configs/methods/search-independent.json) | `baseline-a2`; codex / original | S independent; [instructions](../configs/scaffolds/templates/KINGKONG_BASE_BRIEF-20494fa87229.md) | single-file; external-best-V-mean-lowest-slot-tie | validation-a: 1×1; validation-b: 1×1; required none |
| [search-revision](../configs/methods/search-revision.json) | `baseline-a2`; codex / original | R own previous code + A feedback; [instructions](../configs/scaffolds/templates/KINGKONG_BASE_BRIEF-20494fa87229.md) | single-file; external-best-V-mean-lowest-slot-tie | validation-a: 1×1; validation-b: 1×1; required none |
| [v302](../configs/methods/v302.json) | `sessions-v3`; codex / original | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-d22d606b51f0.md) | single-file; learner-submitted | required none |
| [v4](../configs/methods/v4.json) | `classic-v4`; codex / original | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-08d3825c168b.md) | single-file; learner-submitted | model-validation: 2×4; promotion: 2×4; required model-validation×1, promotion×1; artifacts MODEL.md, FRONTIERS.md; stop conditional |
| [v412](../configs/methods/v412.json) | `instruments-v412`; codex / original | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-c11542c6069c.md) | python-bundle; learner-submitted | required none |
| [v412-deterministic](../configs/methods/v412-deterministic.json) | `instruments-v412`; codex / original | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-c11542c6069c.md) | python-bundle; learner-submitted | required none |
| [v414](../configs/methods/v414.json) | `hypotheses-v414`; codex / original | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-1e912f93c6db.md) | python-bundle; learner-submitted | required none |
| [v414-deterministic](../configs/methods/v414-deterministic.json) | `hypotheses-v414`; codex / original | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-1e912f93c6db.md) | python-bundle; learner-submitted | required none |
| [v512](../configs/methods/v512.json) | `classic-v4`; codex / original | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-08d3825c168b.md) | single-file; learner-submitted | model-validation: 1×4; promotion: 1×4; required model-validation×1, promotion×1; artifacts MODEL.md, FRONTIERS.md; stop conditional |
| [v52](../configs/methods/v52.json) | `classic-v4`; codex / original | method tool results; [instructions](../configs/scaffolds/templates/AGENTS-901fffe99683.md) | single-file; learner-submitted | promotion: 1×8; required none |

## Contexts and controllers

A2/A3/A3.1 preserve their original Codex context/instructions. A3.2 isolates the
private home, host skills/plugins and delegation while retaining manufacturer
model instructions. Foundation/current-completion presets retain persistent
private sessions, instrumentation and their actual working/finish rules. These
are explicit compositions of the existing adapters; the failed intermediate
context-audit flags are not another supported backend. Ordinary Codex can
explicitly select original/isolated context independently of its tool preset.

OpenCode retains shell, typed native tools, journal, and full/compact journal
contexts. Its frozen adapter currently supports its declared GPT-5.6 model set,
`xhigh`, and qualified CLI. Pi is removed from this support surface. A new minimal
agent prompt or a direct LLM API loop would be a separate future method choice.

S/R search uses four fresh generation contexts, no generation tools, private A2
and V3 starts, and the original selection/tie-break/failure rules. R alone
receives its own previous code and A-mean feedback. Final evaluation is now the
same independent protocol as other learners. No general search framework or
new candidate strategy is added.

## Games and randomness

Public documents are stored once under `configs/games/<game>/`; native variation
classification is game metadata. Donkey Kong, Kangaroo and Pong are currently
classified as effectively fixed; other retained public game bindings expose
native seed variation. Asterix's trusted substrate remains but has unknown
classification and no retained public manual/schema in this source set; supplying
those is required before a new learner start. This classification is project
configuration, not a new empirical claim from this maintenance task.

Existing public information differences survive as centrally stored game document
variants, referenced by the affected method data. No method×game directory is
created. New games use canonical GAME/SCHEMA components. The trusted projection
and action mapping stay game-specific until an explicitly separate contract
change; consolidation does not alter their observation semantics.

Sticky actions, native variation and startup perturbations remain distinct.
Learning breadth and evaluation count/distribution can be set independently.
Explicit changes may legitimately change public conditions; the generated capsule
records them without copying an entire scaffold.

The older final-scoring/seed declarations remain in preset source data as method
inventory evidence. New evaluations use the independent protocol described in
[the configuration reference](RUN_CONFIGURATION.md); old result bytes and
historical estimands are unchanged. Technical capacities are centrally generated,
not new method variants. No claim of scientific equivalence follows from matching
resources and contracts alone.
