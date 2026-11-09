# Supported research conditions

These are method presets, not separate execution paths. A task chooses its game;
learner, budget, randomness/distributions and independent final evaluation are
resolved separately. Budget and start-distribution variants use explicit configuration fields rather
than additional names.

This inventory is the acceptance boundary for consolidation. It maps 105
maintained declarations from source `7592634e6c79566ac249a192a1e16cd647f3c932`
to 22 shared method presets and explicit parameter choices. The previous catalog's 104 entries comprised
99 retained research entries plus five excluded Pi/technical-qualification
entries; six additional maintained source files were outside that catalog.

The machine-readable [migration inventory](../tests/consolidation/fixtures/method_inventory.json)
records every former profile, source identity, semantic-contract digest and,
where the old exporter supported it, the exact public capsule file hashes.
It is test evidence, never a launcher registry or compatibility map.
The original byte inventory remains historical evidence. Current tests compare
learning contracts through [explicit migration inputs](../tests/consolidation/fixtures/preset_migration.json),
including equivalent available-start caps and retained-job protocols. Generated
conditions and cleaned templates intentionally change capsule bytes; budget and
final-scoring changes are explicit, with no scientific-equivalence claim.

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

Validation entries below give protected-fold count × starts per fold. Each
method selects shared `tools`, `instructions`, `validation` and `learner`
components. The instruction links show research strategy; run-specific
conditions are generated separately in `CONDITIONS.md`.

