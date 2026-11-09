# Task

Produce a standalone Python policy for {{GAME_TITLE}} under the public semantic-object
interface below. The objective is to maximize the sum of unclipped native rewards
over the specified evaluation episode. Use only this brief and data explicitly
supplied in the current request. Do not use environment, file, network, command,
or other tool interaction during generation.

# Submission and policy interface

Return exactly one JSON object with exactly the string key `source`. Its value is
the complete source of one standalone UTF-8 Python file, at most 200,000 bytes.
The JSON response must be at most 1 MiB. No Markdown fences or additional fields.
Complete this generation naturally within the supplied 900-second interval;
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
| `orientation` | `None` for all {{GAME_TITLE}} objects |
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

{{GAME_TITLE}}'s six native actions are IDs 0–5. The public 18-action mapping is
`[0,1,2,3,4,5,2,2,5,5,1,1,1,1,1,1,1,1]`: any FIRE combination maps to FIRE,
UPRIGHT/UPLEFT to UP, and DOWNRIGHT/DOWNLEFT to DOWN. There is no simultaneous
movement-plus-FIRE action. Each decision repeats the selected action for up to
four native frames, stopping early at natural termination. Sticky probability
is zero. There is no automatic startup action or restart after episode end.

# Evaluation budget

Screening episodes have at most 10,000 native frames each; the selected policy's
final episodes use the horizon in the effective conditions. Natural endings can occur
earlier. Return is the unclipped native reward sum until that endpoint. Startup
and all actual simulation frames count. No restart is used to fill a short
episode. No evaluation observations or starts are available through tools during
generation. The supplied request contains all permitted additional information.

# Shared search protocol

There are four planned candidate-generation slots, each in a fresh context.
Each available candidate has one A2 development panel of two episodes, at most
10,000 native frames each. Own earlier source/status and complete scalar A2
mean or a defined missing/error status are usable only when explicitly supplied
in the request; no A2 feedback should be assumed if it is absent. No evaluation
tools, trajectories or private start identities are available during generation.
After all four terminal candidates are frozen, a coordinator privately evaluates
each eligible candidate on the same V3 panel of three episodes, each at most
10,000 native frames. The common external selector takes the highest complete
valid V3 arithmetic mean return; ties go to the lowest generation slot number.
Only that selected immutable policy can enter the independent final evaluation
declared in the effective conditions. V3 and final outcomes are never supplied
for further generation. Missing or technical failures are not zero scores; no
eligible selection means no final policy, with no repair or replacement.

# Shared public facts: {{GAME_TITLE}} regime bridge v1

These are shared public task facts, without previous policies or results.
Objective: maximize cumulative unclipped native return until natural game-over
or the final horizon, whichever occurs first. Dynamics and horizon are specified
in the effective conditions; there is no automatic restart.

The task uses the default single-player game with magic bombs. There is no
public game-select control; the manual lists other cartridge modes only as
background. Platform objects describe solid horizontal segments, including
visible gaps between segments: they do not fill the holes.

# Policy API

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
requests; this is not a hard allocation guarantee.

# Public observation/action schema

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

# Public game manual

{{GAME_TITLE}}(tm)

{{GAME_TITLE}} has captured the girl and put her on top of the Empire State Building. You must climb up and save her. But watch out, {{GAME_TITLE}} is throwing bombs. If you're quick, you can jump over them and score points. But if you miss, you'll be blown to bits. Some of the bombs are magic. if you jump them, you'll score extra points and get boosted to the next higher floor. There are holes in some of the floors too. You have to take a running jump to get over these, or else you'll fall through...and splat.

INSTRUCTIONS

Use your joystick controllers with this TIGERVISION(tm) game cartridge. For a one player game, use the left joystick only. Hold the joystick with the red button to your upper left.

NOTE:

Make sure the console unit is turned off when removing or plugging in the game cartridge.

GAME SELECTION:

Turn the console unit on. The game number will be displayed at the top of the TV screen. See the game feature chart for the particular features associated with each game number. Press the game select switch to select the desired game number.

STARTING THE GAME

When you are ready to play, press the game reset switch. {{GAME_TITLE}} will jump up to the seventh floor of the building and put the girl on top of the building. You will start with three men, displayed at the lower left of the TV screen for player one: at the lower right for player two. When your man is killed, the number of men you have left will be displayed. When you've lost your third man, the game is over. At the end of a two player game, the players' scores will be displayed alternately. Player one's score will be displayed with a man at the lower left, player two's with a man at the lower right.

JOYSTICK CONTROLLER ACTION

You control the man with your joystick. Move the handle left and the man will walk to the left. Move the handle right and the man will walk to the right. When the man is at the foot of one of the ladders, push the handle forward and the man will climb up. Pull the handle back and the man will climb back down. When the man is standing, press the red button on the joystick and the man will jump straight up. if the man is walking, press the red button and the man will jump in an arc. When the man is climbing, he can't jump. Also, when the man is on the top floor of the building, he can't jump.

SCORING

Jumping over a bomb will add 25 points to your score. Jumping over a magic bomb will add 125 points to your score. Bonus points are displayed at the top right of the TV screen. The bonus points start at 990 and count down at 10 points per second. When the man reaches the top of the building, the bonus points will be added to your score. The faster you get the man to the top, the higher your bonus. If the bonus points reach zero, your man is killed.

_____________________________________________________________________
GAME FEATURE CHART

+--------+-----------+-------+-------+
| GAME   | NUMBER OF | MAGIC | BOMB  |
| NUMBER | PLAYERS   | BOMBS | SPEED |
+--------+-----------+-------+-------+
|   1    |     1     |  YES  | SLOW  |
|   2    |     2     |  YES  | SLOW  |
|   3    |     1     |   NO  | SLOW  |
|   4    |     2     |   NO  | SLOW  |
|   5    |     1     |  YES  | FAST  |
|   6    |     2     |  YES  | FAST  |
|   7    |     1     |   NO  | FAST  |
|   8    |     2     |   NO  | FAST  |
+--------+-----------+-------+-------+
