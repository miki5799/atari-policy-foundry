# Agentic Policy Learning Idea Catalog

## Purpose

This is the canonical catalog for ideas arising from the autonomous Atari
policy-discovery experiments. It consolidates the pipeline analysis, policy
sketching, model-based learning, symbolic planning, Bayesian grounding, memory,
and neural-residual proposals into one reference.

Each idea has a stable ID. Future plans, experiments, commits, and reports
should refer to these IDs rather than restating the idea under a new name.

The catalog also selects a deliberately small first implementation. The initial
goal is not a universal synthesis or world-model framework. It is to make the
existing coding-agent loop computationally cumulative and to move uncertain
grounding work out of the LLM's manual source-editing loop.

Related diagnosis:
`experiments/AGENTIC_POLICY_LEARNING_PIPELINE_ANALYSIS.md`.

## Implementation status (2026-08-29)

The first vertical slice is implemented in
`experiments/agentic_policy_lab/`. It includes typed holes, canonical sketch and
configuration identities, disjoint seed panels, an idempotent SQLite evidence
registry, robust objectives, Sobol plus GP/ExtraTrees grounding,
transfer-audited fidelity stages, sparse counterexample clustering, an
operational plateau rule, and compact Markdown/JSON evidence packets.

An executable sticky-action control pilot validates the mechanics without being
presented as an Atari result. With 24 candidates it improved common-panel robust
utility from -10.11 for the deliberately weak default to 84.79, and the best
promoted full-horizon candidate reached 212.06. The exact rerun reused the same
126 stored episodes and produced the same configuration and summaries.

Two planned branches were pruned or postponed after implementation:

- Persisting four separate frontier archives (`EV-03`) added schema and policy
  without evidence of reuse. The evidence packet computes four lightweight
  Pareto views over comparable common-seed candidates instead. Persistence can
  be added when domain-specific behavioral descriptors justify it.
- River Raid was absent from the NUDGE checkout during core implementation, so
  no placeholder Atari result was created. Its independent discovery workspace
  was subsequently located and attached read-only through the generic
  three-argument episode callback described below.

Five real visual Atari pilots are now complete: River Raid, Bank Heist, Venture,
Beam Rider, and Pitfall. They produced exploratory improvements in River Raid,
Bank Heist, and Pitfall, and decision-relevant null results in Venture and Beam
Rider. No validation seeds were used. The portfolio establishes temporal state,
sticky-action belief, and closed-loop options as the next shared implementation
slice rather than another broad parameter sweep.

### First real pilot: River Raid

The RGB-only River Raid integration is now complete. Fourteen joint
configurations were evaluated on two guarded diagnostic seeds and five promoted
candidates on three complete target-dynamics search seeds. The first
ExtraTrees-proposed configuration improved complete-search robust utility from
2032.25 to 2142.67 and the lower quartile from 1815 to 2040, but improved mean
by only 0.75%; it remains an exploratory frontier and validation was not spent.

The more important result was negative: the 350-step diagnostic utility had
rank correlation `-0.051` with complete utility among finalists, and its winner
ranked last end to end. `GR-02` is therefore revised: a cheap fidelity is not a
default entitlement to prune. The evidence packet now measures transfer, and an
unreliable proxy blocks further budget until its horizon or signal changes. The
fixed River Raid 350-step partial-return stage is pruned.

Detailed record:
`experiments/agentic_policy_lab/RIVER_RAID_PILOT.md`.

### Cross-environment portfolio

The four follow-up pilots strengthened the River Raid fidelity diagnosis. Fixed
step-prefix utility had complete-episode rank correlation `0.000` in Venture,
`-0.029` in Bank Heist, `-0.257` in Beam Rider, and `-0.143` in Pitfall. Together
with River Raid's `-0.051`, arbitrary prefix racing failed in every tested
environment. `GR-02` is now conditional: a proposed cheap fidelity must pass a
paired transfer audit before it can eliminate candidates. Complete common panels
remain the fallback.

