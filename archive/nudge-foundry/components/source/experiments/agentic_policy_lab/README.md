# Agentic Policy Lab

This directory implements the smallest useful version of the policy-learning
loop described in `experiments/AGENTIC_POLICY_LEARNING_IDEA_CATALOG.md`:

```text
coding agent writes a semantic Python policy with typed holes
-> adaptive search grounds the holes on common seeds
-> optional cheap diagnostics are audited against complete behavior
-> every raw episode and sparse failure event enters SQLite
-> a compact evidence packet identifies gains and recurring counterexamples
-> the agent either retains the result or creates a structural sketch revision
```

It is deliberately not a policy DSL, an Atari wrapper, or a training framework.
A policy remains ordinary Python and an environment integration is one callback:

```python
def episode(policy, seed: int, max_steps: int | None) -> EpisodeResult:
    ...
```

The callback must run from reset and report whether it reached natural
termination, backend truncation, or an explicit guard. Search metadata and seed
roles are never passed into the policy.

## Implemented ideas

- `SK-01`: `RealHole`, `IntHole`, `ChoiceHole`, and `BoolHole`;
- `GR-01`: Sobol exploration followed by GP search for numeric sketches or an
  ExtraTrees uncertainty ensemble for mixed sketches;
- `GR-02`: transfer-gated common-seed racing; complete panels are the default
  when a cheaper fidelity has not demonstrated predictive validity;
- `ME-01/02/06`: idempotent runs, episodes, sparse events, and replayable
  regression panels in SQLite;
- `EV-01/02/04`: robust objectives, generic failure clustering, and an explicit
  validation gate;
- `SK-03` and `PR-01/02/04`: an operational plateau decision and compact
  Markdown/JSON evidence for structural revision.

The four fixed frontier databases proposed as `EV-03` were pruned. They would
duplicate the registry before domain-specific behavioral descriptors exist.
The evidence packet instead computes four lightweight Pareto views over the
common search panel. These can become persistent archives only when a real use
case demonstrates value.

## Smoke run

The bundled pilot tests interaction under sticky actions; it is not presented
as an Atari score:

```bash
.venv/bin/python -m experiments.agentic_policy_lab.demo \
  --output out/agentic_policy_lab/demo
```

It creates `runs.sqlite3`, `evidence.json`, and `EVIDENCE.md`. Repeating the
same command reuses the exact completed episode panels rather than spending
interactions again.

The first real integration grounds an existing RGB-only River Raid controller
from its independent discovery workspace:

```bash
PYTHONDONTWRITEBYTECODE=1 \
MPLCONFIGDIR=/private/tmp/river-raid-pipeline-mpl \
.venv/bin/python -m experiments.agentic_policy_lab.river_raid
```

See `PORTFOLIO_PILOTS.md` for the consolidated River Raid, Bank Heist, Venture,
Beam Rider, and Pitfall results. Every fixed step-prefix proxy failed its
transfer audit, while the typed-sketch pipeline produced both useful gains and
honest null results.

## Real environment integration

1. Declare only uncertain causal quantities as holes. Do not expose every
   literal.
2. Build a fresh policy instance for each episode through `Sketch.build`.
   `Sketch.revision` and `EvaluationRunner.evaluator_id` are explicit cache
   boundaries: bump them whenever policy semantics or episode evaluation code
   changes. The framework does not guess which external source files affect a
   callback.
3. Adapt the existing complete-episode runner into `EpisodeResult`. Store clips
   or traces as artifact paths; never put frames into SQLite.
4. Rank on complete target-dynamics panels unless a cheaper fidelity has first
   demonstrated transfer on paired candidates. Short diagnostics may guide
   representation discovery, but cannot prune merely because they are cheap.
   Simplified results remain visibly marked and never become performance claims.
5. Freeze disjoint `SeedPanels` in the evaluator. Undeclared seeds and seeds in
   the wrong role are rejected. Search accepts only `SEARCH` or `DIAGNOSTIC`
   panels; validation additionally requires `permit_validation=True` after
   freezing the sketch and configuration.
6. Feed `EVIDENCE.md`, the current policy, and the environment contract into the
   next coding-agent turn. If the plateau rule fires, revise a limiting layer
   instead of widening the same sweep.

Each real adapter loads its policy and environment read-only from an explicit
workspace path. It hashes those sources into the sketch and evaluator identity
and writes all new evidence under this repository's `out/` directory. It never
modifies the source discovery workspace.

## Design boundaries

- No optimizer base class enters policy code.
- No raw frames or RAM are stored in the database.
- No hidden validation calls occur during grounding.
- No claim is inferred from a partial/guarded episode.
- No universal grammar, world model, or neural residual is included yet.
- Parameter correlation in the evidence packet is an attention signal, not a
  causal claim.

The five-pilot portfolio makes the next feature concrete: temporal object
tracking plus sticky-action belief, followed by a closed-loop option and local
action-response model. Bank Heist is the preferred first integration because
its unresolved failures jointly require topology, pursuit state, memory, and
observable option termination.
