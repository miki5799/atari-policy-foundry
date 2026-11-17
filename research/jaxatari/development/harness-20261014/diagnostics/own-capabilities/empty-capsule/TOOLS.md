# Public interface

Learning interval: {{LEARNING_START_UTC}} to {{LEARNING_DEADLINE_UTC}}.
Budget: 100000 native frames and 7200 seconds.
All executed simulation steps, including development evaluations, count against
one budget. Time and frame limits are enforced by the service.
Native frames are the primary research budget; the absolute walltime is an
operational safety limit that can bind earlier. Final evaluation uses a separate
200000-native-frame horizon per private start.

## Observations and actions

Observation: {"objects": [...], "episode_step": n}. Each object contains category,
x, y, width, height, hud, orientation and value. Inactive objects are omitted.
Coordinates and sizes are integer semantic boxes. HUD values have zero-size
boxes at (0,0). orientation is degrees or null; value is an integer for HUD
entries and otherwise null. Boxes are not guaranteed collision geometry.
Observations describe the current public screen and may be incomplete.

Actions: 0 NOOP, 1 FIRE, 2 UP, 3 RIGHT, 4 LEFT, 5 DOWN, 6 UPRIGHT, 7 UPLEFT,
8 DOWNRIGHT, 9 DOWNLEFT, 10 UPFIRE, 11 RIGHTFIRE, 12 LEFTFIRE, 13 DOWNFIRE,
14 UPRIGHTFIRE, 15 UPLEFTFIRE, 16 DOWNRIGHTFIRE, 17 DOWNLEFTFIRE.

Every decision repeats the requested action for up to four native frames.
Sticky-action probability is zero. Rewards are unclipped native sums.
Game-over and a caller-selected decision guard are distinct end
conditions. There is no automatic reset or automatic startup action.

## Python API

Import Environment, status, limits and submit_evaluation from environment.
Actions accept integer IDs or the names listed above.

- `Environment()` opens a session; it also supports `with Environment() as env`.
- `env.reset(seed=0, max_decisions=None)` returns the initial observation.
  The default decision guard is the frame budget divided by four.
- `env.observe()` returns the current observation.
- `env.step(action, annotation=None)` returns one transition: observation,
  next_observation, requested action, reward, termination/guard flags and costs.
  The optional annotation is caller-supplied JSON.
- `env.actions(iterable)` yields transitions for a finite action sequence in
  chunks of at most 256 decisions, ending on termination or guard.
- `env.rollout(policy, max_decisions=N, until=None, explain=False)` yields
  transitions while calling policy.act on each observation. It does not call
  policy.reset. If given, until is checked after each transition. With explain,
  an optional policy.explain() value is attached as caller-supplied annotation.
- `env.history(start=0, stop=None, fields=None)` yields recorded public rows
  for the current episode. Row 0 is the reset record; subsequent rows contain
  observations, actions, rewards, end flags and costs. `fields` selects fields.
  Pages contain at most 128 rows. Reading records advances no simulation frames.
- `env.history_id` identifies the current recorded prefix. Save it before reset
  to inspect that episode later via `env.history(history=handle)`.
  Evaluation episode results also contain a `history` handle for this call,
  including protected development evaluations. Handles refer only to recorded
  public observations and transitions and remain usable within this run.
- `env.close()` closes that session.
- `status()` reports time, frames and remaining validation folds.
- `limits()` reports storage and session limits.
- `submit_evaluation("policy.py", seeds=[0,1], max_decisions=3000, workers=2)`
  submits a fixed source copy for isolated evaluation. Subsequent file edits
  do not alter it. It returns an Evaluation with id and policy_sha256.
- For protected evaluation, use `fold="validation-a"` or `fold="validation-b"`
  instead of explicit seeds. The default fold is `"exploration"`.
- `job.result()` returns current status/results; `job.wait(timeout=None)` waits
  locally; `job.cancel()` requests cancellation; `job.release()` releases a
  completed job record. Evaluation(id, policy_sha256) retrieves an existing job.

Rollout/action generators execute only when consumed. Requests from the capsule
must be sequential. Background evaluation jobs may overlap with subsequent
requests. At most two evaluation episodes execute globally, including across
jobs; workers=1 restricts only that job. Four jobs may be unfinished and 32
records retained. Each evaluation episode starts with a new policy instance.

Results contain per-episode return, status and frame cost. Partial or guarded
returns are not complete natural-episode returns. Under scoring revision
`jaxatari-bounded-raw-return-v1`, natural termination and reaching the entire
declared native-frame horizon are both valid bounded returns. Merely labeling
a shorter prefix as a guard does not make it eligible. The primary mean requires
every predeclared start; failures/cancellation/incomplete prefixes stay visible
with their planned denominator, and their observed prefix rewards remain
separate. The available-case mean and natural-only mean are descriptive when
the panel is incomplete. Do not select policies by natural-only eligibility.
Development evaluations use the caller's explicit `max_decisions * 4` horizon;
results from different horizons or panels are different estimands. Final
evaluation uses the common horizon declared above, without automatic restarts,
survival bonuses or restrictions on legitimate in-game life sacrifices.
A wait timeout does not cancel a job.

