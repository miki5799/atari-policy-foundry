> Provenance: Source-reviewed instructions for the pinned JAXAtari Pong,
> updated from retained scaffold-v2 hypotheses. They are not an original
> cartridge booklet or matched historical OCAtari manual. Native source:
> c805a3db961c9d1a503af5791b320965d337b02c, jax_pong.py SHA256
> 241c40ccd2b931218f47ee560fc33b72e81c51a6ca21899c96e9413f48bfddcd.

# Pong

Control the right-hand paddle to return the ball past the opposing paddle.
The ball rebounds from paddles and the upper and lower walls. A player scores
when the ball passes the other player's paddle. A match ends when either side
reaches the winning score. The ball starts moving without a serve action. FIRE
can boost its speed when the player paddle hits it; it is not required to start
play. The Atari control labels RIGHT and LEFT move your paddle up and down in
this implementation. RIGHTFIRE and LEFTFIRE have the same paddle directions;
their potential ball-contact boost means they are not globally equivalent to
RIGHT and LEFT. UP maps to NOOP. Paddle motion accelerates/decelerates with
inertia and is clipped/damped near the playfield bounds.

This is a short description of the default JAXAtari game, not a learned strategy.
The diagnostic preparation declares public direction/geometry/accounting checks
only. Cumulative native reward is points won minus points lost; no learned
performance, seed variation or diagnostic outcome is established by this manual.
