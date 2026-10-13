# Agentic learning substrate

This package turns the useful parts of the hand-driven counterexample loop into
reusable infrastructure without choosing a policy language or game strategy.

The data path is:

```text
public object observations
-> uncertainty-aware multi-object tracks
-> factored posterior over sticky execution and physical action effects
-> support-relative, phase-conditioned local motion
-> serializable belief state and task memory
-> complete SQLite episode/event store
-> automatic death/stall/opportunity/perception/action-effect mining
-> prioritized recurrent repair target
-> counterexample-guided candidate evaluation
-> return, safety, capability, and quality-diversity archives
-> robust panel and policy-compression metrics
```

Successful action traces can be converted to closed-loop options with visual
checkpoints. Skill executions update a risk-aware location graph. Critical
beliefs can be saved as action-invariant regression cases, avoiding an exact
action requirement when several actions are acceptable.

`LocalWorldModel` estimates object motion conditioned on public actions,
category-relative failure risk, and scene transitions. `TrajectoryPlanner`
uses it for deliberately short uncertain lookahead. It is an online local
model, not a claim that one object snapshot is Markov.

The substrate deliberately does **not** supply a controller, clause grammar,
planner, reward shaping, scene list, or game-specific constants. Clone/restore
is absent from every public contract here; a search-only teacher can remain an
external repair operator. Policies see requested-action posteriors, never the
wrapper's realized sticky actions.

Adapters may configure `MultiObjectTracker(cyclic_x_period=...)` when a public
coordinate axis wraps. Association, raw observed displacement, predictions,
and support overlap then use the same topology. The tracker retains weak
RGB/orientation/value evidence but reduces identity confidence when global
assignment is ambiguous.

`ActionBelief` separates `requested_execution_probability` (sticky carry-over)
from `requested_effect_probability` and `blocked_probability` (physical
effect). `observed_*`, `transport_*`, and `residual_*` expose the relational
decomposition. Missing or reacquired primary tracks revert execution to the
known sticky prior instead of turning missing motion into false carry-over.

`LocalWorldModel` retains signed fast/slow motion phase per category and action.
This prevents opposing instances from collapsing into a zero category mean and
preserves alternating quantization phase over multi-step rollouts.

## Minimal integration

```python
with ExperienceStore("out/experience.sqlite3") as store:
    store.register_policy(
        "candidate-1",
        representation="object_program",
        strategy_family="planner",
    )
    runner = InstrumentedRunner(
        environment_name="seaquest",
        store=store,
        event_extractor_factory=SeaquestEvents,
    )
    result = runner.run_episode(
        environment=environment,
        policy=policy,
        policy_revision="candidate-1",
        seed_role="search",
        seed=10,
        max_steps=2_000,
    )
```

`ExperienceStore` retains policy genealogy and hypotheses as well as episodes.
`CEGISController` requires a predicted effect and falsification criterion and,
after three failed local variants, requires either a new representation or a
new strategy family. It does not prescribe what that replacement must be.
`select_counterexample()` prioritizes recurrent severe clusters but leaves the
edit language, controller family, and optimizer unrestricted.

For reporting, `collect_episode_metrics()` and `summarize_panel()` compute
median/IQM/lower-quantile return, catastrophe rate, goal counts, and a
survival-adjusted reward rate while retaining seed-role and regime labels.
`compression_metrics()` makes concept and explicit-exception growth visible as
new regimes are solved.

## Extension points rather than policy restrictions

- Policies receive a plain serializable belief mapping and may be programs,
  planners, learned models, symbolic rules, residuals, or hybrids.
- A public game adapter may provide a stronger scene encoder or goal event
  extractor. The generic fallback uses persistent stationary anchors and
  ignores transient object counts.
- Clone/restore remains outside the artifact contracts. A search-only teacher
  can add counterexamples or demonstrations without making deployment depend on
  clone state.
- Induced options use position, motion phase, stable visible categories, and
  explicit progress/termination. They fail visibly instead of silently
  reverting to an open-loop macro.

## Validation performed

- 23 focused tests cover crossing identities, ambiguity, occlusion, periodic
  wrap, support transport, primary reacquisition, factored Sticky-Action
  posteriors, scene hysteresis, failure clustering, storage, metrics, CEGIS
  escalation/archives, option induction, location planning, regression cases,
  phase-conditioned local dynamics, and trajectory planning.
- A 160-decision live Seaquest compatibility run stored all 160 beliefs, tracked
  seven non-HUD objects at the final step, learned 12 motion regimes and 20 risk
  bins, and mined five sparse counterexample onsets. Stabilizing the location
  signature reduced false scene transitions from seven to two in the same run.
- A real Montezuma option induced from sticky artifact seeds 100 and 101 first
  exposed a temporal-aliasing failure on held-out seed 203. Adding motion phase
  and tighter action-boundary checkpoints changed that run from a visible
  `no_visual_progress` failure at 0.89 progress to visual success in nine
  decisions at 1.0 progress.

These are compatibility and mechanism tests, not new benchmark scores.

## Checks

```bash
.venv/bin/python -m pytest -q experiments/agentic_learning/tests
.venv/bin/python -m experiments.agentic_learning.smoke
```

The Frostbite diagnostic described in `FROSTBITE_TEMPORAL_REPORT.md` uses
private realized-action and detector-slot truth only for scoring. The policy
and generic belief path remain restricted to public objects and requested
actions.
