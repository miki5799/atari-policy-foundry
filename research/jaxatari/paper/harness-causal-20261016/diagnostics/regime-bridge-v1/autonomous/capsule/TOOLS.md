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

King Kong uses a 160 x 250 screen, origin top-left; x increases right, y down.
Public categories: Player, Kong, Princess, Bomb, MagicBomb, Platform, Ladder,
PlayerScore, BonusPoints, Lives. Inactive/offscreen dynamic objects are omitted;
dynamic boxes are clipped to the screen. All orientations are null.

Platform describes each solid horizontal run of the visible level graphic,
including gaps between segments at holes. Ladder encloses visible ladder rungs.
These static semantic boxes remain present when another sprite overlaps them.
Dynamic boxes use renderer-aligned anchors and nominal sprite dimensions, not
pixel-perfect outlines or collision bounds. Bomb animation/mirroring can shift
visible pixels slightly within or beyond the nominal box.

HUD values: PlayerScore is the displayed four-digit score; BonusPoints the
three-digit bonus display. Lives appears only while the life icons are shown
at respawn. HUD boxes have zero size. No level index, internal movement mode,
velocity, random state, collision flag, future timer or object slot ID is exposed.

Interface adaptation: this implementation is single-player, uses the default
native rules with magic bombs, and has no console game-select interface. reset()
starts the native startup sequence; its frames count normally. The original
cartridge manual's two-player and switch instructions are historical context.

The six native actions are NOOP, FIRE, UP, RIGHT, LEFT and DOWN (IDs 0–5).
For the common 18-action interface, any action containing FIRE maps to FIRE;
UPRIGHT/UPLEFT map to UP and DOWNRIGHT/DOWNLEFT to DOWN. No simultaneous
movement+fire input is available. A running jump uses FIRE after walking.
Raw return is the optimization/evaluation metric; HNS is unavailable unless a
separately documented reference is established.


## Finish handshake (held-finish-ready-v1)

`python lab.py finish` or `environment.finish()` sends the SHA256 of your saved
current policy.py once and blocks in the actual tool process. Wait for and collect
your own asynchronous evaluation jobs first. Active jobs, pending/uncertain
effects, missing required validation folds or a changed policy are refused with
a public error, leaving learning available within its original budgets. After
acceptance the service admits no new learning requests or reservations. Do not
modify policy.py or send further requests. There is deliberately no successful
mailbox reply: the coordinator stops the still-live learner and known owned
tool tree, closes learning storage and capture, and checks stable accounting
and the same saved policy before freeze. A held request file alone never
authorizes final evaluation. The original safety stop can still interrupt
learning. Actual termination code, explicit finish, safety interruption and an
unqualified natural CLI exit are reported separately. Turn/provider usage may
remain unknown when the CLI is intentionally stopped; it is not assumed zero.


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

This export also selects jaxatari-baseline-A3.2-foundation-telemetry-completion.1. Independent private telemetry event/byte/stream quotas may stop learning before its frame ceiling, including zero-frame requests. Unused admission is not refunded. Native output has separate byte ceilings. Disk admission checks current free space conservatively; it does not reserve disk exclusively across concurrent runs or promise that all learning frames fit. These quotas cover typed metadata and captured native stdout/stderr. CLI session state, final-answer files, capsule and policy artifacts are separate resources; public history and the budget ledger retain their own authoritative contracts. The selected typed hooks record request/dispatch/replay/budget/run boundaries; historical per-candidate and per-episode diagnostic metadata are outside this telemetry stream.
{
  "admission": "conservative-nonrefundable-worst-case-event-slots",
  "archive_reserve_bytes": 1595932672,
  "control_bytes": 65536,
  "disk_admission": "conservative-current-free-space-not-exclusive-reservation",
  "event_slots": 65536,
  "learning_frame_ceiling": 100000,
  "log_bytes": 1073741824,
  "max_event_bytes": 16384,
  "native_stderr_bytes": 16777216,
  "native_stdout_bytes": 268435456,
  "schema": "foundry-bounded-telemetry-v1",
  "streams": 32,
  "write_failure": "terminal-poison-preserve-accounted-effects"
}
