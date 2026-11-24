Venture uses a 160 x 210 screen, origin top-left; x increases right, y down. The rows always
describe the single screen being drawn: the hall (the central map) or one treasure room.
Entering or leaving a room replaces all of them. Hidden rooms and doorway links are not
reported. All orientations are null.

Public categories: Wall, Player, Enemy, Chaser, Treasure, Laser, AimDot, PlayerMissile,
PlayerScore, Lives. Wall boxes are merged runs of the drawn walls of the current screen.
Player is a 1 x 2 dot in the hall and an 8 x 12 figure in a room. Enemy boxes are the
monsters drawn on this screen (their size depends on the screen). Chaser (6 x 16) is the
extra pursuer that appears in a room after a while. Treasure is the chest of the current
room while it has not been collected. Laser is four moving bars (two vertical 4 x 20, two
horizontal 20 x 4) that exist only in the first room of the first world. AimDot is the small
dot drawn ahead of the player in rooms while no shot is in flight; PlayerMissile (4 x 4) is
the shot in flight. All boxes are the drawn sprite sizes at the drawn positions.

HUD values: PlayerScore is the displayed six-digit score; Lives is the number of reserve life
icons (up to 3). HUD boxes have zero size. Omitted: dead-monster corpses, doorway and portal
geometry, monster speed, kill bonuses, chaser timer, velocities and random state.

All 18 ALE actions are forwarded unchanged to native JAXAtari.
