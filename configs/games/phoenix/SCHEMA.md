Phoenix uses a 160 x 210 screen, origin top-left; x increases right, y down.
Objects are JAXtari's native object observation (`_get_observation`), named after OCAtari's objects; boxes are JAXtari's, not drawn sprite outlines. Shield is added.

Public categories: Player, Player_Projectile, Enemy_Projectile, Phoenix, Bat, Boss,
Boss_Block_Blue, Boss_Block_Red, Boss_Block_Green, Shield, Score, Life. All orientations are
null. The waves repeat in five types: two of Phoenix birds, two of Bat and the Boss. A Bat box
includes the wings still attached, and a dying enemy keeps its box. Boss is the core ship;
the Boss_Block categories are the barrier blocks around it. Shield is the shield drawn
around the player while it is active; the original draws it on every fourth frame, and it is
reported for as long as it is active.

HUD values: Score and Life. HUD boxes have zero size. Omitted: the floor, the shield recharge
state, enemy movement and attack modes, wave number, velocities, timers and random state.


