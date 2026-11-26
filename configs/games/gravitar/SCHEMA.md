Gravitar uses a 160 x 210 screen, origin top-left; x increases right, y down. There are three
views and the rows describe only the current one: the solar map, the inside of a planet
(including the reactor), and the saucer arena. Ship, shots and the HUD exist in every view.
Objects are JAXtari's native object observation (`_get_observation`), named after OCAtari's objects; boxes are JAXtari's, not drawn sprite outlines. OCAtari has no Gravitar; PlayerMissile, Shield, PlayerScore and ReactorTimer are added.

Public categories: Player, PlayerMissile, EnemyMissile, Shield, Planet, Reactor, Obstacle,
SpawnMarker, Saucer, Terrain, Bunker, FuelTank, Ufo, ReactorTarget, Fuel, PlayerScore, Lives,
ReactorTimer. Player is the ship; orientation is its heading 0..15: 0 points up and each step
is 22.5 degrees clockwise (4 right, 8 down, 12 left). Shield is listed while the shield
action is held. Solar map: Planet, Reactor (the reactor planet icon), Obstacle and SpawnMarker;
cleared planets and a destroyed reactor are not drawn and are omitted. Saucer is listed on the
map and in the arena. Inside a planet: Terrain boxes outline the landscape; Bunker is a ground
cannon, FuelTank a fuel pickup and Ufo the flying enemy; ReactorTarget is the marked
destination in the reactor planet.

HUD values: Fuel, PlayerScore, Lives and ReactorTimer (seconds left, only inside the reactor
planet). HUD boxes have zero size. Omitted: the thruster flame, the tractor beam, explosion
animations, other planets' contents, bunker hit points, timers, velocities, gravity and
random state.


