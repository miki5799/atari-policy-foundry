# Agentic learning substrate

This package turns the useful parts of the hand-driven counterexample loop into
reusable infrastructure without choosing a policy language or game strategy.

The data path is:

```text
public object observations
-> uncertainty-aware multi-object tracks
-> posterior over sticky action effects and learned local motion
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
coarse public position, category-relative failure risk, and scene transitions.
Its action-effect learner uses separate execution, blocking, and autonomous
motion beliefs so boundary contacts do not corrupt free-motion effects.
`TrajectoryPlanner`
uses it for deliberately short uncertain lookahead. It is an online local
model, not a claim that one object snapshot is Markov.

The substrate deliberately does **not** supply a controller, clause grammar,
planner, reward shaping, scene list, or game-specific constants. Clone/restore
is absent from every public contract here; a search-only teacher can remain an
external repair operator. Policies see requested-action posteriors, never the
wrapper's realized sticky actions.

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

- 21 focused tests cover crossing identities, occlusion, Sticky-Action
  posteriors, scene hysteresis, failure clustering, storage, metrics, CEGIS
  escalation/archives, option induction, location planning, regression cases,
  local dynamics, and trajectory planning.
- A 160-decision live Seaquest compatibility run stored all 160 beliefs, tracked
  seven non-HUD objects at the final step, learned 12 motion regimes and 20 risk
  bins, and mined five sparse counterexample onsets. Stabilizing the location
  signature reduced false scene transitions from seven to two in the same run.
- A real Montezuma option induced from sticky artifact seeds 100 and 101 first
  exposed a temporal-aliasing failure on held-out seed 203. Adding motion phase
  and tighter action-boundary checkpoints changed that run from a visible
  `no_visual_progress` failure at 0.89 progress to visual success in nine
  decisions at 1.0 progress.
- A diagnostic-only Seaquest replay on search seeds 10--14 reconstructed sticky
  realization from cloned RNG state without restoring clones or exposing truth
  to the policy. Execution-fraction MAE fell from 0.3070 to 0.0129 and online
  primary-motion RMSE from 1.6614 to 1.1499 over 2,500 decisions. Five complete
  episodes preserved every return and four deliveries while complete-trace
  motion RMSE fell from 1.7229 to 1.0364. See
  `SEAQUEST_TRACKING_ACTION_REPORT.md` for counterexamples and rejected edits.

These are compatibility and mechanism tests, not new benchmark scores.

## Checks

```bash
.venv/bin/python -m pytest -q experiments/agentic_learning/tests
.venv/bin/python -m experiments.agentic_learning.smoke
```
