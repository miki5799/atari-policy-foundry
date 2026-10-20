# Public experiment contract — scaffold v3

Learning interval: {{LEARNING_START_UTC}} to {{LEARNING_DEADLINE_UTC}}.
Total budget: {{NATIVE_FRAME_BUDGET}} native frames and {{LEARNING_SECONDS}}
seconds. All actual steps, branches and replays are charged; restoring never
rewinds work accounting. Reset, clone and history reads use wall time but no
native steps. Development reset seeds: 0..7. Final seeds remain inaccessible.

## Observation and actions

Observation: {"objects": [...], "episode_step": n}. Each object has category,
x, y, width, height, hud, orientation, value. Inactive objects are omitted.
Coordinates/sizes are integer semantic boxes; HUD values have zero-size boxes
at (0,0). orientation is degrees or null; value is an integer for HUD entries,
otherwise null. No stable IDs, native velocities, hidden state, actual sticky
executions or RNG keys are supplied. Geometry is not proven collision geometry.

Actions: 0 NOOP, 1 FIRE, 2 UP, 3 RIGHT, 4 LEFT, 5 DOWN, 6 UPRIGHT, 7 UPLEFT,
8 DOWNRIGHT, 9 DOWNLEFT, 10 UPFIRE, 11 RIGHTFIRE, 12 LEFTFIRE, 13 DOWNFIRE,
14 UPRIGHTFIRE, 15 UPLEFTFIRE, 16 DOWNRIGHTFIRE, 17 DOWNLEFTFIRE.
Every decision advances up to four native frames. Independently per frame,
probability 0.25 repeats the previous executed action. Rewards are unclipped
native sums. Native game-over and a caller-selected decision guard are distinct.
No automatic reset occurs. Public transitions contain pre/post observations,
requested action, reward, termination/guard flags and frame counts. An optional
annotation contains only your own supplied JSON, not a simulator explanation.

## Programmable access

`environment.py` is readable transport/lifecycle code, not a diagnosis library.
You may modify it or build your own tools using its public requests. All requests
are sequential. Python callbacks run in your capsule, never in the trusted broker.

```python
from environment import Environment, status, limits
from policy import Policy

with Environment() as env:
    observation = env.reset(seed=0)  # optional max_decisions; default frame_budget/4
    policy = Policy()
    if hasattr(policy, "reset"):
        policy.reset()
    cp = env.clone(label="my checkpoint", policy=policy)
    for transition in env.rollout(policy, max_decisions=20, explain=True):
        pass
    env.restore(cp)
    policy = cp.policy_copy()       # restore own memory as well
    transition = env.step("UP", annotation={"trial": "my alternative"})
    for row in env.history(start=0, fields=["action", "reward", "next_observation"]):
        pass
    cp.release()
```

- `step(action, annotation=None)` makes one decision. `observe()` refreshes the
  public observation. `actions(iterable)` streams any finite action sequence in
  chunks, yields every transition, and stops on termination/guard. A chunk is
  precommitted; use individual steps for adaptive stopping.
- `rollout(policy, max_decisions=N, until=predicate, explain=False)` is a public
  Python generator: consume it to run. The predicate receives each transition
  after its step. It can stop on any public event. The policy is not reset.
  With explain=True, your optional policy.explain() JSON is recorded after act.
- `clone(label=..., policy=None)` can be called after any step, including after
  a restored branch. Checkpoints persist across resets and other evaluations
  until explicitly released or this learning broker ends. No silent eviction.
- `restore(checkpoint)` restores environment, previous executed action, wrapper
  counters, episode guard and saved random continuation. It returns public obs.
  Another Environment in the same run can restore the same checkpoint.
- `restore(cp, sticky_seed=N)` is explicitly a different experiment: replace
  only the future sticky stream with a uint32 experiment seed. Native game RNG
  remains saved; this is not resampling all game randomness. No RNG is exposed.
- `history(checkpoint=None, history=None, start=0, stop=None, fields=None)` streams any retained
  public window. Index 0 is the initial observation, later indices are steps.
  A checkpoint's history is immutable; active history follows restored ancestry.
  Pass `history=episode["history"]` to read an isolated CLI evaluation history.
  Nothing is dropped because an event occurred too late or a trace was too long.
  Ordinary Python can filter it, compute counters or write your own analyses.
