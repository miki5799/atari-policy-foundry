# Public experiment interface

## Target dynamics

- Environment: `ALE/Seaquest-v5`
- Frameskip: 4
- Sticky-action probability: 0.25 per emulated frame
- Full 18-action ALE action space

Search and artifact evaluation use the same dynamics. A requested policy action
can therefore yield a mixture of physical action effects within one decision.
The policy is not told the realized internal action sequence.

## Observation contract

`ArtifactEnvironment` and `SearchEnvironment` return the same
`PolicyObservation`:

```text
objects: tuple of OCAtari RAM-grounded objects
episode_step: current policy decision count
```

Each object exposes only:

```text
category, x, y, width, height, hud, orientation, value
```

No RGB frame or raw RAM is present. Object list order and instance continuity
are not guaranteed. `TemporalStateBuilder` supplies a deliberately minimal
category-aware association, velocity estimate, confidence, and inferred
action-effect belief. It does not receive the actual sticky action. Agents may
modify or replace the temporal representation based on evidence.

## Capability boundary

```python
from seaquest_experiment.object_env import (
    ArtifactEnvironment,
    SearchEnvironment,
)
```

`ArtifactEnvironment` exposes only reset, step, close, action meanings, and
protocol metadata. `SearchEnvironment` additionally exposes:

```text
clone_state() -> opaque token
restore_state(token) -> PolicyObservation
```

Clone includes ALE continuation state, sticky-action RNG state, and prior
realized-action state. A teacher may branch from it but must restore the root
before returning a label. Snapshot contents are not data.

The reported policy is evaluated through `ArtifactEnvironment`. Run the static
capability audit on its source as an additional check:

```bash
.venv/bin/python -m seaquest_experiment.audit_artifact \
  path/to/policy.py
```

## Supplied substrate

- `temporal.py`: optional minimal object tracking and action-effect belief;
- `counterexamples.py`: persistent failure/opportunity clusters and the
  three-attempt escalation trigger;
- `dagger.py`: representation-neutral student-state collection;
- `events.py`: diagnostic goal counts derived from the public manual;
- `metrics.py`: regime-labelled distribution summaries and retention;
- `evaluate.py`: complete clone-free artifact evaluation.

These are conveniences, not a policy architecture.

An artifact module should export `make_policy()`. The returned object needs:

```python
reset() -> None
act(belief: Mapping[str, Any]) -> int | str
```

It may also export a lightweight compression declaration:

```python
POLICY_MANIFEST = {"explicit_exceptions": 0}
```

This is reported diagnostically and is not a performance objective.

Evaluation example:

```bash
.venv/bin/python -m seaquest_experiment.evaluate \
  --policy policy.py \
  --seeds 100,101,102 \
  --seed-role held_out \
  --output out/held_out.json
```

`seaquest_experiment/infrastructure/` implements the emulator plumbing behind
the public capability split. It is not a policy API. Reported artifact files
must pass `audit_artifact` and may import public contracts or temporal helpers,
but not this infrastructure package.
