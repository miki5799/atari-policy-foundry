# Public experiment and evidence interface — OpenCode reimagined v1

Learning interval: {{LEARNING_START_UTC}} to {{LEARNING_DEADLINE_UTC}}.
Total budget: {{NATIVE_FRAME_BUDGET}} native frames and {{LEARNING_SECONDS}}
seconds. All actual steps, branches and replays are charged; restoring never
rewinds work accounting. Reset, clone and history reads use wall time but no
native steps. Development access is split into reusable exploration seeds 0..7,
two one-way model-validation folds and two one-way promotion folds. Final seeds
remain inaccessible. `lab.py status` reports how many protected folds remain.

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
You may modify it or build your own tools using its public requests. Client requests
are sequential; submitted evaluation jobs execute in the background. Python callbacks run in your capsule, never in the trusted broker.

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
    report = env.test_predictions(cp, ["LEFT"] * 8, {
        1: {"reward": 0, "death": {"probability": 0.05}},
        8: {"phase": "same", "terminated": {"probability": 0.1}},
    }, measure=lambda initial, rows: {
        "death": my_public_death_test(initial, rows),
        "phase": my_public_phase(rows),
    })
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
- `test_predictions(checkpoint, actions, predictions, measure=..., sticky_seed=...)`
  restores an explicit checkpoint and scores predictions fixed before execution
  at learner-chosen horizons. Built-ins are cumulative reward, termination and
  truncation. `measure(initial, rows)` may add any public learner-defined values,
  including death, phase, tracked positions or resources. Exact values, numeric
  tolerances and boolean probabilities are supported. The report contains
  per-target absolute/exact/Brier errors and a public history reference. It is a
  local scorer over the same charged steps, not a privileged model or diagnosis.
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

At most 16 live sessions, 256 explicit checkpoints and 512 MiB compressed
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
retry. Never run mailbox requests concurrently in one capsule. Background jobs are
managed by the broker and may overlap with subsequent requests.

`lab.py status` reports the same budget and fold availability. `lab.py evaluate --seeds 0 1
--max-decisions 3000 --output trial.json` checks your single-file policy in the
final isolation process. It uses the same session/step/history engine, returning
compact episode results and a complete public history reference for each seed.
Choose up to eight exploration seeds from 0..7; the decision guard is bounded by
the run's frame budget, not a separate 27,000-decision CLI cap. It does not create
checkpoints automatically or select event windows. Explicit checkpoints survive.
`--fold model-validation` and `--fold promotion` claim the next corresponding
predeclared fold and therefore reject `--seeds`. Each protected fold can be used
once. Invalid policy initialization does not consume it; submission or execution
failure after a valid preflight does. The same `fold=` option exists on
`submit_evaluation`; keep its `seeds` unset for protected folds.
Promotion is unavailable until at least one model-validation fold was consumed.
Final evaluation requires at least one fold from both protected stages.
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
MEMORY.md is optional scratch state. The broker-owned research journal and exact
accepted submission are frozen privately with the final policy. The final policy
cannot read them.

## Structured evidence and explicit submission

The readable research.py module is a mailbox client. Native tools may expose the
same methods; neither path grants additional observations or frames.

```python
import research
state = research.context()
h = research.declare(
    hypothesis="A falsifiable claim based on my own observations",
    prediction="An observable outcome, comparison and explicit horizon",
    test="The public experiment I will run next")
# Run your chosen public experiment. Inspect its actual results.
state = research.context()  # contains recent measured receipt ids
research.result(h["id"], observed="What the test actually measured",
                revision="What I infer and will change; include uncertainty",
                evidence_refs=["r-actual-receipt-id-from-the-broker"])
# After the exact candidate completes both required protected fold types:
research.submit(policy="policy.py", rationale="Why I select this candidate",
                unresolved=["An unresolved question"],
                next_experiments=["The next useful test"])
```

Declarations are capped at 512; each text field at 2400 UTF-8 bytes. Result
references must name measured step/probe/evaluation receipts after declaration,
not status reads. Each result closes one declaration. context(id="h-1") or a
receipt id retrieves an older full record. Automatic receipts are capped at
50000, after which experiments remain available without new receipts. Preserve
useful receipt IDs. No simulator or protected evaluator data is exposed by this
journal. Claims remain your own, not broker-certified scientific conclusions.

A valid accepted submission requires the exact source hash to have completed at
least one model-validation and one promotion fold, plus a resolved predeclared
record. It replaces MODEL.md/FRONTIERS.md/STOP.json paperwork. The supervisor
returns the mechanical acceptance decision and stops the learner. A normal model
final message alone is not acceptance. At budget stop or failed/nonaccepted exit,
a saved eligible policy is evaluated only as a descriptive contract-failure
artifact. The formal status and all failed/rejected attempts remain recorded.

No diagnosis method, strategy, search procedure or event interpretation is supplied.
Public information only; no native-state inspection or dynamics/source editing.

## Game observation vocabulary

{{SCHEMA}}

## Background evaluations

```python
from environment import submit_evaluation

baseline = submit_evaluation("baseline.py", seeds=[0, 1], max_decisions=10000)
candidate = submit_evaluation("policy.py", seeds=[0, 1], max_decisions=10000)
# Continue public trace analysis or edit a new candidate while jobs run.
print(baseline.id, baseline.policy_sha256)  # retain IDs to retrieve in another command
first = baseline.wait()
second = candidate.wait()
# Each episode has status, return, decisions, native_frames and a public history
# token usable with Environment.history(history=...). Check failures/censoring.
baseline.release()
candidate.release()
```

The broker runs at most two episodes globally, including across candidates.
`workers=1` limits one job to sequential episodes; it does not disable other jobs.
Each episode gets fresh isolated policy memory and independent native/sticky state.
Jobs freeze their submitted source; they never change or select your policy.py.
At most four unfinished jobs and 32 retained jobs are allowed. Release completed
job records explicitly; their histories remain subject to the shared history quota.

Use `Evaluation(job_id, policy_sha256).result()` to retrieve from a later Python
command. The hash is a local convenience; the authoritative hash is in the result.
`cancel()` requests cooperative cancellation; `wait()` then reports partial
results. Unstarted seeds cost zero frames. In-flight chunks (at most 64 decisions
per worker) retain their reservation on failure/cancellation. Completed native
frames are reported separately. There is no refund of executed work and no extra
budget for parallelism. Insufficient shared budget may fail individual episodes;
completion order near exhaustion is scheduling-dependent. Size experiments so
both candidates fit when you need a matched comparison.

History writes have bounded backpressure and use the same public store as other
experiments. Reads of completed episode histories work normally. Results are
ordered by requested seed, irrespective of completion order. Initialization/reset
failures before simulation cost zero frames. All exceptions are sanitized.
The supervisor cancels and joins outstanding jobs before freeze/archive; submitted
policies never continue running into final evaluation. A hard host/process crash
remains non-resumable. Existing synchronous lab.py evaluate/probe commands remain
available, but long synchronous commands delay background-history servicing;
prefer submit_evaluation for overlapping evaluations and local analysis.

Parallel throughput depends on policy cost and CPU contention. No GPU/Metal or
extra coding agents are used. Both serial and parallel jobs use the same dynamics,
public sensor, final policy isolation, history quotas and global frame/time budget.
