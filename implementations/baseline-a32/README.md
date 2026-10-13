# Baseline A3.2: a smaller learning interface

A learner receives a neutral policy task, public semantic observations, trajectory history and development evaluations. It writes a single Python policy without public checkpoint/restore, prediction-test or repair helpers. Protected development folds constrain reuse before final evaluation.

**Source:** `jaxatari-baseline-A3.2@5bf7f669a7a6cdc128c3db3031f3c51c844e436e`. The learning cap is 7,200 seconds or 1M charged native frames. A3.2 retains A3's game protocol and adds a version-specific isolated Codex startup context and pinned model catalog. Its frame budget differs from the v4.1.2-20M snapshot.

## A short reading route

1. [Learner task](research/jaxatari/scaffolds/template/RUN.md) and [public API](research/jaxatari/scaffolds/template/TOOLS.md): the compact starting contract.
2. [Environment client](research/jaxatari/scaffolds/template/environment.py), [broker](research/jaxatari/scaffolds/common/broker.py) and [fold rules](research/jaxatari/scaffolds/common/folds.py): interactive access, public history and protected evaluations.
3. [Runtime](research/jaxatari/scaffolds/common/runtime.py) and [projection](research/jaxatari/scaffolds/common/projection.py): action execution and observation boundary.
4. [Learner context](research/jaxatari/scaffolds/common/learner_context.py) and [supervisor](research/jaxatari/scaffolds/common/supervisor.py): isolated startup, accounting and final freeze.
5. [Evaluations](research/jaxatari/scaffolds/common/evaluations.py) and [policy process](research/jaxatari/policy_process.py): restricted policy execution and result handling.

The exporter accepts Donkey Kong, Ms. Pac-Man, Frostbite, Seaquest, Kangaroo and King Kong. Per-game configuration and schemas remain under `research/jaxatari/scaffolds/games/`. Inherited Pong and Montezuma configuration files also remain byte-identical for provenance; their presence does not add them to the exporter's supported game list. Game manual bodies are absent.

## What this snapshot establishes

[SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) records byte-level source provenance. The historical model catalog is an omitted execution input; its exact source blob and hash are recorded in the manifest. It is not a current model recommendation. Tests and fixtures are retained for inspection and were not run during curation.

This is an incomplete source-reading package: capsule export needs the omitted manuals; valid execution also needs the matching upstream runtime, assets, dependencies, private configuration, seed reservation and ledger. Runtime paths and startup options retain their historical assumptions. Historical verification and result claims remain in their original branch records. No policy was selected, modified or evaluated here, and no license is newly granted. Return to the [implementation comparison](../README.md).