| Preset | Tools; learner | Research instructions | Protected validation; completion |
|---|---|---|---|
| [a2](../configs/methods/a2.json) | `baseline-a2`; `codex_original` | [a2](../configs/scaffolds/templates/RUN-a2.md) | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [a3](../configs/methods/a3.json) | `baseline-a2`; `codex_original` | [a3](../configs/scaffolds/templates/RUN-a2.md) | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [a32](../configs/methods/a32.json) | `baseline-a2`; `codex_isolated` | [a3](../configs/scaffolds/templates/RUN-a2.md) | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [evaluate-blind](../configs/methods/evaluate-blind.json) | `baseline-a2`; `codex_information` | [evaluate_blind](../configs/scaffolds/templates/RUN-evaluate-blind.md) | validation-a: 1×4; validation-b: 1×4; required validation-a×1, validation-b×1; held finish |
| [evaluate-scalar](../configs/methods/evaluate-scalar.json) | `baseline-a2`; `codex_information` | [evaluate_blind](../configs/scaffolds/templates/RUN-evaluate-blind.md) | validation-a: 1×4; validation-b: 1×4; required validation-a×1, validation-b×1; held finish |
| [evaluate-trajectory](../configs/methods/evaluate-trajectory.json) | `baseline-a2`; `codex_information` | [evaluate_blind](../configs/scaffolds/templates/RUN-evaluate-blind.md) | validation-a: 1×4; validation-b: 1×4; required validation-a×1, validation-b×1; held finish |
| [foundation-voluntary-journal](../configs/methods/foundation-voluntary-journal.json) | `baseline-a2`; `codex_foundation` | [foundation_voluntary_journal](../configs/scaffolds/templates/RUN-foundation-voluntary-journal.md) | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [free](../configs/methods/free.json) | `baseline-a2`; `codex_isolated` | [a3](../configs/scaffolds/templates/RUN-a2.md) | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [opencode-journal](../configs/methods/opencode-journal.json) | `classic-v4`; `opencode_journal` | [opencode_journal](../configs/scaffolds/templates/RUN-opencode-journal.md) | model-validation: 2×4; promotion: 2×4; exact candidate: model-validation×1, promotion×1; resolved journal; accepted submit |
| [opencode-journal-compact](../configs/methods/opencode-journal-compact.json) | `classic-v4`; `opencode_journal_compact` | [opencode_journal](../configs/scaffolds/templates/RUN-opencode-journal.md) | model-validation: 2×4; promotion: 2×4; exact candidate: model-validation×1, promotion×1; resolved journal; accepted submit |
| [opencode-journal-full](../configs/methods/opencode-journal-full.json) | `classic-v4`; `opencode_journal_full` | [opencode_journal](../configs/scaffolds/templates/RUN-opencode-journal.md) | model-validation: 2×4; promotion: 2×4; exact candidate: model-validation×1, promotion×1; resolved journal; accepted submit |
| [opencode-native](../configs/methods/opencode-native.json) | `classic-v4`; `opencode_native` | [opencode_native](../configs/scaffolds/templates/RUN-opencode-native.md) | model-validation: 2×4; promotion: 2×4; required model-validation×1, promotion×1; files MODEL.md, FRONTIERS.md; conditional STOP |
| [opencode-shell](../configs/methods/opencode-shell.json) | `classic-v4`; `opencode_shell` | [opencode_shell](../configs/scaffolds/templates/RUN-opencode-shell.md) | model-validation: 2×4; promotion: 2×4; required model-validation×1, promotion×1; files MODEL.md, FRONTIERS.md; conditional STOP |
| [rollout](../configs/methods/rollout.json) | `baseline-a2`; `codex_isolated` | [a3](../configs/scaffolds/templates/RUN-a2.md) | validation-a: 2×4; validation-b: 2×4; required validation-a×1, validation-b×1 |
| [search-independent](../configs/methods/search-independent.json) | `baseline-a2`; `codex_toolfree` | [search_independent](../configs/scaffolds/templates/KINGKONG_BASE_BRIEF-search-independent.md) | validation-a: 1×1; validation-b: 1×1; required none |
| [search-revision](../configs/methods/search-revision.json) | `baseline-a2`; `codex_toolfree` | [search_independent](../configs/scaffolds/templates/KINGKONG_BASE_BRIEF-search-independent.md) | validation-a: 1×1; validation-b: 1×1; required none |
| [v302](../configs/methods/v302.json) | `sessions-v3`; `codex_original` | [v302](../configs/scaffolds/templates/RUN-v302.md) | none; required none |
| [v4](../configs/methods/v4.json) | `classic-v4`; `codex_original` | [v4](../configs/scaffolds/templates/RUN-v4.md) | model-validation: 2×4; promotion: 2×4; required model-validation×1, promotion×1; files MODEL.md, FRONTIERS.md; conditional STOP |
| [v412](../configs/methods/v412.json) | `instruments-v412`; `codex_original` | [v412](../configs/scaffolds/templates/RUN-v412.md) | none; required none |
| [v414](../configs/methods/v414.json) | `hypotheses-v414`; `codex_original` | [v414](../configs/scaffolds/templates/RUN-v414.md) | none; required none |
| [v512](../configs/methods/v512.json) | `classic-v4`; `codex_original` | [v512](../configs/scaffolds/templates/RUN-v512.md) | model-validation: 1×4; promotion: 1×4; required model-validation×1, promotion×1; files MODEL.md, FRONTIERS.md; conditional STOP |
| [v52](../configs/methods/v52.json) | `classic-v4`; `codex_original` | [v52](../configs/scaffolds/templates/RUN-v52.md) | promotion: 1×8; required none |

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

Older `natural-only`, IQM and auxiliary final-panel declarations remain only in
historical evidence, not active preset data. New evaluations use the independent protocol described in
[the configuration reference](RUN_CONFIGURATION.md); old result bytes and
historical estimands are unchanged. Technical capacities are centrally generated,
not new method variants. No claim of scientific equivalence follows from matching
resources and contracts alone.

## Component ownership

- Tools own client code, policy format, capabilities and matching API guidance.
- Instructions own research strategy, artifact obligations and optional journals.
- Validation owns reusable/protected groups, prerequisites and required folds.
- Learner components own supported backend/context compositions and trusted inputs.
- Game documents and bindings remain shared game resources. Run parameters resolve
  after composition; public conditions are generated once from that resolved recipe.

Only supported presets expose these compositions. New research combinations can
be added deliberately without restoring historical name branches. External search
retains its own controller; this step does not integrate new search strategies or
choose the broader A3.2/Free/Foundation convergence discussed separately.
