Donkey Kong: screen 160 x 210, origin top-left, x right, y down.
Categories Player, Hammer, Barrel, Fireball, Rivet, Ladder, Kong, Girlfriend,
Platform, PlayerScore, BonusPoints, Lives. Dynamic boxes use renderer anchors
and nominal sprite sizes, clipped to the screen, not collision bounds. Hammer
boxes use the upright size even during swings. Removed rivets are omitted.
Ladders use upstream visible-location envelopes, including broken ladders;
no climbability bit is exposed. Platform boxes are merged horizontal foreground
runs of at least eight pixels from the currently rendered background graphic.
They describe visible geometry, not collision/standability or dynamic rivet fills.
Static boxes remain when another sprite overlaps. Animations may exceed nominal
boxes. Objects have no identity, velocity, internal mode, level number or RNG.
HUD exposes only the currently displayed score OR bonus; Lives is reserve icons
(clamped 0..2), not total player count. HUD boxes have zero size. Orientation null.
All 18 ALE actions are forwarded unchanged to native JAXAtari. reset starts the
native initial screen; use the action interface instead of console switches.
The manual describes the original cartridge; this JAX implementation may differ.
Raw return is the objective; HNS is unavailable in this launch configuration.
