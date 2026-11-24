Asteroids uses a 160 x 210 screen, origin top-left; x increases right, y down. Objects live
between the black bars at the top (y 0 to 18) and bottom (y 195 to 210); parts outside the
playfield are clipped. Positions wrap around the playfield edges.

Public categories: Wall, Player, PlayerMissile, LargeAsteroid, MediumAsteroid, SmallAsteroid,
PlayerScore, Lives. Wall is the two bars. Boxes use the drawn sprite sizes: ship 4 to 6 by 8
to 10 depending on heading, missile 1 x 2, large asteroid 16 x 28, medium 8 x 14, small
4 x 8. Player orientation is the drawn ship heading 0..15: 0 points up and each step is
22.5 degrees counter-clockwise (the direction LEFT turns); it is null while the ship
explosion is shown. The ship is absent while it is respawning or in hyperspace. Asteroid
orientation is null. The original game alternates ship and asteroids between frames; all
live objects are reported together.

HUD values: PlayerScore and Lives are the displayed score and life digit. HUD boxes have zero
size. Omitted: asteroid colours, explosion animations, asteroid movement directions,
velocities, respawn and hyperspace timers, and random state.

The fourteen native actions are NOOP, FIRE, UP (thrust), RIGHT, LEFT (rotate), DOWN
(hyperspace), UPRIGHT, UPLEFT and the FIRE combinations of UP, RIGHT, LEFT, DOWN, UPRIGHT and
UPLEFT. For the common 18-action interface, DOWNRIGHT maps to RIGHT, DOWNLEFT to LEFT,
DOWNRIGHTFIRE to RIGHTFIRE and DOWNLEFTFIRE to LEFTFIRE.
