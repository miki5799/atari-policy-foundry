Skiing uses a 160 x 210 screen, origin top-left; x increases right, y down.
Objects are JAXtari's native object observation (`_get_observation`), named after OCAtari's objects; boxes are JAXtari's, not drawn sprite outlines. The right flag of each gate and Clock are added.

Public categories: Player, Flag, Tree, Mogul, Score, Clock. Player is the skier, always at the
same y; its orientation is the ski direction in whole degrees: 270, 292, 315 and 337 point
progressively less far left, 22, 45, 67 and 90 progressively further right. The value is the angle of the drawn
skier; the two headings nearest straight downhill on each side share 337 or 22. A gate is two Flag boxes 32 pixels apart in x. Tree and
Mogul are the obstacles; objects entering at the bottom are listed slightly before they
appear.

HUD values: Score is the displayed gate counter, which counts down from 20 as gates are
passed; Clock is the elapsed time in whole seconds. HUD boxes have zero size. Omitted: the
black side borders, jump state, collision and speed state and all random state.


