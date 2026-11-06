# Public experiment contract — JAXAtari v4.1.4

Learning interval: {{LEARNING_START_UTC}} to {{LEARNING_DEADLINE_UTC}}.
Total budget: {{NATIVE_FRAME_BUDGET}} native frames and {{LEARNING_SECONDS}}
seconds. All actual steps, branches and replays are charged; restoring never
rewinds work accounting. Reset, clone and history reads use wall time but no
native steps. One reusable development pool serves experiments and candidate
selection: {{DEVELOPMENT_SEEDS}}. These are adaptive development data, not independent
validation evidence. Final seeds remain inaccessible. `lab.py status` reports the
pool and remaining resources. Repeating an unchanged deterministic policy on the
same seed reproduces a result; it does not add independent evidence.

## Observation and actions

Observation: {"objects": [...], "episode_step": n}. Each object has category,
x, y, width, height, hud, orientation, value. Inactive objects are omitted.
Coordinates/sizes are integer semantic boxes; HUD values have zero-size boxes
at (0,0). orientation is degrees or null; value is an integer for HUD entries,
otherwise null. No stable IDs, native velocities, hidden state or RNG keys are supplied. Geometry is not proven collision geometry.

Actions: 0 NOOP, 1 FIRE, 2 UP, 3 RIGHT, 4 LEFT, 5 DOWN, 6 UPRIGHT, 7 UPLEFT,
8 DOWNRIGHT, 9 DOWNLEFT, 10 UPFIRE, 11 RIGHTFIRE, 12 LEFTFIRE, 13 DOWNFIRE,
14 UPRIGHTFIRE, 15 UPLEFTFIRE, 16 DOWNRIGHTFIRE, 17 DOWNLEFTFIRE.
Every decision executes the requested action for up to four native frames.
Sticky probability is zero. There are no automatic NOOP starts. Native gameplay is
deterministic across seeds. Rewards are unclipped
native sums. Native game-over and a caller-selected decision guard are distinct.
No automatic reset occurs. Public transitions contain pre/post observations,
requested action, reward, termination/guard flags and frame counts. An optional
annotation contains only your own supplied JSON, not a simulator explanation.

## Programmable access

`environment.py` supplies readable transport/lifecycle code. Import additional
public experiment functions directly from instruments.py.
You may modify it or build your own tools using its public requests. Client requests
are sequential; submitted evaluation jobs execute in the background. Python callbacks run in your capsule, never in the trusted broker.

