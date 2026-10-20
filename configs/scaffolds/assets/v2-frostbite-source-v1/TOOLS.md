# Interface

Create policy.py with Policy(), optional reset(), and act(observation) returning
an integer action 0..17. The final artifact is one Python file, at most 200 KB,
with standard-library imports. Your learning tools may use multiple files.
The policy runs in an isolated process with observation and its own memory only;
memory resets per episode. No simulator, filesystem, network or clone access.

Observation: {"objects": [...], "episode_step": n}. Every object has category,
x, y, width, height, hud, orientation and value. Inactive objects are omitted.
Coordinates/sizes are integer semantic boxes; HUD values have zero-size boxes
at (0,0), not screen geometry. orientation is degrees or null; value is an integer
for HUD entries, otherwise null. No stable object IDs, velocities or simulator
object.state. The game's exact category vocabulary follows below.

Action IDs: 0 NOOP, 1 FIRE, 2 UP, 3 RIGHT, 4 LEFT, 5 DOWN, 6 UPRIGHT, 7 UPLEFT,
8 DOWNRIGHT, 9 DOWNLEFT, 10 UPFIRE, 11 RIGHTFIRE, 12 LEFTFIRE, 13 DOWNFIRE,
14 UPRIGHTFIRE, 15 UPLEFTFIRE, 16 DOWNRIGHTFIRE, 17 DOWNLEFTFIRE.
Each decision advances up to four native frames. Independently per frame,
probability 0.25 repeats the previous executed action. Unclipped native rewards
are summed. Native game-over ends an episode; no life or automatic reset.
Decision guards are reported separately from natural termination.

# Experiments

Learning interval: {{LEARNING_START_UTC}} to {{LEARNING_DEADLINE_UTC}}.
Budget: {{NATIVE_FRAME_BUDGET}} native frames and at most {{LEARNING_SECONDS}}
seconds. Every branch/replay is charged. Failed requests retain their reservation.
Empty, syntax-invalid, unconstructible policies, missing/noncallable act or an
act signature that cannot accept one observation, and
reset failures are rejected by a disposable isolated worker before reserving
frames. Later execution failures retain their reservation. Validation takes wall
time from the same learning interval and performs no environment steps.
Use development seeds 0..7; final seeds/results remain outside this capsule.

python3 lab.py status
python3 lab.py evaluate --policy policy.py --seeds 0 1 --max-decisions 3000 --output trial.json
python3 lab.py probe --checkpoint OPAQUE_ID --actions '[[0,1],[2,3]]' --output probe.json

python3 and python select the supervisor-verified existing Python 3.12 runtime
with standard-library modules and capsule-local imports. Shell tools use a
non-login shell so system login files cannot replace the selected PATH.
lab.py prints a concise JSON summary by default, including when --output saves
the complete response. --verbose prints the full JSON. Full traces always remain
in mailbox/responses and in any requested --output file; these files use compact
JSON without dropping detail. Failed responses print ok:false and exit nonzero.

An evaluation request accepts up to two seeds and 27,000 decisions per episode.
Reports include sampled public traces (up to 256), the first eight life-loss
windows, up to eight reward/terminal windows, and four recent checkpoints.
Checkpoints default to every 50 decisions; --checkpoint-stride accepts 1..50.
Reward/terminal windows default to the first eight; --event-retention latest
keeps the latest eight instead. Each window contains up to 16 transitions and
its four most recent checkpoints. Referenced checkpoints remain probeable;
unreferenced ones expire, with at most 136 retained across two seeds.
For example: python3 lab.py evaluate --policy policy.py --seeds 0 --max-decisions 3000 --checkpoint-stride 4 --event-retention latest --output trial.json
New evaluations expire previous checkpoints. Probe accepts up to
eight sequences of 1..128 actions, replaying the same saved environment and
random streams. It restores no policy memory and offers no RNG resampling.
A changed policy is tested from reset; own tools may analyze trajectories freely.

Raw-state inspection is disabled in this public-learning regime. Clone reports
contain only observations, requested actions, rewards and termination flags.
Keep requests sequential. A client timeout does not cancel the broker; check
the eventual response before retrying. At budget end leave policy.py and concise
MEMORY.md; the supervisor freezes and evaluates your chosen artifact.

# Game observation vocabulary

{{SCHEMA}}
