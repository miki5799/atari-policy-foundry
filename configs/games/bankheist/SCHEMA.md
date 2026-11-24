Bank Heist uses a 160 x 210 screen, origin top-left; x increases right, y down.
Public categories: Wall, Player, Police, Bank, Dynamite, RefillMarker, Fuel, Lives,
PlayerScore.

Wall boxes are the non-black parts of the city picture currently shown: the city blocks and
the two coloured HUD panels at the top (fuel tank, life icons) and bottom (score). Cars drive
on the black streets. Player is the own car and Police the police cars; orientation is
0 for the front-facing sprite (moving up or down look the same), 1 for facing right (also
when standing still) and 2 for facing left. Front-facing boxes are 6 pixels wide and
side-facing boxes 8; both are 7 high. Bank (8 x 7) lists the banks currently on screen.
Dynamite (8 x 2) is listed while a charge is placed (it blinks on screen; the blink is not
reported). RefillMarker (1 x 4) is the small marker beside the fuel tank; its height above
the tank bottom shows the fuel the next completed city will refill, and it is absent when
that is zero. Police and banks that are not drawn are omitted.

HUD values: Fuel is the number of filled rows (0 to 25) of the 25-row tank; Lives is the number
of car icons drawn; PlayerScore is the displayed money (four digits, negative when the minus
sign is shown). HUD boxes have zero size. Omitted: the fuel tank outline, the temporary bank
score numbers, the explosion screen flash, other cities, police and bank spawn timers, speed
and random state.

All 18 ALE actions are forwarded unchanged to native JAXAtari. Movement actions set the
driving direction; every action containing FIRE places dynamite and costs fuel.