Typed sketches nevertheless found useful end-to-end branches. Bank Heist
improved exploratory robust utility by 19%, and Pitfall's two jointly grounded
visual option boundaries improved utility from 3,158.1 to 6,702.5 while reaching
eight more scenes on average. Venture exposed an inactive option and Beam Rider
correctly retained its exact incumbent. These results support the substrate
without implying that every sketch should be optimized further.

Consolidated record:
`experiments/agentic_policy_lab/PORTFOLIO_PILOTS.md`.

## Guiding architecture

The long-term architecture is:

```text
coding agent proposes semantic state, policy sketch, options, and constraints
    ↓
typed holes identify what remains uncertain
    ↓
automatic grounding fits parameters and small structural choices
    ↓
structured trajectories and counterexamples accumulate evidence
    ↓
learned probabilistic models predict action, object, and option outcomes
    ↓
symbolic/model-based policy plans under uncertainty
    ↓
neural residuals capture systematic errors that remain
    ↓
counterexamples return control to the coding agent when structure is wrong
```

The intended division of labor is:

- **Coding agent:** semantics, decomposition, new representations, structural
  hypotheses, readable code, interpretation of counterexamples.
- **Optimizer/synthesizer:** numeric grounding, bounded choices, robust search,
  falsification within a declared sketch.
- **Learned models:** uncertain perception, dynamics, option outcomes, and
  long-term value.
- **Evaluation framework:** provenance, target-dynamics evidence, branch
  comparison, regression, and held-out validation.

## Priority scale

- **Now:** high expected leverage and small enough for the first vertical slice.
- **Next:** important and enabled by the first slice.
- **Later:** promising, but premature before the data and evaluation substrate.
- **Research:** scientifically valuable, larger or less certain.

Effort is relative:

- **S:** a focused implementation of a few files and tests;
- **M:** a multi-component feature or environment integration;
- **L:** a substantial learning subsystem;
- **XL:** a research program.

## Catalog overview

| ID | Idea | Category | Priority | Effort | First-slice status |
|---|---|---|---:|---:|---|
| SK-01 | Typed policy holes | Program sketches | Now | S | selected |
| SK-02 | Conditional and structural holes | Program sketches | Next | M | schema-ready only |
| SK-03 | Counterexample-guided sketch revision | Program synthesis | Now | S/M | selected, agent-facing |
| SK-04 | Typed controller grammar | Program synthesis | Later | L | deferred |
| SK-05 | Sketch-to-program distillation | Program synthesis | Later | M/L | deferred |
| GR-01 | Robust automatic grounding | Optimization | Now | M | selected |
| GR-02 | Transfer-gated fidelity racing | Optimization | Now | S/M | implemented; arbitrary prefixes pruned |
| GR-03 | Joint sensitivity and robust-region analysis | Optimization | Next | M | planned extension |
| GR-04 | Quality-diversity policy population | Optimization | Later | L | deferred |
| ME-01 | Typed run and episode registry | Memory | Now | S/M | selected |
| ME-02 | Event and counterexample store | Memory | Now | M | selected |
| ME-03 | Semantic world memory | Memory | Next | M | deferred until schema evidence |
| ME-04 | Procedural option memory | Memory | Next | M | deferred until option API |
| ME-05 | Explicit uncertainty memory | Memory | Next | M | partially represented in schema |
| ME-06 | Behavioral regression memory | Memory | Now | S/M | selected minimally |
| ST-01 | Generic multi-frame object tracking | State | Next | M/L | second vertical slice |
| ST-02 | Sticky-action and motion belief state | State | Next | M | second vertical slice |
| ST-03 | Visual place graph | State | Next | M/L | navigation-game slice |
| ST-04 | Representation tournament | State | Later | L | deferred |
| ST-05 | Recurrent latent state | State | Research | L/XL | deferred |
| MB-01 | Action-response system identification | Model-based | Next | M | second vertical slice |
| MB-02 | Object-centric dynamics model | Model-based | Next | M/L | second/third slice |
| MB-03 | Probabilistic option model | Model-based | Next | M | after option API |
| MB-04 | Symbolic model-predictive control | Model-based | Next | M/L | after MB-01/02 |
| MB-05 | Learned latent/video world model | Model-based | Research | XL | explicitly deferred |
| OP-01 | Closed-loop option interface | Hierarchy | Next | M | first major extension |
| OP-02 | Macro-to-option conversion | Hierarchy | Next | M | after OP-01 |
| OP-03 | Topological option planning | Hierarchy | Next | M/L | after ST-03/MB-03 |
| NR-01 | Neural value residual | Neural residual | Later | M/L | preferred first neural residual |
| NR-02 | Neural dynamics residual | Neural residual | Later | M/L | after MB-01/02 |
| NR-03 | Temporal perception residual | Neural residual | Later | M/L | after ST-01 |
| NR-04 | Gated action/option residual | Neural residual | Research | L | deferred |
| EV-01 | Robust objective and raw distribution reporting | Evaluation | Now | S | selected |
| EV-02 | Automatic failure/stall clustering | Evaluation | Now | M | selected minimally |
| EV-03 | Four frontier archives | Evaluation | Later | S/M | persistent archives pruned; computed views retained |
| EV-04 | Strict search/validation lifecycle | Evaluation | Now | S | selected |
| EV-05 | Model calibration and prediction regression | Evaluation | Next | M | after models |
| EV-06 | Fidelity transfer audit | Evaluation | Now | S | implemented |
| PR-01 | Operational plateau escalation | Prompt/agent | Now | S | selected |
| PR-02 | Causal hypothesis contracts | Prompt/agent | Now | S | selected |
| PR-03 | Uncertainty declarations | Prompt/agent | Next | S | schema-ready |
| PR-04 | Compact generated evidence packets | Agent tooling | Now | M | selected minimally |
| PR-05 | Autonomous experiment-budget allocation | Agent tooling | Later | M/L | deferred |

