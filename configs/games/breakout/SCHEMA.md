Breakout uses a 160 x 210 screen, origin top-left; x increases right, y down.
Objects are JAXtari's native object observation (`_get_observation`), named after OCAtari's objects; boxes are JAXtari's, not drawn sprite outlines.

Public categories: Player, Ball, Block, PlayerScore, Live. All orientations are null.
Player is the paddle; its width is the native paddle width, which narrows when the game
uses the small paddle. Ball (2 x 4) is listed only once served: it is absent before the
first FIRE and again after each lost life until FIRE is pressed. Block is one 8 x 6 box per
brick still present, on a grid starting at x 8, y 57 (six rows; the row tells the colour).

HUD values: PlayerScore is the score; Live is the number of lives. HUD boxes have zero size.
Omitted: walls, the player-number digit, ball speed and direction, and internal counters.


