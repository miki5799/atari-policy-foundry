Gravitar uses a 160 x 210 screen, origin top-left; x increases right, y down. There are three
views and the rows describe only the current one: the solar map, the inside of a planet
(including the reactor), and the saucer arena. All boxes are the drawn sprites at the drawn
positions. Ship, shots and the HUD exist in every view.

Public categories: Player, PlayerMissile, EnemyMissile, Shield, TractorBeam, ThrusterFlame,
Planet, Reactor, Obstacle, SpawnMarker, Saucer, Terrain, Bunker, GreenBunker, FuelTank, Ufo,
ReactorTarget, Fuel, PlayerScore, Lives, ReactorTimer.

Player is the ship; orientation is the index 0..15 of the drawn ship sprite: 0 points up and
each step is 22.5 degrees clockwise (4 right, 8 down, 12 left); it is null while the crash
sprite is shown. ThrusterFlame is listed while the thruster is firing. Shield (and, inside
planets, TractorBeam) are listed while the shield action is held. Solar map: Planet (four,
each with its own look), Reactor (the reactor planet icon), Obstacle and SpawnMarker are drawn
there; planets that have been cleared (and the reactor once destroyed) are no longer drawn.
Saucer is listed on the map and in the arena. Inside a planet: Terrain boxes are merged
runs of the drawn landscape; Bunker (orientation 0 upright, 1 upside down) and GreenBunker
are the ground cannons, FuelTank the fuel pickups and Ufo the flying enemy; ReactorTarget is
the marked destination in the reactor planet. PlayerMissile and EnemyMissile are the drawn
shots.

HUD values: Fuel (displayed five-digit number), PlayerScore (displayed six-digit number),
Lives (ship icons) and ReactorTimer (displayed seconds, only inside the reactor planet). HUD
boxes have zero size. Omitted: explosion animations, other planets' contents, bunker
cooldowns and hit points, enemy aim and spawn timers, velocities, gravity and random state.

All 18 ALE actions are forwarded unchanged to native JAXAtari. Actions containing UP thrust,
RIGHT and LEFT rotate the ship, DOWN actions use shield and tractor beam, and FIRE actions
shoot.