## Program sketches and synthesis

### SK-01 — Typed policy holes

**Problem:** Coding agents currently guess and manually sweep uncertain values.
The resulting constants have weak provenance and interacting parameters are
usually optimized one at a time.

**Idea:** A policy sketch declares typed holes independently from policy logic:

```python
HOLES = {
    "danger_horizon": IntHole(4, 40, default=16),
    "risk_limit": RealHole(0.01, 0.40, default=0.10),
    "fire_mode": ChoiceHole(["continuous", "pulsed", "opportunistic"]),
    "use_target_tracking": BoolHole(default=True),
}
```

Materializing a configuration creates one ordinary runnable policy. The policy
receives no search metadata or seed.

**Why now:** It is simple, environment-independent, and immediately removes a
large class of manual LLM work.

**Important constraint:** Do not expose every literal. Holes must represent
uncertain causal quantities or bounded mechanisms. Unrestricted hole creation
would merely move source-code complexity into the search space.

### SK-02 — Conditional and structural holes

Support holes that exist only when a mechanism is active:

```text
if use_target_tracking:
    tracking_horizon
    association_radius
```

Small structural choices may choose among implementations with a shared
contract. This is useful for classifiers, continuation policies, aggregations,
and option-selection rules. General source-code synthesis is explicitly outside
this idea.

### SK-03 — Counterexample-guided sketch revision

Grounding searches within a fixed sketch. If a recurring failure cluster cannot
be solved anywhere in the search space, the framework produces a compact
counterexample packet and returns control to the coding agent.

The agent must decide whether the defect is in:

- perception;
- temporal state or belief;
- dynamics;
- option/action abstraction;
- objective;
- policy structure.

The revised sketch becomes a new branch with the old branch retained. This is a
practical CEGIS loop without requiring a complete formal specification.

### SK-04 — Typed controller grammar

A future grammar could include predicates, memory variables, state-machine
transitions, options, risk tests, and planner calls. Genetic programming,
enumerative synthesis, or LLM-guided mutation could search it. Defer until real
sketch histories reveal which constructs recur.

### SK-05 — Sketch-to-program distillation

