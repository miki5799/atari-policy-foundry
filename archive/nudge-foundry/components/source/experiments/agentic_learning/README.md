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
-> persisted local models and value-bearing teacher labels
-> automatic death/stall/opportunity/perception/action-effect mining
-> counterexample-guided candidate evaluation
-> return, safety, capability, and quality-diversity archives
```

Successful action traces can be converted to closed-loop options with visual
checkpoints. Skill executions update a risk-aware location graph. Critical
beliefs can be saved as action-invariant regression cases, avoiding an exact
action requirement when several actions are acceptable.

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
It also stores learned model snapshots and DAgger/teacher labels with action
values, margins, student actions, diagnostics, and the exact public belief.
`CEGISController` requires a predicted effect and falsification criterion and,
after three failed local variants, requires either a new representation or a
new strategy family. It does not prescribe what that replacement must be.

## Checks

```bash
.venv/bin/python -m pytest -q experiments/agentic_learning/tests
.venv/bin/python -m experiments.agentic_learning.smoke
```