```python
from environment import Environment, status, limits
from instruments import test_predictions
from policy import Policy

with Environment() as env:
    observation = env.reset(seed=0)  # optional max_steps; default frame_budget/4
    policy = Policy()
    if hasattr(policy, "reset"):
        policy.reset()
    cp = env.clone(label="my checkpoint", policy=policy)
    for transition in env.rollout(policy, max_steps=20, explain=True):
        pass
    env.restore(cp)
    policy = cp.policy_copy()       # restore own memory as well
    transition = env.step("UP", annotation={"trial": "my alternative"})
    report = test_predictions(env, cp, ["LEFT"] * 8, {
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
- `rollout(policy, max_steps=N, until=predicate, explain=False)` is a public
  Python generator: consume it to run. The predicate receives each transition
  after its step. It can stop on any public event. The policy is not reset.
  With explain=True, your optional policy.explain() JSON is recorded after act.
- `clone(label=..., policy=None)` can be called after any step, including after
  a restored branch. Checkpoints persist across resets and other evaluations
  until explicitly released or this learning broker ends. No silent eviction.
- `restore(checkpoint)` restores environment, wrapper
  counters, episode guard and saved random continuation. It returns public obs.
  Another Environment in the same run can restore the same checkpoint.
  There is no sticky-stream override or native-RNG resampling at a checkpoint.
  Use different publicly reached situations to test behavior; repeating
  identical actions from an exact checkpoint is replay, not a new random sample.
- `history(history=None, start=0, stop=None, fields=None)` streams any retained
  public window. Index 0 is the initial observation, later indices are steps.
  A checkpoint's history is immutable; active history follows restored ancestry.
  Pass `history=episode["history"]` to read an isolated CLI evaluation history.
  Nothing is dropped because an event occurred too late or a trace was too long.
  Ordinary Python can filter it, compute counters or write your own analyses.
- `instruments.test_predictions(env, checkpoint, actions, predictions, measure=...)`
  restores an explicit checkpoint and scores predictions fixed before execution
  at learner-chosen horizons. Built-ins are cumulative reward, termination and
  truncation. `measure(initial, rows)` may add any public learner-defined values,
  including death, phase, tracked positions or resources. Exact values, numeric
  tolerances and boolean probabilities are supported. The report contains
  per-target absolute/exact/Brier errors and a public history reference. Horizons
  not reached are unknown, with no score or custom measurement on a shorter
  prefix. The returned dict prints a compact summary; instruments.page shows bounded details. It is a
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

For a changed policy, `env.replay_memory(new_policy, history=cp.history)` resets it and
replays act over the recorded pre-action observations while discarding its actions.
This is explicitly observation-prefix conditioning: it does not prove the new
policy would reach that state, and action-dependent memory may be counterfactual.
You may instead construct your own compatible memory from public history. Label
that procedure. Complete episodes from reset remain necessary validation.

## Resource behavior and failures

At most 16 live sessions and 256 explicit checkpoints. Public-history storage allows
512 MiB per million native learning frames, rounded up (minimum 512 MiB);
`limits()` reports the run's actual allowance. It counts compressed public-history
payload plus branch metadata (SQLite indexes,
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

`lab.py status` reports the same budget and development seeds. `lab.py evaluate --seeds 0
--max-steps 3000 --output trial.json` submits through the same background evaluator
as `submit_evaluation`, waits, and prints a compact summary. Completed job results
and complete episode histories remain available. The policy file or directory
is frozen at submission and runs in the final isolation process. Explicit seeds are required;
choose seeds=[0] from the declared development pool per evaluation. `--workers 1` serializes this job.
The decision guard is bounded by the run's frame budget. Explicit checkpoints survive.

Compare a candidate and the retained incumbent using start [0] and the same
step limits, then check full episodes. Inspect gains,
losses, ties and incomplete episodes, not only a mean. Failed experiments do not
replace the incumbent. No automatic promotion rule or validation rounds are imposed.
The hidden final panel is evaluated only after policy freeze, without learner feedback.
Lack of unused development seeds is not a stop condition; consider remaining resources
and useful experiments, including alternative mechanisms, memory/model changes and
underexplored situations.

`lab.py probe --checkpoint ID --actions '[[3,4],[4,3]]' --output branches.json`
composes public restore/actions in the client, without a separate broker operation.
It accepts up to eight sequences of 1..256 actions; Environment streams longer ones.
Names and numeric actions use the same public mapping. This is action-only branching;
policy memory is not restored. Probe chunks reserve up to 256 decisions; all isolated
evaluations use chunks of up to 64, including CLI evaluations. Earlier completed work
remains charged if a later chunk fails. Use --output for complete responses; --verbose
prints them. Failed/cancelled evaluations exit nonzero and retain episode results in
--output. Default summaries stay compact.

The broker retains no per-step administrative log. Your full public histories
remain readable during learning. At shutdown, histories and one complete learner
transcript are compressed without losing content. Writes are buffered in batches
of 256 history rows: normal completion and handled failures flush them; a hard
process/host crash can lose the latest incomplete batch. This is not a resumable
broker. Write your important findings and selected evidence into capsule files.

## Final artifact

Leave exactly one final `policy.py` or a `policy/` directory containing root
`policy.py`. The entry defines `make_policy()` or
`Policy()`, returning an object with `act(observation)` and optional `reset()`.
Actions may be Python integers 0..17 or exact uppercase action names.
The public observation is the documented JAX dictionary.

For a directory, all `.py` files are captured and hashed at submission, including
package `__init__.py` files and modules imported dynamically. Use ordinary local
imports or relative imports inside packages. Nested packages require `__init__.py`;
the directory root itself has no `__init__.py`. Do not shadow standard-library
module names. Symlinks and ambiguous module/package names are rejected.
Use `lab.py evaluate --policy policy --seeds 0` or `submit_evaluation("policy", ...)`.
A submitted job uses its immutable source copy even if local modules change.

The captured directory is loaded entirely from source strings inside the same
isolated worker. The final freeze retains the original files, their manifest and
an executable bundle. The packed source limit remains 200 KB (at most 128 Python
files); only standard-library and captured local Python modules are available.
Static data may be represented as Python constants. External resource files and
third-party packages are not part of this format. No filesystem, network,
simulator, clone or experiment-library access is added to the final policy.
Test through the isolated evaluator, not just local imports in the capsule.

MEMORY.md, MODEL.md, FRONTIERS.md, STOP.json and optional LEARNING_REPORT.md are
retained when present. MODEL.md and FRONTIERS.md are optional and may remain
unchanged. They are research notes, not executable evidence of model correctness.
If you stop early, briefly record why in STOP.json (for example {"reason":"..."})
or your final message. This is a note, not a validated certificate or a condition
for evaluation. The supervisor records exit status and remaining time/frame budget;
STOP.json is preserved when present, even if its format is incomplete.

Generic public instruments are available in instruments.py: bounded state search,
local contracts, matched comparisons and event windows. Read INSTRUMENTS.md on
demand. No game controller, learned mechanism or causal diagnosis is supplied.
Public information only; no native-state inspection or dynamics/source editing.

## Game observation vocabulary

{{SCHEMA}}

## Background evaluations

```python
from environment import submit_evaluation
from instruments import compare_evaluations

