Asteroids uses a 160 x 210 screen, origin top-left; x increases right, y down. Positions
wrap around the playfield edges, and boxes near an edge may extend past the screen.
Objects are JAXtari's native object observation (`_get_observation`), named after OCAtari's objects; boxes are JAXtari's, not drawn sprite outlines.

Public categories: Player, Asteroid, PlayerMissile, PlayerScore, Lives. Asteroid boxes show
the asteroid size: large 16 x 28, medium 8 x 14, small 4 x 8. Player orientation is the ship
heading 0..15: 0 points up and each step is 22.5 degrees counter-clockwise (the direction LEFT
turns). The ship is absent while it is respawning. Asteroid and missile orientation are null.
The original game alternates ship and asteroids between frames; all live objects are reported
together.

HUD values: PlayerScore and Lives. HUD boxes have zero size. Omitted: the bars at the top and
bottom, asteroid colours, explosion animations, movement directions, velocities, timers and
random state.


