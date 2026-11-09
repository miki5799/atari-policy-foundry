# Public tools

Read CONDITIONS.md for the effective conditions. Use run_conditions.STARTS for reusable starts.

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

## Game observation vocabulary

{{SCHEMA}}

## Background evaluations

```python
from run_conditions import STARTS
from environment import submit_evaluation

baseline = submit_evaluation("baseline.py", seeds=list(STARTS[:2]), max_decisions=10000)
candidate = submit_evaluation("policy.py", seeds=list(STARTS[:2]), max_decisions=10000)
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

## Native harness integration for this run

The same public environment and research contract are available through typed
native tools. `capsule_shell` still runs Python and shell analyses inside this
capsule; the original `Environment` API, adaptive rollouts, prediction tests and
batched actions are unchanged. Choose the interface that fits the experiment.
Do not turn every frame into a separate language-model request.

- `research_status`: current public budget and development-fold availability.
- `research_evaluate`: submit the exact contents of a capsule-local Python file;
  returns an immutable policy hash and a background job ID. For protected folds
  use `seeds: null`; the broker chooses the next declared fold. Use
  `research_evaluation_job` with `action: "result"` to retrieve its outcome, or
  `"cancel"` / `"release"` as appropriate. Cancellation does not refund frames.
- `research_history`: page an existing public history by opaque ID, start, count
  (1..128) and selected fields (`null` for all public fields). No new frames.
- `research_probe`: run predeclared action branches from your own checkpoint;
  the existing frame accounting and sticky-action semantics apply.
- `research_validate_submission`: a zero-frame formal check before you finish.
  It checks source syntax/size, changed MODEL/FRONTIERS files, consumed protected
  folds, and the original voluntary-stop certificate when required. It neither
  proves strategy quality nor freezes a policy or ends the run. The supervisor
  repeats its authoritative checks after you finish.
- `research_write_stop`: write and validate your own stop justification using
  the exact certificate fields below; this also does not end the run.

Native calls are sequential. Async evaluation jobs can overlap with later public
work exactly as allowed by the existing API. A tool timeout does not prove that
an experiment failed to execute: inspect pending mailbox responses and job state
before submitting equivalent work again. The same fixed OS sandbox applies to
native adapters and shell/Python tools. There are no extra observation channels.

Each native result is retained completely in a capsule-relative JSON file under
`research_native_results/`, with its path and SHA-256 in the tool response. The
immediate response is a structural projection: budget/fold/job identity, episode
outcomes, selected history rows, or branch totals. Use the full public artifact
when more detail is needed. Projection does not judge whether a hypothesis is
correct. Tool output can still be truncated by the harness.

The harness adds a public context snapshot to model requests and compaction:
current broker budget/folds, current policy identity, the last eight native
operation artifact references, and the first 6000 characters of your own
MEMORY/MODEL/FRONTIERS files. Truncated excerpts are explicitly marked. Full
files remain available. These notes remain hypotheses written by you; the
context mechanism does not certify their scientific validity. Refreshes happen
after public tool calls and before compaction; call status for current budget.

The original v4 STOP.json validator accepts this exact structure. Supply actual
reasons and uncertainties from your own work, not placeholder text:

```json
{
  "decision": "stop",
  "reason": "Your substantive justification, at least 80 non-whitespace-trimmed characters.",
  "unresolved_high_value_uncertainties": ["Your remaining uncertainty"],
  "candidate_experiments": [
    {
      "experiment": "Your considered experiment",
      "estimated_native_frames": 0,
      "expected_information": "What you expected to learn",
      "reason_not_run": "Why you did not run it"
    }
  ]
}
```

The exact validator uses a stripped reason length of at least 80 characters,
nonempty uncertainty strings, and nonempty text in every candidate experiment
field; `estimated_native_frames` is a nonnegative integer. Empty lists are
structurally allowed, but all omitted affordable experiments and unresolved
high-value uncertainties must still be represented truthfully under RUN.md.
