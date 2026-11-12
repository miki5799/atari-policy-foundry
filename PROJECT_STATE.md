# Current project state

## Research framework redesign candidate — 12 November 2026

The implementation on this branch has a single experiment contract, common
native-frame starts, fixed or fresh learning episodes, and independent
assessment. [Verification and historical crosswalk](research/jaxatari/coordination/framework-redesign-20261112/README.md).
This is a local candidate branch with synthetic evidence. The normal
installation still selects committed main.


## Current implementation — 6 November 2026

Recipes, scaffold resources and new run starts use the consolidated common core
on `main`. **New runs default to committed local main.** A small immutable source
snapshot is created automatically and reused; there is no ordinary package,
installation, family/game routing or profile-approval step.

Start with [the developer workflow](AGENT_START.md),
[configuration reference](docs/RUN_CONFIGURATION.md),
[supported research conditions](docs/SUPPORTED_CONDITIONS.md) and
[run storage/source selection](docs/RUN_STORAGE.md).
[Core map](docs/CORE_CONSOLIDATION.md).

- Shared game manuals/schema/metadata live in `configs/games/`; trusted bindings
  remain under `src/jaxatari_harness/environments/`.
- Twenty-two method presets and explicit parameter choices cover the learning
  contracts of 105 retained source declarations in the migration inventory.
  Instruments, repair,
  hypotheses, information arms, Codex contexts, OpenCode compositions and S/R
  search remain represented. Pi and technical qualification-only presets are
  outside current research support.
- Defaults: 7,200 seconds, 1M native learning frames. Model/reasoning default to
  Codex `gpt-6.1-sol` / `xhigh`; OpenCode presets retain their supported models.
  Budget, dynamics, learning distribution and final evaluation can be overridden.
- One flow resolves, validates, reserves, composes, learns and freezes. Final
  evaluation is independent and separately callable. External search shares
  registry/lifecycle/evaluator infrastructure and retains its candidate rules.
- The existing installation registry, all occupied seeds and historical result
  readers remain authoritative/available. No real reservation or active process
  was changed by this implementation. Historical reservations are not migrated
  into the new launcher or implicitly restarted.

[Implementation and acceptance evidence](research/jaxatari/coordination/runtime-recipe-consolidation-20261106/RESULT.md).
[Dead-code cleanup](research/jaxatari/coordination/runtime-dead-code-cleanup-20261106/RESULT.md)
removes duplicate public clients/panel logic, unused exporters/importers and
internal final-evaluation paths. Learners only learn/freeze; common independent
evaluation owns final starts. Held-finish and journal completion remain explicit.
Testing uses disposable installations, synthetic learners/environments and inert
policy-worker tests. No new real game, model or evaluation runs were performed.
Existing backend version/qualification constraints remain; this work is not a
new scientific validation of any method or game. Asterix's trusted substrate is
retained; its public manual/schema must be supplied before a new learner run.

## Recipe components — 8 November 2026

Presets compose shared tools, instructions, validation and learner components.
Ten budget/start variants are now explicit parameters; retired names have no
runtime aliases. The compiler remains the single resolver. Capsules receive
`CONDITIONS.md` and public client constants from the effective recipe, replacing
text rewriting and stale fixed budget/fold/horizon statements. Obsolete
natural-only/IQM final declarations leave active presets; historical evidence
is unchanged. No real runs or seed reservations were created.

[Changes and focused checks](research/jaxatari/coordination/recipe-components-20261108/RESULT.md).
This is component/parameter cleanup; it does not implement the separate learner
convergence decisions below.

## Consolidation follow-up — 7 November 2026

The next consolidation target includes the retained historical runs and
experiments. A simplified input format over old execution logic is insufficient:
retained learning conditions must be expressible and runnable through the common
framework so redundant historical launchers, runtime copies and format branches
can be retired. Past runs remain exploratory. Small documented divergences are
acceptable; exact old file layout, internal source pins and artifact formats are
not preservation requirements for this migration.

Historical artifacts may be relocated/restructured and old runtime copies may
be removed as part of that migration. Preserve honest original provenance,
existing outcomes and occupied seed claims; do not rewrite a past result as a
new execution. Existing active processes remain outside this work. Codex context
choices and other unresolved research options can be settled during migration.

The current step is a read-only source/run compatibility analysis, not migration
or new execution. It must distinguish shared-main configuration, finite porting
work, genuinely separate runtime implementations and missing evidence. Different
commits, routes, games, learner backends or method names alone do not justify
separate package tags. The 6 November implementation's historical-nonmigration
boundary above describes completed work, not this expanded target.

[Source compatibility audit](research/jaxatari/coordination/runtime-source-compatibility-20261107/RESULT.md)
finds no demonstrated permanent separate-tag need for the examined JAX families;
three OCAtari/ALE runs are a plausible independent runtime alternative. Current
main still needs historical configuration/data migration and bounded feature
ports; the audit is static evidence, not execution acceptance.

## Research scope

All existing runs and analyses are exploratory: useful for ideas and broad
research directions, without establishing controlled comparisons. Consolidation
preserves the remaining methods' tools, information and working rules; scientific
changes require explicit separate choices. Studies belong outside the framework.
A new minimal direct-LLM transport, additional agent backends and new search
strategies are not introduced here. Pi is not supported in this wave.

Current focus is restoring an understandable research workflow. Independent
learners still receive only fresh public capsules, with no historical findings.
Execution remains local to the designated research machine.

## Existing research records

Consult these only for their relevant question and dated scope:

- [Exploratory results](results/README.md), [run exports](results/runs/README.md)
  and [learning notes](results/learning-notes/README.md).
- [JAXAtari studies](research/jaxatari/studies/) and
  [dated analyses](research/jaxatari/analyses/).
- [Frozen-policy mod-transfer contract](research/jaxatari/evaluations/frostbite-mspacman-mod-transfer-20261027/README.md).
  Its recorded launch snapshot is not a current process-status claim; consult
  existing local evidence when explicitly reviewing it.
- [Batched evaluator analysis](research/jaxatari/analyses/batched-evaluator-20261027/REPORT.md)
  and [external-compute feasibility](research/jaxatari/analyses/external-compute-20261028/REPORT.md)
  remain analyses, not implemented/qualified runtime alternatives.
- [Historical paper procedures](docs/PAPER_SCAFFOLDS.md),
  [branch map](BRANCHES.md) and [source selections](implementations/README.md).

The previous long coordination overview is available in Git at
`7592634e6c79566ac249a192a1e16cd647f3c932:PROJECT_STATE.md`. Its old start routes,
installation requirements and launch snapshots are historical, not current
instructions. Detailed original records are retained at their existing paths.
The [consumed-panel ledger](consolidation/CONSUMED_PANELS.json) records research
claims; it supplements but never replaces the live shared registry.