- `close()` frees a session; checkpoints/history remain available during the run.
  `status()` gives the budget; `limits()` reports storage and live-object quotas.

## Policy memory and counterfactual prefixes

An attached policy is copied with Python deepcopy in the learner capsule.
Keep all memory, including a seeded random.Random if used, on the instance.
Module globals, global RNGs, wall time, external files and non-copyable resources
are NOT snapshotted. Failure to copy raises an error before creating a checkpoint.
Restore the attached instance using `cp.policy_copy()`; do not silently combine
an old environment with incompatible memory. This is instance-state copying,
not a snapshot of the entire Python interpreter. No pickle enters the broker.

For a changed policy, `env.replay_memory(new_policy, checkpoint=cp)` resets it and
replays act over the recorded pre-action observations while discarding its actions.
This is explicitly observation-prefix conditioning: it does not prove the new
policy would reach that state, and action-dependent memory may be counterfactual.
You may instead construct your own compatible memory from public history. Label
that procedure. Complete episodes from reset remain necessary validation.

## Resource behavior and failures

At most 16 live sessions, 256 explicit checkpoints and 256 MiB compressed
public-history payload plus accounted branch metadata per learning run (SQLite indexes,
mailbox failures and your own artifacts require additional disk space). There is no automatic
history deletion. Release checkpoints/close sessions explicitly. Quota errors
are public. These are resource bounds, not preselected experiment horizons.
Transport chunks contain at most 256 actions or 128 history records; the library
streams longer sequences and windows. An annotation chunk is at most 32 KiB;
a history row is at most 1 MiB. The broker rejects oversized wire requests.

A chunk reserves up to four frames per requested decision; successful completion
reconciles to actual frames. Invalid public requests fail before reservation.
Successful transport envelopes are removed after receipt; public histories
remain in the broker store. Failed/unfinished requests remain in the mailbox.
Execution failures retain the chunk reservation, preserve completed trace rows
and block further stepping of that failed session until reset/restore. A budget
error on a later chunk leaves earlier chunks executed and recorded. A client
wait timeout does not cancel a request: inspect its mailbox response before any
retry. Never run independent requests concurrently in one capsule.

`lab.py status` reports the same budget. `lab.py evaluate --seeds 0 1
--max-decisions 3000 --output trial.json` checks your single-file policy in the
final isolation process. It uses the same session/step/history engine, returning
compact episode results and a complete public history reference for each seed.
Choose up to eight distinct development seeds; the decision guard is bounded by
the run's frame budget, not a separate 27,000-decision CLI cap. It does not create
checkpoints automatically or select event windows. Explicit checkpoints survive.
The old trace/checkpoint-stride and event-retention flags are removed. Use Python
for your own event selection, checkpoint placement and adaptive experiments.
`lab.py probe --checkpoint ID --actions '[[3,4],[4,3]]' --output branches.json`
is a convenience for restore/actions over your explicit checkpoints. It accepts
up to eight chunks of 256 actions; Environment streams larger experiments.
Both routes reserve in chunks of up to 256 decisions. Earlier successful chunks
remain charged if a later chunk fails. Isolated source/constructor/reset preflight
errors cost no native frames. Use --output to retain full CLI responses; defaults
print compact summaries, --verbose prints the complete response.

The broker retains no per-step administrative log. Your full public histories
remain readable during learning. At shutdown, histories and one complete learner
transcript are compressed without losing content. Writes are buffered in batches
of 256 history rows: normal completion and handled failures flush them; a hard
process/host crash can lose the latest incomplete batch. This is not a resumable
broker. Write your important findings and selected evidence into capsule files.

## Final artifact

Leave policy.py defining Policy(), optional reset(), act(observation)->int 0..17.
The final artifact is one Python file, at most 200 KB, standard-library imports.
It runs in an isolated process with only public observations and own episode
memory; no simulator, filesystem, network, clone or experiment-library access.
Learning tools may span files. Local learning execution can access your capsule,
so test the final standalone artifact via lab.py evaluate before selecting it.
Both MEMORY.md and optional LEARNING_REPORT.md are retained with the final policy.

No diagnosis method, strategy, search procedure or event interpretation is supplied.
Public information only; no native-state inspection or dynamics/source editing.

## Game observation vocabulary

{{SCHEMA}}
