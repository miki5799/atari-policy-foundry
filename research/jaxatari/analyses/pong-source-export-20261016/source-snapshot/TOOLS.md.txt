# Prepared public interface

The unchanged environment.py and lab.py are the Foundation public mailbox
clients. Importing them does not import a simulator. There is no running broker,
mailbox authority or execution launcher in this preparation. Their wider APIs do
not grant permission to evaluate policies, use protected folds or start finals.

The proposed scripted interface is Environment.reset(exploration_seed,
max_decisions=8), observe(), step(action), history() and close(). This text does
not itself enforce an operation allowlist: a future separately pinned runner must
bind/enforce its actual budget, deadline and allowed operations.

Current semantic observation objects are Player, Opponent and Ball bounding
boxes, plus HUD PlayerScore and OpponentScore. Non-HUD coordinates/dimensions
are integer public screen geometry. Orientation is None. Public objects contain
category, x, y, width, height, hud, orientation and value; no hidden velocity,
native RNG, slot IDs or clone/restore state is provided.

The public vocabulary is ALE action0..17; Runtime translates to the compact
native Pong ACTION_SET. RIGHT(3) and RIGHTFIRE(11) move the right paddle up;
LEFT(4) and LEFTFIRE(12) move it down. UP(2) translates to NOOP for Pong. FIRE
variants match paddle direction only: a later player-ball contact may change ball
speed. Every decision repeats4 native frames unless natural game-over stops it.
Frame/end counters and reward are returned by the unchanged Runtime protocol.
