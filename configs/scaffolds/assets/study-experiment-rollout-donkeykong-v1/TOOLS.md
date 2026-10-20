# Public interface

Learning interval: {{LEARNING_START_UTC}} to {{LEARNING_DEADLINE_UTC}}.
Budget: {{NATIVE_FRAME_BUDGET}} native frames and {{LEARNING_SECONDS}} seconds.
All executed simulation steps, including development evaluations, count against
one budget. Time and frame limits are enforced by the service.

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
Game-over and the fixed 25,000-decision guard are distinct end
conditions. There is no automatic reset or automatic startup action.

## Python API

Import evaluate, history and status from environment.

- `evaluate("policy.py", seeds=[0], fold="exploration")` submits a frozen source
  copy and returns only after all requested episodes finish. Each starts with
  a new policy instance and reset(), ending on game-over or the fixed guard of
  25,000 decisions. For validation-a or validation-b omit seeds.
- Successful results include per-episode return, decisions, outcome and a
  history handle. Guarded returns are bounded returns, not natural full-game
  returns. Source edits cannot change an evaluation already in progress.
- `history(handle, start=0, stop=None, fields=None)` yields the completed
  episode's public reset and transition records. No simulation occurs.
- `status()` reports time, frames and remaining validation folds.

There is no session/reset/step/probe interface, asynchronous evaluation,
cancellation, partial-result access or learner-selected rollout horizon.
Policy code may use observation-dependent actions and its own episode memory.
Every requested episode executes the frozen policy up to game-over or guard.
Requests from the capsule must be sequential.

## CLI

`python lab.py evaluate --seeds 0 --output trial.json` evaluates policy.py at
the fixed horizon. Select another file with --policy. For protected folds use
--fold validation-a or --fold validation-b and omit --seeds. Use --output to
retain the complete result or --verbose to print it. `python lab.py status`
shows remaining resources. Read completed histories through environment.history.

## Development and validation

Seeds 0–7 are reusable for policy evaluations. Validation A
has two single-use four-seed folds; validation B has two further folds. B is
available after at least one A-fold was consumed. The service selects protected
seeds. At least one fold of each stage is required for regular final evaluation.
Protected folds are chosen by the service.

An invalid isolated source/constructor/reset preflight consumes no fold or
frames. After acceptance, a protected fold is consumed even if execution fails.
All validation simulation counts against the learning budget.

## Resources and failures

At most 512 MiB of compressed service-record storage per
run. All transitions count toward storage; reading completed records does not refund storage. Limits report current usage. One recorded transition is limited
to 1 MiB; optional annotation JSON to 32 KiB. Transport action chunks contain
at most 256 decisions. Each development rollout has a fixed 25,000-decision horizon (100,000 native frames maximum).

Each chunk reserves up to four frames per requested decision, reconciled to
actual frames on success. Failed chunks retain their reservation and completed
work remains charged. Failed or budget-interrupted rollouts provide no partial result or history; consumed frames remain charged. Invalid requests fail before simulation. A mailbox timeout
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

{{SCHEMA}}
