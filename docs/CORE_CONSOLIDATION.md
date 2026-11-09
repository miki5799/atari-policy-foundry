# Common runtime

The current core has one configuration compiler, one source selector and one
registered lifecycle. Its implementation lives in `src/jaxatari_harness/`.

```mermaid
flowchart LR
  C[Grouped run configuration] --> R[Resolve defaults and method contract]
  M[Committed local main or explicit tagged package] --> S[Immutable shared snapshot]
  S --> R
  R --> V[Basic validation]
  V --> A[Registry and allocations]
  A --> P[Compose capsule and private context]
  G[One set of game documents and binding] --> P
  T[Generic method components] --> P
  P --> L[Agent or external generator controller]
  L --> F[Freeze selected policy]
  F --> E[Independent evaluation]
  F --> X[Close and archive]
  E --> X
```

| Responsibility | Source |
|---|---|
| Public entry and source dispatch | `tools/run.py`, `tools/evaluate.py`, `launcher.py`, `runtime_package.py` |
| Research defaults and supported combinations | `configuration.py`, `recipes.py`, `configs/methods/` |
| Game metadata/manual/schema | `configs/games/<game>/` |
| Trusted simulator projection/action binding | `environments/runtime.py`, `environments/projection.py` |
| Shared capsule components and private context resources | `configs/scaffolds/templates/`, `configs/learners/shared/`, `resources.py`, `capsules.py` |
| Reservation and shared evidence | `preparation.py`, `storage.py`, `run_metadata.py` |
| Learning/freeze | `autonomous.py`, `controllers/search.py`, existing backend adapters/Broker |
| Independent evaluation | `assessments.py`, `evaluation.py`, `evaluation_foundation.py` |
| Local capacity, closure and archives | `operations.py`, `terminal.py`, `archival.py`, `sqlite_archive.py`, `hf_archive.py` |

Agentic learners decide their own experiments. The external S/R controller
instead owns candidate generation, permitted feedback and selection. Both use
the same sources, registry, capsule resources, policy runner and final evaluator.
The search adapter remains a tool-free Codex turn with its original K4, fresh
contexts, A2/V3, feedback, opportunity-debit and tie-break rules. A thinner direct
LLM transport is not introduced by this consolidation.

Public Python clients execute from the composed capsule templates; the core
does not maintain a second client implementation. Development panels use
`contracts/panels.py`. Learner adapters do not receive final evaluators or final
starts; `assessments.py` owns that boundary. OpenCode uses its JavaScript context
projection directly.

The 22 retained presets and explicit parameter choices cover the learning
contracts of all 105 maintained source declarations in the migration inventory.
Methods compose shared tools, instructions, validation and learner components.
The capsule receives one generated conditions document and client constants.
The earlier five Pi/technical-qualification catalog entries
are excluded from research support. Presets share executable paths; game
exceptions are data in their contracts. Historical manual/schema wording variants
remain centrally under the corresponding game so consolidation does not silently
change its information offer. There are no game×scaffold asset directories or
manually registered profile files.

See [developer workflow](../AGENT_START.md), [configuration reference](RUN_CONFIGURATION.md),
[supported conditions](SUPPORTED_CONDITIONS.md), [storage](RUN_STORAGE.md), and
[implementation acceptance](../research/jaxatari/coordination/runtime-recipe-consolidation-20261106/RESULT.md).
