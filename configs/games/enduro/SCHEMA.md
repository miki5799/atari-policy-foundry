Enduro uses a 160 x 210 screen, origin top-left; x increases right, y down. The road
runs from y 50 (horizon) down to the black bar at y 154. All orientations are null.
Objects are JAXtari's native object observation (`_get_observation`), named after OCAtari's objects; boxes are JAXtari's, not drawn sprite outlines. The HUD values except the road values are added from the displayed counters.

Public categories: Player, Car, PlayerScore, NumberOfCars, Level, RoadCurve, RoadLeft,
RoadRight. Player is the own car (16 x 11). Car boxes are the other cars; their size shrinks
with distance, and cars in fog or below the bar are omitted. At night only the car lights
are drawn but the box keeps the car size.

HUD values: PlayerScore is the odometer in tenths of a kilometre (value 12345 is 1234.5 km);
NumberOfCars is the number of cars still to pass, absent while the day's goal flags are
shown; Level is the day. RoadCurve is the road's signed curve offset at the horizon (0 straight), also while fog hides the horizon; RoadLeft and RoadRight are the distances in pixels from the own car to the
left and right road edge. HUD boxes have zero size. Omitted: the road outline, sky, weather,
car colours, and speed, collision and random state.