After a planner, optimizer, or residual policy becomes strong, compress it into
a smaller rule list, decision tree, finite-state machine, or policy sketch.
Distillation is a deployment/formalization step, not an early learning
constraint.

## Grounding and optimization

### GR-01 — Robust automatic grounding

Search numeric and small categorical holes jointly. Use the dependencies already
available in NUDGE:

- Sobol or Latin-hypercube proposals from SciPy for broad initial coverage;
- Gaussian-process Bayesian optimization for modest all-numeric spaces;
- random-forest/ExtraTrees surrogate proposals for mixed spaces;
- exhaustive enumeration for genuinely small categorical spaces.

The framework should expose a common proposer interface, so a later Optuna,
SMAC, CMA-ES, or external optimizer can be added without changing sketches.

The optimizer returns:

- every evaluated configuration and raw episode distribution;
- best robust utility;
- Pareto candidates for return, tail risk, and coverage;
- parameter sensitivity or surrogate importance;
- whether the optimum appears broad or isolated.

### GR-02 — Transfer-gated fidelity racing

A cheap fidelity is a learned instrument, not a default entitlement to prune.
Before using one for successive halving:

1. evaluate a small, diverse common candidate panel at both the proposed cheap
   fidelity and the complete target outcome;
2. measure rank correlation, early-winner recall, and whether the stopping rule
   actually includes the delayed mechanism being optimized;
3. permit elimination only when transfer is sufficient for the intended search;
4. otherwise rank on complete episodes or redesign the diagnostic around a
   policy-visible event or capability boundary;
5. freeze the sketch and selected configuration before touching validation.

Guarded outcomes remain diagnostics, never performance milestones. More seeds
cannot rescue a horizon that excludes the relevant causal behavior. All five
initial Atari step-prefix proxies failed this gate, so arbitrary partial-return
racing is currently pruned.

### GR-03 — Sensitivity and robust regions

The best single point may exploit sticky-action luck. Estimate local sensitivity,
bootstrap seed variation, and prefer a stable parameter region whose lower
confidence performance is strong. Parameters with flat response can later be
removed from the sketch.

### GR-04 — Quality-diversity policy population

Maintain elites across behavioral dimensions such as deepest room, safest
crossing, reward throughput, and state coverage. This protects structurally
novel branches that are not yet return competitive. Defer until the registry
and behavior descriptors are stable.

## Memory and evidence

### ME-01 — Typed run and episode registry

Use SQLite from the Python standard library for metadata and queryability.
Large frames, arrays, and clips remain files referenced by content/path hashes.

Minimum entities:

```text
policy_versions
sketches
configurations
runs
episodes
events
artifacts
frontier_memberships
```

Every episode records policy/config hash, parent branch, command, target
dynamics, seed role, score, length, outcome, guard status, and selected metrics.

`MEMORY.md` remains strategic semantic memory; SQLite becomes empirical memory.

### ME-02 — Event and counterexample store

Events include:

- reward;
- death/life loss;
- natural termination/truncation;
- guard stop;
- stall;
- mode/place transition;
- option start/success/failure;
- detector identity switch;
- prediction error;
- regression against an archived policy.

Each event can reference a small context window and policy-visible state. The
first implementation need not solve semantic clustering; it should make event
extraction and later clustering possible.

### ME-03 — Semantic world memory

A versioned store of inferred entity types, game modes, place descriptions,
reward rules, and action effects, each linked to supporting episodes and
confidence. This should be introduced only after the empirical schema exists.

### ME-04 — Procedural option memory

Store option definition, initiation and termination predicates, duration,
outcomes, success calibration, failure clusters, and compatible places/modes.

### ME-05 — Explicit uncertainty memory

Record posterior ranges and calibration for detectors, action effects, phase,
object motion, and option outcomes. In the first slice, hole domains, observed
parameter sensitivities, and confidence annotations are sufficient scaffolding.

### ME-06 — Behavioral regression memory

Store compact critical cases and invariants:

- the player must not be confused with an object or explosion;
- a HUD flash must not reset inventory;
- a closed/invisible obstacle must remain in temporal state;
- a formerly solved option should still initiate and terminate correctly.

