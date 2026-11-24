Enduro uses a 160 x 210 screen, origin top-left; x increases right, y down. The road area
runs from y 50 (horizon) to y 153; the black bar below it hides everything from y 154.
All orientations are null.

Public categories: Road, Player, Opponent, LevelFlags, Distance, CarsLeft, Day, Weather.
Road is a set of one-pixel-high boxes, one every 6 scanlines from y 50 down, each spanning
from the left to the right road boundary line at that scanline (both lines included); they
show the road's position and curve. Player is the own car (16 x 11). Opponent boxes are the
other cars; their size shrinks with distance (12 x 8 nearest down to 2 x 1). At night only
the car lights are drawn but the box keeps the car size. In fog, road spans and cars above
y 80 are not drawn and are omitted. LevelFlags (32 x 9) is the pair of green flags shown in
place of the car counter once the day's goal is reached.

HUD values: Distance is the odometer in tenths of a kilometre (value 12345 is 1234.5 km,
shown modulo 10000 km); CarsLeft is the displayed number of cars still to pass (absent while
the flags are shown); Day is the displayed day digit; Weather is the sky and ground colour
scheme: 0 to 2 day, 3 snow, 4 to 11 sunset stages, 12 night, 13 fog, 15 dawn. HUD boxes have
zero size. Omitted: sky, mountains, track stripe animation, the score panel, car body
colours, and speed, collision and random state.

The nine native actions are NOOP, FIRE (accelerate), RIGHT, LEFT, DOWN (brake), DOWNRIGHT,
DOWNLEFT, RIGHTFIRE and LEFTFIRE. For the common 18-action interface, UP maps to NOOP,
UPRIGHT to RIGHT, UPLEFT to LEFT, UPFIRE and DOWNFIRE to FIRE, and the remaining diagonal
fire actions to RIGHTFIRE or LEFTFIRE.
