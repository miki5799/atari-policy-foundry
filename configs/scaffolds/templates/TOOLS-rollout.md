# Public tools

Read CONDITIONS.md for the effective conditions. Use run_conditions.STARTS for reusable starts.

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

## Python API

Import evaluate, history and status from environment.

- `evaluate("policy.py", seeds=list(STARTS[:1]), fold="exploration")` submits a frozen source
  copy and returns only after all requested episodes finish. Each starts with
  a new policy instance and reset(), ending on game-over or the rollout horizon in CONDITIONS.md. For any protected fold declared in CONDITIONS.md, omit seeds.
- Results include the observed return and decisions, with a history handle
  when a trajectory has been recorded. Guarded returns are bounded returns, not natural full-game
  returns. Source edits cannot change an evaluation already in progress.
- `history(handle, start=0, stop=None, fields=None)` yields the recorded
  episode's public reset and transition records. No simulation occurs.
- `status()` reports time, frames and remaining validation folds.

There is no session/reset/step/probe interface, asynchronous evaluation,
a separate cancellation command or a learner-selected rollout horizon.
Policy code may use observation-dependent actions and its own episode memory.
Every requested episode executes the frozen policy up to game-over or guard.
Requests from the capsule must be sequential.

## CLI

`python lab.py evaluate --seeds 0 --output trial.json` evaluates policy.py at
the fixed horizon. Select another file with --policy. If CONDITIONS.md offers protected folds, choose one with --fold and omit --seeds. Use --output to
retain the complete result or --verbose to print it. `python lab.py status`
shows remaining resources. Read recorded histories through environment.history.

## Resources and failures

Each chunk reserves up to four frames per requested decision, reconciled to
actual frames on success. Failed chunks retain their reservation and completed
work remains charged. Interrupted rollouts retain measured prefixes and recorded history. The panel score stays incomplete. Invalid requests fail before simulation. A mailbox timeout
does not cancel an outstanding request; inspect its response before retrying.
The client reports the response path on timeout. There are no automatic retries.

## Submission

Leave policy.py defining Policy(), optional reset(), and act(observation)
returning an integer 0–17. A new instance is created for each episode and reset()
is called if present. Instance attributes persist between decisions of that episode.
The file must be at most 200 KB and use only Python standard-library imports.
During isolated evaluation it receives only the supplied observations and its
own instance state, without file, network or development-service access.

## Game observation vocabulary

{{SCHEMA}}