Offline regression cannot prove counterfactual control success, but it can catch
many perception and decision regressions before a live episode.

## State and temporal representation

### ST-01 — Generic multi-frame object tracking

Provide connected components, nearest-neighbor/assignment tracking, velocity,
track confidence, persistence, and identity ambiguity as reusable primitives.
This directly addresses recurring Asterix, Seaquest, Venture, River Raid, Beam
Rider, Bank Heist, and Pitfall failures.

### ST-02 — Sticky-action and motion belief state

Maintain a posterior over actual recent action, avatar velocity, momentum, and
option phase. Update it from observed displacement rather than assuming the
requested action was executed. This is the most important uncertainty primitive
for ALE target dynamics.

### ST-03 — Visual place graph

Replace route-index scene counters with visually recognized places and uncertain
transitions. Appropriate for Pitfall, H.E.R.O., Venture, and Bank Heist.

### ST-04 — Representation tournament

Compare candidate states by their ability to predict avatar motion, collision,
reward, mode transition, and option outcome. Persistent conditional prediction
error is evidence that a supposedly symbolic state is not Markov.

### ST-05 — Recurrent latent state

Use a recurrent learned encoder when object/place representations remain
insufficient. This sacrifices some interpretability and needs substantially more
data, so it is a research fallback rather than the default.

## Model-based learning

### MB-01 — Action-response system identification

Fit context-conditioned distributions over displacement and momentum after each
requested action. The model must include previous-action uncertainty and sticky
dynamics. This replaces hand-estimated movement periods with calibrated
distributions.

### MB-02 — Object-centric dynamics model

Predict tracked-object motion, spawn/vanish events, collision probability, and
interaction phase. Begin with fitted kinematics and event models, not pixel
generation.

### MB-03 — Probabilistic option model

Learn:

```text
P(next_place, reward, duration, life_loss | belief, option)
```

This is the most data-efficient model for long navigation and puzzle sequences.

### MB-04 — Symbolic model-predictive control

Enumerate candidate actions or options, roll the learned model forward, penalize
collision and ensemble disagreement, execute the first action, and replan. This
is the visual-only analogue of Road Runner's successful clone/restore MPC.

### MB-05 — Learned latent/video world model

A neural latent world model may eventually cover interactions that resist
object-centric modeling. It is expensive, hard to debug, and likely to predict
irrelevant pixels unless carefully structured. Do not start here.

## Hierarchical skills

### OP-01 — Closed-loop option interface

Every option exposes:

```text
can_start(belief)
act(belief)
progress(belief)
is_success(belief)
is_failure(belief)
timeout
```

The evaluator records option outcomes. This creates an explicit home for the
skills currently encoded as timers and policy modes.

### OP-02 — Macro-to-option conversion

Treat successful H.E.R.O., Venture, and Pitfall macros as demonstrations. Replace
fixed durations with visually measured progress and termination conditions while
preserving the demonstrated route.

### OP-03 — Topological option planning

Plan over a place graph using learned option success, duration, reward, and risk.
Use local feedback controllers for execution.

## Neural residual learning

### NR-01 — Neural value residual

The preferred first residual. A symbolic/model-based policy generates safe
candidate actions or options; a small network corrects their estimated values:

```text
Q_final = Q_symbolic_model + residual(state_history, candidate)
```

This preserves constraints and makes interventions observable.

### NR-02 — Neural dynamics residual

Learn corrections to an interpretable action/object dynamics model. Use an
ensemble and penalize disagreement during planning.

### NR-03 — Temporal perception residual

Let exact RGB and component logic propose identities, while a temporal model
corrects confidence and association. This is safer and more data-efficient than
replacing perception wholesale.

### NR-04 — Gated action or option residual

Allow a learned policy to override the symbolic controller only under confidence,
in-distribution, and safety-gate constraints. This can become the whole policy
silently, so it remains a later research direction.

## Evaluation, frontiers, and agent behavior

### EV-01 — Robust objective and raw distribution reporting

