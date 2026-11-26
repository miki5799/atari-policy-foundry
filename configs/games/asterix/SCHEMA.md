Asterix uses a 160 x 210 screen, origin top-left; x increases right, y down.
Public categories: Player, Lyre, the current character's collectibles, PlayerScore, Lives.
Collectibles while playing Asterix: Cauldron, Helmet, Shield, Lamp. While playing Obelix:
Apple, Fish, BoarLeg, Mug, Cauldron. Objects move in eight horizontal lanes; an object's y
identifies its lane.

Boxes are JAXtari's object boxes, not pixel-exact sprite outlines, clipped to the screen; objects fully off screen
are omitted. All orientations are null. While the full-screen wave picture is shown between
characters, no objects or HUD values are present.

HUD values: PlayerScore is the displayed score; Lives is the number of reserve player icons.
HUD boxes have zero size. Omitted: stage lines and borders, score popups, velocities, timers
and random state.

The nine native actions are NOOP, UP, RIGHT, LEFT, DOWN, UPRIGHT, UPLEFT, DOWNRIGHT and
DOWNLEFT. For the common 18-action interface, FIRE maps to NOOP and every other action
containing FIRE maps to its movement part (UPFIRE to UP, RIGHTFIRE to RIGHT, and so on).
