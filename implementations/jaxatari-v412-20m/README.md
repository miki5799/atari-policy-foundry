# v4.1.2-20M: experiment and repair tools

A learner builds a Python policy using public semantic observations, its own memory and a reusable development pool. It can branch from opaque checkpoints, compare actions and test predictions; the final policy runs in a separate restricted process.

**Source:** `v412-20m-three-bindings-20261007@67180a1e0e6458e02dcf59c3c2efeefb858d91ca`. This snapshot adds the retained Donkey Kong and King Kong bindings to v4.1.2-20M. Its configured learning cap is 7,200 seconds or 20M charged native frames, whichever is reached first. An explicit world model is optional.

## A short reading route

1. [Learner task](research/jaxatari/scaffolds/template/RUN.md) and [public API](research/jaxatari/scaffolds/template/TOOLS.md): what the agent receives and may do.
2. [Environment client](research/jaxatari/scaffolds/template/environment.py), [prediction instruments](research/jaxatari/scaffolds/template/instruments.py) and [repair tools](research/jaxatari/scaffolds/template/repair.py): the learner-facing implementation.
3. [Broker](research/jaxatari/scaffolds/common/broker.py) and [experiments](research/jaxatari/scaffolds/common/experiments.py): trusted requests, checkpoints, histories and charged work.
4. [Runtime](research/jaxatari/scaffolds/common/runtime.py) and [projection](research/jaxatari/scaffolds/common/projection.py): simulator steps and public observations.
5. [Supervisor](research/jaxatari/scaffolds/common/supervisor.py), [evaluations](research/jaxatari/scaffolds/common/evaluations.py) and [policy process](research/jaxatari/policy_process.py): freeze, isolation and final execution.

The source contains bindings for Donkey Kong, King Kong, Pong, Frostbite, Kangaroo, Montezuma's Revenge, Ms. Pac-Man and Seaquest. Schemas remain under `research/jaxatari/scaffolds/games/`; game manual bodies are deliberately absent. [Shared defaults](research/jaxatari/scaffolds/EXPERIMENT.json) are preparation values, not a launched run or a result.

## What this snapshot establishes

[SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) records byte-level source provenance. Tests and fixtures are retained for inspection; they were not run during curation. This is an incomplete source-reading package: capsule export needs the omitted manuals, and valid execution additionally needs the matching upstream runtime, assets, dependencies, private configuration, seed reservation and ledger. Runtime paths still assume the historical repository structure. Historical verification and result claims remain in their original branch records.

The copied source is unchanged, including its original prompt language. No policy was selected, modified or evaluated here, and no license is newly granted. Return to the [implementation comparison](../README.md).