Always preserve raw scores. Search may rank by a configurable robust utility:

```text
mean return
+ lower-quantile weight
- catastrophic failure penalty
+ small capability/coverage term
```

No scalar utility replaces final mean, median, full distribution, and outcome
reporting.

### EV-02 — Automatic failure and stall clustering

The minimal version uses event type, temporal position, policy metrics, frame
hash/similarity, and optional policy-supplied public features. Later versions can
cluster object-centric or learned embeddings.

### EV-03 — Four frontier archives

Compute views for:

1. deployable return incumbent;
2. safety incumbent;
3. capability/coverage frontier;
4. structurally diverse exploration archive.

The first implementation derives these views from comparable candidates in the
registry. Persisting four independent archives was pruned until cross-revision
behavior descriptors make their maintenance useful.

### EV-04 — Strict search/validation lifecycle

Seeds are assigned roles in the registry. Search, diagnostic, and validation
evidence cannot be silently relabeled. Validation configurations are immutable.

### EV-05 — Model calibration and prediction regression

Once models exist, track one-step and rollout error, collision calibration,
option success calibration, and disagreement versus horizon.

### EV-06 — Fidelity transfer audit

For every proposed cheaper fidelity, evaluate a paired candidate set at the
cheap and target fidelities. Record utility rank correlation, the cheap winner's
target rank, paired-candidate count, and an explicit reliability decision. An
unreliable fidelity may remain a diagnostic but must not eliminate candidates or
train an adaptive proposer intended to optimize complete behavior.

### PR-01 — Operational plateau escalation

After three failed local variants, or after a declared budget with no meaningful
return/capability gain, the agent must freeze the branch and compare materially
different representations, policy classes, or learning mechanisms.

### PR-02 — Causal hypothesis contracts

Every material edit declares:

- target counterexample cluster;
- predicted internal and behavioral change;
- falsifying outcome;
- expected scope of generalization.

### PR-03 — Uncertainty declarations

Important inferred quantities record evidence, range, confidence, changing
conditions, dependent decisions, and a proposed calibration test.

### PR-04 — Compact generated evidence packets

Generate a small report for the coding agent containing score/coverage changes,
representative failures, behavioral diffs, parameter sensitivity, and current
frontiers. Do not stream giant trace dumps and repeated diffs through language
context.

### PR-05 — Autonomous experiment-budget allocation

Eventually allocate interactions and compute by expected improvement, expected
information gain, branch diversity, and unresolved target impact. This depends
on calibrated registry data and is premature now.

## Selected first implementation

The first slice consists of:

- **SK-01:** typed holes;
- **SK-03:** counterexample-guided sketch revision contract;
- **GR-01:** automatic grounding;
- **GR-02:** transfer-gated fidelity racing;
- **ME-01:** run/episode registry;
- **ME-02:** event/counterexample store;
- **ME-06:** minimal behavioral regression;
- **EV-01:** robust objective with raw distributions;
- **EV-02:** minimal failure/stall clustering;
- **EV-03:** computed frontier views;
- **EV-04:** seed-role lifecycle;
- **EV-06:** paired fidelity-transfer audit;
- **PR-01/02/04:** plateau rule, causal hypotheses, and compact reports.

### Why this slice

It has four desirable properties:

1. It is useful for every policy class, including later model-based and neural
   policies.
2. It creates cumulative machine-readable evidence before more learning
   machinery is added.
3. It removes numeric grounding from the LLM without constraining structural
   creativity.
4. It can be tested against existing policies and results without changing the
   public environment interface.

### Explicitly deferred

- **ST-01/02 and MB-01:** highest-priority second slice, after evidence storage.
- **OP-01:** first major policy-representation extension.
- **MB-02/03/04:** model-based planning after temporal state and options exist.
- **NR-01:** first neural addition, only after the registry supplies sufficient
  trajectories and regressions.
- **SK-04 and MB-05:** do not invest in a universal DSL or video world model yet.

## Implementation plan

Implementation should remain experiment-local while the interfaces are changing:

```text
experiments/agentic_policy_lab/
```

