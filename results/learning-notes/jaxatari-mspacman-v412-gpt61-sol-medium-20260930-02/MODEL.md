# Public model

Navigation uses a two-pixel graph built from public walls and approximate sprite clearance. Wall-overlapping pellets are rejected. Perpendicular turns are requested before their junction when observed motion is heading toward it. This geometry is not a confirmed collision model.

Normal ghosts are matched by color category across observations and projected four pixels along the graph, stopping at unavailable continuations. Corridor distance supplies soft risk. Blue/white counts maintain a frightened interval, shortened at white flashing. Normal ghosts remain threats while others are blue. Power-pill positions persist through blinking; player-relative urgency releases conserved pills.

One-decision-heading-v3 correctly ranked nine alternatives at three arrivals. Turn-buffer-v1 demonstrated native early-versus-late turn behavior. Collision-and-turn-v2 failed a longer UP sequence that stopped at a blocked corridor end. Reports and counterexamples are retained. No claim of correct long-term dynamics or optimal control is made.