## CLI

`python lab.py status` shows remaining budget and validation availability.
`python lab.py evaluate --seeds 0 1 --max-decisions 3000 --output trial.json`
evaluates policy.py. `--policy FILE` selects another local Python file.
`--fold validation-a` and `--fold validation-b` select protected evaluation;
omit --seeds for these. --output stores a full response, --verbose prints it;
otherwise the CLI prints a concise summary.

## Development and validation

Seeds 0–7 are reusable for interactive access and evaluations. Validation A
has two single-use four-seed folds; validation B has two further folds. B is
available after at least one A-fold was consumed. The service selects protected
seeds. At least one fold of each stage is required for regular final evaluation.
Protected folds cannot be used with interactive reset.

An invalid isolated source/constructor/reset preflight consumes no fold or
frames. After acceptance, a protected fold is consumed even if execution fails.
All validation simulation counts against the learning budget.

## Resources and failures

At most 16 live sessions and 512 MiB of compressed service-record storage per
run. All transitions count toward storage; closing a session does not refund
that storage. Limits report current usage. One recorded transition is limited
to 1 MiB; optional annotation JSON to 32 KiB. Transport action chunks contain
at most 256 decisions. These bounds do not impose a fixed episode horizon.

Each chunk reserves up to four frames per requested decision, reconciled to
actual frames on success. Failed chunks retain their reservation and completed
work remains charged. After an execution failure, reset the session before
further stepping. Invalid requests fail before simulation. A mailbox timeout
does not cancel an outstanding request; inspect its response before retrying.
The client reports the response path on timeout. There are no automatic retries.

## Submission

Leave policy.py defining Policy(), optional reset(), and act(observation)
returning an integer 0–17. A new instance is created for each episode and reset()
is called if present. Instance attributes persist between decisions of that episode.
The file must be at most 200 KB and use only Python standard-library imports.
During isolated evaluation it receives only the supplied observations and its
own instance state, without file, network or development-service access.

At normal exit or the budget limit, the last saved policy.py is frozen.
Missing/invalid submissions or unmet validation requirements are recorded as
failures. Additional report files are not required.

## Game observation vocabulary

Player, Diver, Shark, Submarine, SurfaceSubmarine, PlayerMissile, EnemyMissile; HUD OxygenBar, PlayerScore, Lives, CollectedDivers. Only active native public objects are emitted, in group/slot order. Boxes are clipped integer public-observation boxes; orientation is always null. HUD values are exact native public scalars in synthetic zero-size boxes, not OCAtari-equivalent quantization or geometry. No stable IDs, visual IDs, internal state, velocities, timers, RNG, difficulty or successful-rescue counter are exposed.


This export selects jaxatari-baseline-A3.2-foundation.1: a3.2-bounded-storage.1 / foundry-bounded-storage-v1 together with jaxatari-bounded-raw-return-v1. Independent technical quotas may bind before the frame budget. Zero-frame resets/branches and requests also consume storage; no eviction or frame-budget refund. Durable receipts use lossless compressed JSON; this does not enable public restore or automatic CLI recovery.

{
  "checkpoint_bytes": 536870912,
  "database_bytes": 3221225472,
  "history_branches": 4096,
  "history_bytes": 536870912,
  "history_rows": 104096,
  "learning_frame_ceiling": 100000,
  "ledger_reservations": 100000,
  "receipt_bytes": 1073741824,
  "receipts": 116384,
  "request_raw_bytes": 300000,
  "response_raw_bytes": 314572800,
  "schema": "foundry-bounded-storage-v1"
}


## Optional own-run capabilities

This capsule revision a3.2-own-capabilities.1 starts with an empty capabilities.json. No skill or document count is required. You may ignore this helper and submit an ordinary standalone policy.py.

capabilities.Registry() registers your own Python source with register(name, source, data=None, max_decisions=..., evidence=()) and returns an immutable version ID. data must be finite JSON; evidence references are optional labels, not proof. A capability defines Capability(data), reset(), can_start(observation)->bool, finished(observation)->bool and act(observation)->int. pack(entry_source, versions=None) returns one self-contained policy source and identity metadata; save the source as policy.py. The total existing200KB source ceiling and standard-library-only policy boundary still apply.

Within that entry source, own_capabilities() creates episode-local state. Call reset() at episode reset, activate(version, observation) explicitly, then act(observation); it returns None when inactive, finished or at its activation decision bound. Your policy chooses what action or composition follows. observe(observation) checks the postcondition without choosing an action; deactivate(reason) explicitly ends activation; status() exposes activation/version/source/data identity and calls. Reset clears all activation state; every activation constructs and resets a new capability. Conditions/actions receive copies of public objects and episode_step only. Condition errors, non-bool conditions or illegal actions fail normally; there is no automatic fallback, retry, simulation or free budget. All experiments/evaluations still use the unchanged broker/frame/fold/storage contracts. Pack the final definitions/data into policy.py; isolated evaluation cannot import registry side files. A registry label does not establish learned skill, reuse benefit or longer planning competence.
