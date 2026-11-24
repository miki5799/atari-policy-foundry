Phoenix uses a 160 x 210 screen, origin top-left; x increases right, y down.
Public categories: Player, PlayerMissile, EnemyMissile, Shield, Phoenix, GreenPhoenix,
BlueBat, RedBat, BatWing, Boss, BlueBlock, RedBlock, GreenBlock, PlayerScore, Lives.

Boxes use the drawn sprite sizes at the drawn positions. The
waves repeat in five types, recognisable by what is drawn: formations of Phoenix birds (the
second kind drawn as GreenPhoenix while holding formation), a wave of BlueBat, a wave of
RedBat, and the Boss. The wave number itself is not shown. A bat is a body box plus BatWing
boxes for each wing that is still attached; wing box sizes follow the flapping pose, and a
dying bat is one wider box. A Phoenix box changes size while diving or dying. Boss is the core
ship; BlueBlock, RedBlock and GreenBlock are the barrier blocks around it (blocks that touch
in one row are reported as one box, so x and width are multiples of 4; heights are 2, 3 and
3). Shield is the shield drawn around the player while it is active. Enemy missiles of the boss
wave are listed only once visible. All orientations are null.

HUD values: PlayerScore is the displayed score (up to five digits); Lives is the number of
life icons shown. HUD boxes have zero size. Omitted: the floor, the shield recharge state,
enemy movement and attack modes, wave number, velocities, timers and random state. The shield
is drawn on every fourth frame in the original; it is reported for as long as it is active.

The eight native actions are NOOP, FIRE, RIGHT, LEFT, DOWN (shield; the ship cannot move
while it is active), RIGHTFIRE, LEFTFIRE and DOWNFIRE. For the common 18-action interface,
UP maps to NOOP, UPFIRE to FIRE, UPRIGHT and DOWNRIGHT to RIGHT, UPLEFT and DOWNLEFT to LEFT,
UPRIGHTFIRE and DOWNRIGHTFIRE to RIGHTFIRE, UPLEFTFIRE and DOWNLEFTFIRE to LEFTFIRE.
