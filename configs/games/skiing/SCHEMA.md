Skiing uses a 160 x 210 screen, origin top-left; x increases right, y down. Only the slope
window is visible: x 8 to 152 and y 32 to 178. Boxes are clipped to it, and objects outside
it are omitted.

Public categories: Player, BlueFlag, RedFlag, Tree, Mogul, GatesLeft, Time. Boxes use the
drawn sprite sizes at the drawn positions. Player is the skier, always at the same y;
orientation is the index 0..7 of the drawn sprite, from 0 (skis pointing far left) through
3 and 4 (facing downhill) to 7 (pointing far right), and null while the fallen sprite is
shown. A gate is two flag boxes of the same category 32 pixels apart in x (left and right
pole); gates are blue, and the final gate uses RedFlag. Tree and Mogul are the drawn
obstacles. Only objects currently in the window appear.

HUD values: GatesLeft is the displayed gate counter, which counts down from 20 as gates are
passed. Time is the displayed elapsed time in whole seconds (minutes times 60 plus seconds);
the last two displayed digits are not reported. HUD boxes have zero size. Omitted: the black
side borders, jump state, collision and speed state, gate-passed flags and all random state.

The three native actions are NOOP, RIGHT and LEFT; each RIGHT or LEFT turns the skis by one
heading step. For the common 18-action interface, every action containing RIGHT maps to
RIGHT, every action containing LEFT maps to LEFT, and all others (FIRE, UP, DOWN, ...) map
to NOOP.