Do not modify `nudge/` or `nsfr/` until the pilot demonstrates cross-environment
value.

### Phase 0 — Freeze contracts and fixtures

Deliverables:

- `README.md` with scope and non-goals;
- `schemas.py` with versioned dataclasses/enums;
- small synthetic policy/evaluator fixtures;
- one captured existing evaluation result as a read-only compatibility fixture.

Decisions to freeze:

- hole types and deterministic configuration serialization;
- search/diagnostic/validation seed roles;
- target versus guard outcomes;
- policy/config/source hashes;
- event and frontier names;
- artifact references rather than database blobs.

Acceptance:

- the same sketch and configuration always produce the same canonical hash;
- invalid or missing hole values fail before an episode starts;
- no seed or optimizer metadata enters the policy.

Estimated effort: S.

### Phase 1 — Typed sketches and materialization

Planned files:

```text
sketch.py       # Hole, RealHole, IntHole, ChoiceHole, BoolHole
materialize.py  # validation, canonical config, policy factory adapter
tests/test_sketch.py
```

Keep the API compatible with ordinary config dataclasses. A policy should not
need inheritance from a large framework. The minimal adapter is:

```python
Sketch(
    name="river_raid_v1",
    holes={...},
    build=lambda config: RiverRaidPolicy(config),
)
```

Acceptance:

- numeric, integer, Boolean, and categorical holes work;
- conditional metadata can be recorded even if conditional optimization is not
  implemented yet;
- materialized policies are normal callable policies;
- canonical configuration JSON is stable and human-readable.

Estimated effort: S.

### Phase 2 — Registry and evaluation adapter

Planned files:

```text
registry.py     # SQLite schema, migrations, queries
evaluation.py   # evaluator protocol and episode recording
events.py       # standard event types and detector hooks
artifacts.py    # content/path references
tests/test_registry.py
tests/test_evaluation.py
```

The evaluation adapter wraps an environment-specific episode function. It does
not replace existing public environment wrappers.

Acceptance:

- one command registers a policy/config and a multi-seed run;
- every episode preserves raw outcome and score;
- guards are distinct from target outcomes;
- repeated import of the same result is idempotent;
- SQLite contains no raw frames;
- existing unrelated workspace artifacts are untouched.

Estimated effort: M.

### Phase 3 — Grounder and transfer-gated race

Planned files:

```text
objective.py    # mean/median/quantiles/catastrophes/coverage
proposers.py    # Sobol, random, GP numeric, tree mixed-space
race.py         # fidelity stages and promotion
search.py       # CLI orchestration and resume
tests/test_proposers.py
tests/test_race.py
```

Initial proposer policy:

1. Sobol sample for numeric holes plus balanced categorical sampling;
2. complete common-panel evaluation by default;
3. Gaussian-process expected improvement for all-numeric spaces;
4. ExtraTrees ensemble proposals for mixed spaces;
5. random proposals retained as an exploration baseline.

Successive halving is enabled only after a paired candidate audit shows that the
cheaper fidelity preserves target ordering well enough for the intended budget.
The unchanged incumbent is always included in the final common panel.

Acceptance:

- a synthetic noisy objective is optimized reproducibly;
- search resumes without repeating completed configurations;
- common search seeds are used for fair comparisons;
- validation seeds are rejected by the search command;
- final reports retain raw distributions and robust ranking components;
- there is no new required dependency beyond current NumPy/SciPy/scikit-learn.

Estimated effort: M.

### Phase 4 — Counterexample packets and frontiers

Planned files:

```text
counterexamples.py
frontiers.py
report.py
PROMPT_ADDENDUM.md
tests/test_frontiers.py
tests/test_counterexamples.py
```

Minimal generic detectors:

- target termination versus guard;
- reward event;
- life-loss event when supplied through public policy-visible instrumentation;
- low-progress/stall window using an environment adapter's declared progress
  signals or observation hashes;
- catastrophic low-return episode;
- regression relative to a named archived configuration.

The report includes:

