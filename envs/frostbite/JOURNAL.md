# Journal: frostbite

- env / date / model: frostbite / 2026-08-30 / claude-opus-5
- base commit: 219ea1aa189950c6f59f3d705415dfc6b5ba5057
- incumbent: `policies/ladder.py` — IQM 6891 / median 7100 / 4.9 deaths on probe+search (15 seeds)
- frozen as: not frozen
- held-out: untouched

Route: probe the ladder geometry, write something that plays badly, then let
each death class name the next repair. Every accepted change below came from
reading the twelve frames before one death.

## Counterexamples

| # | Failure | Mechanism | Repair | Effect |
|---|---|---|---|---|
| 1 | Every death a drowning, landing 5px left of the plate | Air steering aimed at the *edge* of the reachable window, and row speed was differenced per plate across the screen wrap | Aim at the window centre; estimate speed from the row's phase mod spacing | 240 → 240, deaths relocated |
| 2 | The igloo finished and the policy pressed DOWN into the sea | The igloo is entered with UP from the shore; DOWN there is a jump onto row 1 | Enter with UP under the door | 240 → 2989 IQM |
| 3 | Livelock: 25k decisions pressing UP at x = 119 | The entry band is 8px wide at [Door.x-3, Door.x+4]; a ±3 tolerance around one point straddles a 2px walk step | Use the measured band | removes the stall |
| 4 | Standing on ice, then falling off it | The shuffle walked to the literal edge of the support window while the plate slid underneath | 6px edge margin, 3-decision drift lookahead, 2px deadband | drown:row 24 → 9; IQM 2989 → 4572 |
| 5 | Landing on top of a Clam that the jump had been vetted against | Hostile velocity was keyed by `round(x/32)`, which changes as the hostile moves, and air steering re-picked the destination plate every decision | Track drift per row; commit to one plate and one offset for the whole arc | min 1100 → 3260 |
| 6 | Bear kills, mostly while walking the shore to the door | The bear crosses the shore right to left at 1.5px/decision and the shore has no cover | Retreat to the x = 0 hideout (the manual's tip, and it holds) | IQM 5277 → 5763 |
| 7 | Standing still on ice for 22 decisions with no plate anywhere near | Only three plates a row are reported, modulo the screen width; a plate leaving the left edge leaves the object stream while still under the player | No footing ⇒ jump immediately, any direction, any clearance | drown:row 24 → 3 |
| 8 | Bear again, now while retreating | The hideout is safe from the bear and not from the temperature, so waiting there is a slow death | Simulate the walk to the door against the bear's track; if it fails, drop to the ice and come back up after it passes | IQM 5480 → 6891 |

## Rejected

| Hypothesis | Result |
|---|---|
| Climb out of the sea already aligned with the door, by waiting on row 1 until a plate carries us to x ≈ 123 | IQM 5277 → 3901. Row 1 rarely has a plate in the band and the temperature is spent waiting. Climbing out anywhere and timing the walk is much better. |
| `arcade.life.locate_impact` is usable as-is here | It walks back over an absent or frozen player. A Frostbite drowning freezes the world and *not* the player, so it lands ~20 decisions late, with the ice long gone from the frame. `tools/deaths.py` anchors on the world instead. |

## Next step (a hypothesis, not an instruction)

The remaining deaths are spread thin: drown:row 14, bear 11, crab 8, clam 6.
The framing this assumes — that the score is bounded by deaths — may be wrong.
Two igloos per life is roughly the shape of every episode, and the temperature
bonus is worth 340 at level 1 against 160 for the igloo itself, so the *pace*
of a traversal may now be worth more than the last few lives. Before repairing
another death class, measure how long a traversal takes against how long it
could take.
