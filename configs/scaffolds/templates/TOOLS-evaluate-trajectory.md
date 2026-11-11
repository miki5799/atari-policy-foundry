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
request does not run games. Each test call waits for its result. The reply
includes observed returns and frame counts, with interrupted returns marked as
prefixes. Only eligible episodes contribute to a complete panel score.
Interactive open/reset/observe/steps/clone/restore/probe operations are denied
by the service, even if called directly. Private seed identities are not returned.
The current saved policy and completion requirements are specified in CONDITIONS.md.

## Permitted call examples

The Python client uses the source captured when the request is sent.

```python
from environment import evaluate

result = evaluate('policy.py')
result = evaluate('policy.py', fold='validation-a')
```

The CLI accepts the same conditions:

```sh
python lab.py evaluate --seeds 0 1 --max-decisions 2500 --verbose
python lab.py evaluate --fold validation-a --max-decisions 2500 --verbose
```

Your evaluation replies include handles for recorded complete and partial trajectories. Use only these
with environment.request('history', history=handle, start=0, count=128)
to read public observation/action/reward rows.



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
