Breakout uses a 160 x 210 screen, origin top-left; x increases right, y down.
Public categories: Wall, Player, Ball, RedBrick, OrangeBrick, BrownBrick, YellowBrick,
GreenBrick, BlueBrick, PlayerScore, Lives. All orientations are null.

Wall is three boxes: the top bar (full width, y 17 to 32) and the left and right side walls
below it. Player is the paddle; it is always drawn 16 pixels wide. Ball (2 x 4) is listed
only while it is on screen: it is absent before the first FIRE and again after each lost
life until FIRE is pressed. Bricks are 8 x 6 pixels on a grid starting at x 8, y 57; the
six rows from top to bottom are red, orange, brown, yellow, green and blue, each with its
own category. Bricks that are still present and touch in one row are reported as one box
(x and width are multiples of 8); a gap in a row splits it into several boxes.

HUD values: PlayerScore is the displayed three-digit score (shown modulo 1000); Lives is the
displayed life digit. HUD boxes have zero size. Omitted: the displayed player-number digit,
the coloured wall segments beside the paddle row, the black bar at the bottom, ball speed and
direction, and all internal counters.

The four native actions are NOOP, FIRE, RIGHT and LEFT. For the common 18-action interface,
UP and DOWN map to NOOP, diagonals map to their RIGHT or LEFT part, UPFIRE and DOWNFIRE map
to FIRE, and RIGHTFIRE, LEFTFIRE and the diagonal fire actions map to RIGHT or LEFT (the
paddle moves; no serve). FIRE alone serves the ball.