- score and outcome distribution;
- promoted/rejected configurations;
- parameter importance/sensitivity;
- representative event references;
- four frontier archives;
- plateau status;
- a hypothesis-contract template for the coding agent.

Acceptance:

- a search produces a compact Markdown and JSON packet;
- the packet is sufficient for a new coding-agent turn without raw log dumps;
- a plateau can be declared by explicit rule rather than narrative judgment;
- structural revision creates a new sketch branch instead of overwriting the
  incumbent.

Estimated effort: M.

### Phase 5 — River Raid pilot (exploratory run complete)

River Raid was selected as the first real pilot because:

- episodes are short;
- several interacting parameters were already manually swept;
- the current policy is visual-only and runnable;
- the existing search/held-out distributions provide comparison points;
- failure to improve is still informative about the boundary of grounding.

Expose approximately 6–10 causal holes, initially:

- per-life slowdown pulse count;
- shoot-to-dodge transition y;
- route safety margin;
- enemy horizontal threat range;
- escape target margin;
- distant aim deviation cap;
- selected engagement enable/threshold choices.

Pilot race:

1. reproduce the existing default result through the adapter;
2. broad Sobol/mixed sample on two declared search seeds with bounded fidelity;
3. promote the best return, lower-tail, and behaviorally diverse candidates;
4. full target outcomes on the complete search-seed set;
5. compare against the recorded incumbent;
6. only if the sketch is frozen, evaluate once on fresh held-out seeds;
7. produce a plateau/counterexample packet for the next autonomous agent.

Success criteria:

- primary: reproduce and automatically ground at least the manually found
  performance region without hand-written parameter loops;
- stronger: improve search and fresh-seed lower-tail performance;
- scientific: correctly conclude that the sketch is structurally saturated if
  the search space cannot solve recurring collision clusters.

The pilot should not be judged solely by achieving a higher River Raid score.
Reliable negative diagnosis is part of the framework objective.

Estimated effort: M.

### Phase 6 — Second slice: temporal state and model-based control

The portfolio results select this implementation order:

1. **ST-01:** reusable object tracks and confidence;
2. **ST-02:** sticky-action/motion belief;
3. **OP-01:** closed-loop option protocol;
4. **MB-01:** action-response distributions;
5. **MB-02/04:** object-centric dynamics and symbolic MPC.

Bank Heist is the recommended first temporal-option integration because its
counterexamples jointly require topology, pursuit belief, persistent mine state,
and observable junction-option termination. Beam Rider is the second test under
dense threats and occlusion. Seaquest remains the recommended model-based option
pilot because a diver round trip has clear initiation, success, duration,
reward, and collision risk.

### Phase 7 — Neural residual experiment

Only after model prediction errors and sufficient trajectories exist:

1. train **NR-01**, a small candidate-value residual;
2. restrict it to symbolic/model-generated safe candidates;
3. use ensembles and in-distribution gating;
4. measure interventions and regressions separately;
5. compare base, residual, and unrestricted learned baselines;
6. retain the residual only if fresh-seed return improves without destroying
   archived capabilities.

## Recommended immediate sequence

Phases 0--5 and the five-environment grounding portfolio are complete. The next
implementation work should therefore be:

```text
1. reusable temporal tracks with confidence and occlusion
2. sticky-action/action-effect belief
3. closed-loop option protocol with activation and outcome evidence
4. Bank Heist integration on complete common panels
5. Beam Rider transfer test of the same interfaces
6. local action-response models only after the option boundary is operational
```

This sequence follows measured counterexamples. It does not broaden the current
numeric sketches after their limiting representation has already been exposed.

## Decision summary

The simplest elegant approach is not a universal program synthesizer and not a
large neural world model. It is:

> **Agent-proposed typed policy sketches, automatically grounded on structured
> evidence, with counterexamples triggering structural revision.**

Model-based learning and neural residuals then attach to the same substrate:

- learned models fill predictive holes and support symbolic planning;
- residuals correct measured model/value errors;
- the registry supplies their data and calibration evidence;
- the coding agent remains responsible for semantic compression and new
  abstractions.
