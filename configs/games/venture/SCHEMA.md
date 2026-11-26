Venture uses a 160 x 210 screen, origin top-left; x increases right, y down. The rows
always describe the single screen being drawn: the hall (the central map) or one treasure
room. Entering or leaving a room replaces all of them. All orientations are null.
Objects are JAXtari's native object observation (`_get_observation`), named after OCAtari's objects; boxes are JAXtari's, not drawn sprite outlines. The static walls are added from the drawn screen.

Public categories: Wall, Player, Hallmonsters, Enemy, Door, Collectable, Shot, Score, Life.
Wall boxes are the drawn walls of the current screen, and in the first room of the first
world also its four moving walls. Player is a small dot in the hall and a figure in a room.
Hallmonsters are the monsters of the hall, including the one that enters a room after a while;
Enemy are the monsters of a room, also while their corpse is shown. Door boxes are the open
doorways into rooms. Collectable is the treasure of the current room while it has not been
collected. Shot is the arrow in flight.

HUD values: Score and Life. HUD boxes have zero size. Omitted: the aiming dot, monster types,
monster speed, kill bonuses, timers, velocities and random state.


