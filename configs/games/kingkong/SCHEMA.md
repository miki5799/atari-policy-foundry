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
