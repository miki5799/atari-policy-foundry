Bank Heist uses a 160 x 210 screen, origin top-left; x increases right, y down.
Objects are JAXtari's native object observation (`_get_observation`), named after OCAtari's objects; boxes are JAXtari's, not drawn sprite outlines. Wall is added from the drawn city.

Public categories: Wall, Player, Police, Bank, Dynamite, Score, Life, Gas_Tank. Wall boxes are
the non-black parts of the city picture currently shown: the city blocks and the two coloured
HUD panels. Cars drive on the black streets. Player is the own car and Police the police cars;
their orientation is the driving direction in degrees clockwise from up (90 right, 180 down,
270 left).
Player, Police, Bank and Dynamite boxes are the native 8 x 8 collision boxes. Bank lists the
banks currently on screen and Dynamite a placed charge.

HUD values: Score is the money; Life the number of lives; Gas_Tank the fuel left. HUD boxes
have zero size. Omitted: the refill marker, temporary bank score numbers, other cities, spawn
timers, speed and random state.


