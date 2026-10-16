# Task

Produce a standalone Python policy for King Kong under the public semantic-object
interface below. The objective is to maximize the sum of unclipped native rewards
over the specified evaluation episode. Use only this brief and data explicitly
supplied in the current request. Do not use environment, file, network, command,
or other tool interaction during generation.

# Submission and policy interface

Return exactly one JSON object with exactly the string key `source`. Its value is
the complete source of one standalone UTF-8 Python file, at most 200,000 bytes.
The JSON response must be at most 1 MiB. No Markdown fences or additional fields.
Complete this generation naturally within the supplied 300-second interval;
there is no additional repair or retry opportunity for this submission.

Use Python 3.12 and only standard-library imports. Do not import environment,
simulator, JAX, NumPy, third-party packages, local modules, or development tools.
The submitted file must define a callable `Policy` that can be called with no
arguments to construct an object. That object must have a callable `act` whose
bound signature accepts one positional observation with no additional required
arguments. `act(observation)` must return a Python `int` from 0 through 17;
`bool`, strings, floats, and out-of-range integers are invalid actions.

An optional `reset()` method must accept no arguments and complete successfully.
A fresh sandboxed process and policy instance are created for each episode, then
`reset()` is called if present. Instance attributes persist between decisions
within that episode. Do not rely on state surviving between episodes.

Before gameplay, the isolated worker compiles the source, constructs `Policy`,
checks the callable `act` signature, and calls optional `reset`. It does not call
`act` or supply an observation at this stage. Passing this admission establishes
only that limited interface check; subsequent actions can still fail.

The worker has no repository, game-state, file-write, network, process-launch,
or development-service access. Source loading/initialization has a 10-second
request deadline; `reset` and each `act` request have a 2-second deadline.
The worker checks a 512-MiB resident-memory high-water threshold between
requests; this is not a hard allocation guarantee. The complete prompt has a
2-MiB UTF-8 limit, including wrapper and supplied context.

# Observation and state

Each call to `act` receives a plain dictionary with exactly these keys:

```json
{"objects": [], "episode_step": 0}
```

`episode_step` is a nonnegative integer decision counter, starting at zero after
reset. Each item in `objects` has exactly the following fields:

| Field | Type and meaning |
|---|---|
| `category` | Public category string listed below |
| `x`, `y` | Integer top-left semantic box position |
| `width`, `height` | Integer semantic box dimensions |
| `hud` | Boolean indicating a HUD value |
| `orientation` | `None` for all King Kong objects |
| `value` | Integer for HUD objects, otherwise `None` |

The screen is 160 by 250. Origin is top-left; x increases right and y increases
down. Public categories are `Player`, `Kong`, `Princess`, `Bomb`, `MagicBomb`,
`Platform`, `Ladder`, `PlayerScore`, `BonusPoints`, and `Lives`. Inactive or
offscreen dynamic objects are omitted; dynamic boxes are clipped to the screen.
Boxes are semantic renderer-aligned descriptions, not guaranteed collision
bounds or pixel-perfect outlines. Static visible Platform and Ladder boxes can
remain present when sprites overlap them. Object list order is not an identity.

HUD boxes have zero size at (0,0). `PlayerScore` is the displayed four-digit
score and `BonusPoints` the displayed three-digit bonus. `Lives` is present only
while the corresponding life icons are shown. No level index, movement mode,
velocity, collision flag, future timer, RNG state, object slot ID, episode seed,
native state, reward, or evaluator metadata is passed to `act`.

# Action contract

| ID | Name | ID | Name |
|---:|---|---:|---|
| 0 | NOOP | 9 | DOWNLEFT |
| 1 | FIRE | 10 | UPFIRE |
| 2 | UP | 11 | RIGHTFIRE |
| 3 | RIGHT | 12 | LEFTFIRE |
| 4 | LEFT | 13 | DOWNFIRE |
| 5 | DOWN | 14 | UPRIGHTFIRE |
| 6 | UPRIGHT | 15 | UPLEFTFIRE |
| 7 | UPLEFT | 16 | DOWNRIGHTFIRE |
| 8 | DOWNRIGHT | 17 | DOWNLEFTFIRE |

King Kong's six native actions are IDs 0–5. The public 18-action mapping is
`[0,1,2,3,4,5,2,2,5,5,1,1,1,1,1,1,1,1]`: any FIRE combination maps to FIRE,
UPRIGHT/UPLEFT to UP, and DOWNRIGHT/DOWNLEFT to DOWN. There is no simultaneous
movement-plus-FIRE action. Each decision repeats the selected action for up to
four native frames, stopping early at natural termination. Sticky probability
is zero. There is no automatic startup action or restart after episode end.

# Evaluation budget

Screening episodes have at most 5,000 native frames each; the selected policy's
final episodes have at most 200,000 native frames each. Natural endings can occur
earlier. Return is the unclipped native reward sum until that endpoint. Startup
and all actual simulation frames count. No restart is used to fill a short
episode. No evaluation observations or starts are available through tools during
generation. The supplied request contains all permitted additional information.
