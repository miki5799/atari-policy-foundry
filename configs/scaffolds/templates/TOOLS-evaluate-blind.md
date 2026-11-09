# Public tools

Read CONDITIONS.md for the effective conditions. Use run_conditions.STARTS for reusable starts.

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
The current saved policy and completion requirements are specified in CONDITIONS.md.

## Permitted call examples

These are alternatives for the same one-shot panels, not extra attempts.

```python
from run_conditions import STARTS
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
from run_conditions import STARTS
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

## Submission

Leave policy.py defining Policy(), optional reset(), and act(observation)
returning an integer 0–17. A new instance is created for each episode and reset()
is called if present. Instance attributes persist between decisions of that episode.
The file must be at most 200 KB and use only Python standard-library imports.
During isolated evaluation it receives only the supplied observations and its
own instance state, without file, network or development-service access.

## Game observation vocabulary

{{SCHEMA}}
