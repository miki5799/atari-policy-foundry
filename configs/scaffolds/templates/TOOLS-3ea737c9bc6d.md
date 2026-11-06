# Experimental evaluate-only service

The operational rules and examples here take precedence over generic client
defaults. Observation, action, policy and game-schema rules below still apply.
Exactly one admitted evaluation
attempt per role is allowed: exploration (both declared exploration starts),
validation-a (four private starts), validation-b (four private starts, after A).
The synchronous mailbox API may omit exploration seeds to use both declared
starts. The CLI requires explicit exploration --seeds; protected seeds must be
omitted in both interfaces. Each episode has a
10K native-frame ceiling. An admitted request consumes its attempt even if
initialization or rollout fails; there is no replacement attempt. A malformed
request does not run games. Async evaluation.submit must use workers=1; retain
its opaque job ID to collect evaluation.result, cancel or release your own job.
Running results contain no episode prefix. This Blind condition supplies no returns, histories, actual frame or
decision counts, episode ends, or gameplay errors. A completed status
means only service completion, including a failed consumed attempt;
it never asserts successful gameplay. Pre-admission requests may be
rejected. Async receipt IDs support collection even if no backend job
was created. Cancel/release return receipt acknowledgements only;
collect result to wait for service completion. Budget status includes
remaining wall safety and consumed role counts, not frame consumption.
Local Python syntax checks remain available as in the other conditions.
Interactive open/reset/observe/steps/clone/restore/probe operations are denied
by the service, even if called directly. Private seed identities are not returned.
The current saved policy.py and required A/B folds still govern held finish.
The 100K frame ceiling and 7200s wall safety remain; natural ends may use less.

## Permitted call examples

These are alternatives for the same one-shot panels, not extra attempts.

```python
from environment import submit_evaluation
EXPLORATION_STARTS = [0, 1]
job = submit_evaluation('policy.py', seeds=EXPLORATION_STARTS,
                        fold='exploration', max_decisions=2500, workers=1)
result = job.wait()
# For validation-a, then validation-b, omit seeds:
job = submit_evaluation('policy.py', fold='validation-a',
                        max_decisions=2500, workers=1)
result = job.wait()
```

The synchronous API uses the same frozen source and can omit exploration seeds:

```python
from pathlib import Path
from lab import exchange
reply = exchange({'op': 'evaluate', 'source': Path('policy.py').read_text(),
                  'fold': 'exploration', 'max_decisions': 2500})
```

The existing synchronous CLI equivalent (no worker option) is:

```sh
python lab.py evaluate --seeds 0 1 --max-decisions 2500 --verbose
python lab.py evaluate --fold validation-a --max-decisions 2500 --verbose
```

History handles and experiment.history are unavailable in this run.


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


## Submission

Leave policy.py defining Policy(), optional reset(), and act(observation)
returning an integer 0–17. A new instance is created for each episode and reset()
is called if present. Instance attributes persist between decisions of that episode.
The file must be at most 200 KB and use only Python standard-library imports.
During isolated evaluation it receives only the supplied observations and its
own instance state, without file, network or development-service access.

## Game observation vocabulary


{{GAME_TITLE}} uses a 160 x 250 screen, origin top-left; x increases right, y down.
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
