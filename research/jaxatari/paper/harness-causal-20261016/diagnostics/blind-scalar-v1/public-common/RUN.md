Develop a policy for kingkong that maximizes expected cumulative raw return until
natural game-over or the common 200000-native-frame final
horizon, whichever comes first. The game manual is in GAME.md. Observations, actions,
available interfaces and technical limits are described in TOOLS.md.

Implement, test and improve your policy within the available budget. How you
approach this is up to you.

You have 100000 native simulation frames and
7200 seconds. All executed simulation steps count against the
budget. HNS values are reporting measures, not target thresholds.

Native simulation frames are the primary research budget. The absolute walltime
is an operational safety cap and may stop learning before all frames are used.
Final evaluation is a separate phase: 2 private starts, each
with a horizon of at most 200000 native frames. Natural
game-over and a fully reached horizon are equally eligible for the primary mean
over every predeclared final start. End classes are also reported separately.
Technical failures and operationally interrupted prefixes remain visible and
make that panel's primary mean incomplete; they are not dropped from its planned
denominator. An incomplete-panel available-case mean and the natural-only subset
are descriptive, not substitute primary scores. There is no survival bonus or
extra penalty for a legitimate reward-maximizing life sacrifice. These final
frames are additional to the learning budget.

Use only the provided information and permitted interfaces.

Leave a standalone policy.py by the end of the budget, defining Policy(),
optional reset(), and act(observation) -> int. Follow the size, import,
validation and isolation rules in TOOLS.md. The selected policy is then frozen
and independently evaluated.


Experimental evaluate-only information contract: TOOLS.md defines the restricted service; interactive environment operations are unavailable.


This run selects held-finish-ready-v1. When you decide to finish, first save your
current policy.py, complete and collect all your asynchronous evaluations, then
run `python lab.py finish` as your final tool command (or call
`environment.finish()` in that tool). Finishing below the frame ceiling is
allowed. The accepted command intentionally blocks until the service stops the
learner process tree; it does not return a success reply. Keep that tool call
waiting, and make no subsequent tool calls or final chat answer. A normal CLI
exit cannot qualify this revision's process closure. The original frame ceiling,
absolute safety deadline, validation prerequisites and current-policy selection
still apply; finish adds no frames, refunds, retries or earlier-policy fallback.


# Shared public facts: King Kong regime bridge v1

These are shared public task facts, without previous policies or results.
Objective: maximize cumulative unclipped native return until natural game-over
or 200000 native frames, whichever occurs first. Action repeat is 4, sticky
probability is 0, with no automatic restart or startup action.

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

# Public game manual

King Kong(tm)

King Kong has captured the girl and put her on top of the Empire State Building. You must climb up and save her. But watch out, King Kong is throwing bombs. If you're quick, you can jump over them and score points. But if you miss, you'll be blown to bits. Some of the bombs are magic. if you jump them, you'll score extra points and get boosted to the next higher floor. There are holes in some of the floors too. You have to take a running jump to get over these, or else you'll fall through...and splat.

INSTRUCTIONS

Use your joystick controllers with this TIGERVISION(tm) game cartridge. For a one player game, use the left joystick only. Hold the joystick with the red button to your upper left.

NOTE:

Make sure the console unit is turned off when removing or plugging in the game cartridge.

GAME SELECTION:

Turn the console unit on. The game number will be displayed at the top of the TV screen. See the game feature chart for the particular features associated with each game number. Press the game select switch to select the desired game number.

STARTING THE GAME

When you are ready to play, press the game reset switch. King Kong will jump up to the seventh floor of the building and put the girl on top of the building. You will start with three men, displayed at the lower left of the TV screen for player one: at the lower right for player two. When your man is killed, the number of men you have left will be displayed. When you've lost your third man, the game is over. At the end of a two player game, the players' scores will be displayed alternately. Player one's score will be displayed with a man at the lower left, player two's with a man at the lower right.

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