baseline = submit_evaluation("baseline.py", seeds=[0], max_steps=10000)
candidate = submit_evaluation("policy.py", seeds=[0], max_steps=10000)
# Continue public trace analysis or edit a new candidate while jobs run.
print(baseline.id, baseline.policy_sha256)  # retain IDs to retrieve in another command
first = baseline.wait()
second = candidate.wait()
comparison = compare_evaluations(first, second)
print(comparison)         # gain/loss/tie/incomplete counts and mean delta of complete pairs
print(comparison["rows"]) # at most eight seed pairs; no new episodes or policy selection
# Each episode has status, return, steps, native_frames and a public history
# token usable with Environment.history(history=...). Check failures/censoring.
```

The broker runs at most two episodes globally, including across candidates.
`workers=1` limits one job to sequential episodes; it does not disable other jobs.
Each episode gets fresh isolated policy memory and independent native state.
Jobs freeze their submitted source; they never change or select your policy.py.
At most four unfinished jobs are allowed. Completed results are saved automatically
and remain retrievable by job ID for the run; there is no manual job release.
Histories remain subject to the shared history quota.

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
remains non-resumable. The CLI waits locally for the same evaluation jobs, so the broker remains available
for background-history servicing. Python submit_evaluation lets you overlap jobs
with further local analysis.

Parallel throughput depends on policy cost and CPU contention. No GPU/Metal or
extra coding agents are used. Both serial and parallel jobs use the same dynamics,
public sensor, final policy isolation, history quotas and global frame/time budget.

Executable hypothesis experiments are available in hypotheses.py; read HYPOTHESES.md.
They compose public checkpoint/rollout/history operations, with no new broker API.
repair.replay_case returns a caller-owned checkpoint from a saved public recipe.


## Deterministic {{GAME_TITLE}} evaluation

Native seed numbers do not affect {{GAME_TITLE}} gameplay. Sticky actions and startup
NOOPs are disabled. Use the reusable development start seeds=[0]. There are no
seed-based generalization folds or required validation/promotion rounds.
Repeating a deterministic policy is replay, not independent evidence.
The frozen policy receives exactly one final episode, ending at game-over or
200,000 decisions (800,000 native frames maximum), outside the learning budget
and without further learning feedback. Its reserved seed is accounting only.
The result describes the deterministic start, not seed generalization.
