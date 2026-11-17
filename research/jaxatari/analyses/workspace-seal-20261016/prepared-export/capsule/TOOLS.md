# Public interface

Learning interval: {{LEARNING_START_UTC}} to {{LEARNING_DEADLINE_UTC}}.
Budget: 120 native frames and 60 seconds.
All executed simulation steps, including development evaluations, count against
one budget. Time and frame limits are enforced by the service.
Native frames are the primary research budget; the absolute walltime is an
operational safety limit that can bind earlier. Final evaluation uses a separate
64-native-frame horizon per private start.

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
  "history_rows": 4216,
  "learning_frame_ceiling": 120,
  "ledger_reservations": 120,
  "receipt_bytes": 1073741824,
  "receipts": 16504,
  "request_raw_bytes": 300000,
  "response_raw_bytes": 314572800,
  "schema": "foundry-bounded-storage-v1"
}

This export also selects jaxatari-baseline-A3.2-foundation-controlled-learning.2. Independent private telemetry event/byte/stream quotas may stop learning before its frame ceiling, including zero-frame requests. Unused admission is not refunded. Native output has separate byte ceilings. Disk admission checks current free space conservatively; it does not reserve disk exclusively across concurrent runs or promise that all learning frames fit. These quotas cover typed metadata and captured native stdout/stderr. CLI session state, final-answer files, capsule and policy artifacts are separate resources; public history and the budget ledger retain their own authoritative contracts. The selected typed hooks record request/dispatch/replay/budget/run boundaries; historical per-candidate and per-episode diagnostic metadata are outside this telemetry stream.
{
  "admission": "conservative-nonrefundable-worst-case-event-slots",
  "archive_reserve_bytes": 1595932672,
  "control_bytes": 65536,
  "disk_admission": "conservative-current-free-space-not-exclusive-reservation",
  "event_slots": 65536,
  "learning_frame_ceiling": 120,
  "log_bytes": 1073741824,
  "max_event_bytes": 16384,
  "native_stderr_bytes": 16777216,
  "native_stdout_bytes": 268435456,
  "schema": "foundry-bounded-telemetry-v1",
  "streams": 32,
  "write_failure": "terminal-poison-preserve-accounted-effects"
}

This export selects controlled learning resume within the original session, absolute deadline, frame and cumulative telemetry quotas after a coordinator-owned stop. The stopped capsule inventory covers every file and directory, including mailbox and Python launchers. Changed, added, removed or aliased entries refuse resume; there is no reconstruction or automatic repair. Inventory limits are separate resume-eligibility limits, not a whole-workspace disk guarantee. Legacy stops without this seal cannot resume in this revision. It has no automatic final-evaluation transition. Interrupted capture prefixes remain incomplete; native session/capsule/policy storage remains a separate resource.
{
  "automatic_final_evaluation": false,
  "deadline": "original-absolute-wall-clock",
  "interrupted_prefix_complete": false,
  "native_capture": "sealed-original-prefix-cumulative-append",
  "natural_final_eligible": false,
  "revision": "a3.2-controlled-learning-workspace.1",
  "takeover": "controlled-owned-live-coordinator-stop-only",
  "telemetry_admission": "original-run-monotone-nonrefundable-budget",
  "unknown_lineage": "refuse",
  "workspace": {
    "coverage": "all-capsule-entries-no-prefix-exclusions",
    "limits": "resume-eligibility-not-workspace-or-total-private-disk-quota",
    "max_depth": 128,
    "max_entries": 16384,
    "max_manifest_bytes": 16777216,
    "max_relative_path_bytes": 4096,
    "mode": "verify-in-place-no-repair",
    "revision": "controlled-capsule-inplace-seal-v1",
    "symlinks": "refuse",
    "types": [
      "directory",
      "regular-file"
    ]
  }
}
